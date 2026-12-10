"""Lifecycle regression over public fixture records; external access audit is inherited."""
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import external_research_usage_v9_lifecycle as L
import test_external_research_usage_v9_semantic as fixtures

S,C= L.S,L.C


def authority():
    index=fixtures.authority().index
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        for rel in L.SOURCES:index['files'][str(root/rel)]='a'*64
        index['groups'].append(dict(directory=str(root/L.WORK/'classes'),pattern='*.class',members=[]))
    return C.EvidenceAuthority(index,fixtures.F.digest(index))


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        self.roots=[];self.clock=[fixtures.base.NOW]
        self.proof=patch.object(C.EvidenceAuthority,'verify',return_value=None).start()
        self.addCleanup(patch.stopall);self.addCleanup(self.cleanup)
    def cleanup(self):
        for root in self.roots:
            if root.exists():shutil.rmtree(root)
    def new(self):
        reader,h,_=fixtures.fixture();self.roots.append(reader.root)
        return L.Driver(S.Consumer(reader,authority(),clock=lambda:self.clock[0])),h
    def through(self,d,h):
        d.begin(h)
        for phase in ('START','RUN','FINISH'):self.assertTrue(d.permit(phase).startswith('PERMIT|'+phase+'|V9_BINDING|'))
    def test_full_lifecycle_runs_five_fresh_checks_and_closes_once(self):
        d,h=self.new();self.through(d,h);r=d.finish('NORMAL',0)
        self.assertEqual(5,self.proof.call_count);self.assertEqual('COMPLETE_SYNTHETIC',r['status']);self.assertFalse(r['operationallyApproved'])
        self.assertEqual('NORMAL',d._read('terminal')['reason'])
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_INSTANCE_CONSUMED$'):d.finish('NORMAL',0)
    def test_incomplete_closes_distinctly_without_retry(self):
        d,h=self.new();self.through(d,h);r=d.finish('INCOMPLETE',0)
        self.assertEqual(('STOPPED_SYNTHETIC','INCOMPLETE'),(r['status'],r['reason']))
        with self.assertRaises(L.Stopped):d.permit('START')
    def test_start_error_no_raw_exception_and_semantic_slot_retained(self):
        d,h=self.new()
        with patch.object(d,'_write',side_effect=OSError('CANARY_PRIVATE_URL')):
            with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_START_FAILED_NO_RESUME$'):d.begin(h)
        self.assertTrue((d.root/L.SLOT).is_dir());self.assertTrue((d.root/S.SLOT).is_dir())
        with self.assertRaises(L.Stopped):d.begin(h)
    def test_facts_failure_prevents_driver_start(self):
        d,h=self.new();p=d.root/C.FRESH/'operator-facts.json';doc=C.decode(p.read_bytes());doc['pricing']['model']='CANARY';fixtures.base.put(d.root,C.FRESH+'/operator-facts.json',doc);fixtures.rebind(d.root,h)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_START_FAILED_NO_RESUME$'):d.begin(h)
        self.assertFalse((d.root/L.SLOT).exists());self.assertFalse((d.root/S.SLOT).exists())
    def test_gate_order_error_is_terminal_and_first_rejection_fixed(self):
        d,h=self.new();d.begin(h)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_GATE_REJECTED_NO_RESUME$'):d.permit('RUN')
        self.assertEqual('GATE_REJECTED',d._read('terminal')['reason'])
        with self.assertRaises(L.Stopped):d.permit('START')
    def test_expiry_before_run_stops_and_preserves_consumption(self):
        d,h=self.new();d.begin(h);d.permit('START');self.clock[0]+=timedelta(minutes=31)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_GATE_REJECTED_NO_RESUME$'):d.permit('RUN')
        self.assertTrue((d.root/S.SLOT/'consumed.json').is_file());self.assertEqual('STOPPED_SYNTHETIC',d._read('terminal')['state'])
    def test_new_semantic_record_tamper_after_begin_stops_before_product(self):
        d,h=self.new();d.begin(h);fixtures.base.put(d.root,C.FRESH+'/account-driver.lock',{})
        with self.assertRaises(L.Stopped):d.permit('START')
        self.assertEqual('GATE_REJECTED',d._read('terminal')['reason'])
    def test_consumed_marker_or_start_record_tamper_is_terminal(self):
        for rel in (S.SLOT+'/consumed.json',L.SLOT+'/start.json'):
            d,h=self.new();d.begin(h);fixtures.base.put(d.root,rel,{})
            with self.assertRaises(L.Stopped):d.permit('START')
            self.assertEqual('GATE_REJECTED',d._read('terminal')['reason'])
    def test_final_receipt_bad_type_and_late_expiry_never_complete(self):
        for kind in ('code_bool','outcome','expiry','bytes'):
            self.clock[0]=fixtures.base.NOW
            d,h=self.new();self.through(d,h)
            if kind=='expiry':self.clock[0]+=timedelta(minutes=31)
            elif kind=='bytes':fixtures.base.put(d.root,C.FRESH+'/account-report.json',{})
            with self.assertRaises(L.Stopped):d.finish('CANARY' if kind=='outcome' else 'NORMAL',False if kind=='code_bool' else 0)
            self.assertEqual('OUTPUT_REJECTED',d._read('terminal')['reason'])
    def test_process_loss_is_unknown_and_cannot_restart_new_instance(self):
        d,h=self.new();d.begin(h);d.permit('START');d.permit('RUN');d.abort('PROCESS_LOST')
        self.assertEqual('PROCESS_LOST',d._read('terminal')['reason'])
        second=L.Driver(S.Consumer(S.FixtureReader(d.root,d.consumer.reader.prepared_sha256),authority(),clock=lambda:self.clock[0]))
        with self.assertRaises(L.Stopped):second.begin(h)
        self.assertEqual('PROCESS_LOST',d._read('terminal')['reason'])
    def test_terminal_write_failure_keeps_slots_consumed(self):
        d,h=self.new();self.through(d,h)
        with patch.object(d,'_write',side_effect=OSError('CANARY_SECRET')):
            with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_TERMINAL_UNWRITABLE_NO_RESUME$'):d.finish('NORMAL',0)
        self.assertTrue((d.root/L.SLOT/'start.json').exists());self.assertTrue((d.root/S.SLOT).exists())
        with self.assertRaises(L.Stopped):d.permit('START')
    def test_concurrent_begin_only_one_and_duplicate_permit_stops(self):
        d,h=self.new()
        def begin():
            try:d.begin(h);return True
            except L.Stopped:return False
        with ThreadPoolExecutor(2) as pool:self.assertEqual([False,True],sorted(pool.map(lambda _:begin(),range(2))))
        d.permit('START')
        with self.assertRaises(L.Stopped):d.permit('START')
    def test_forged_consumer_and_missing_new_coverage_denied_before_io(self):
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')):
            with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_FIXTURE_ONLY$'):L.Driver(object())
        reader,h,_=fixtures.fixture();self.roots.append(reader.root)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_INDEX_COVERAGE$'):L.Driver(S.Consumer(reader,fixtures.authority(),clock=lambda:self.clock[0]))
    def test_fixed_paths_bounds_and_reparse(self):
        from types import SimpleNamespace
        d,h=self.new();d.begin(h)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_PATH$'):d.reader._read('../secret')
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)):
            with self.assertRaises(L.Stopped):d._read('start')
        (d.root/L.SLOT/'start.json').write_bytes(b' '*4097)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_RECORD_BOUND$'):d._read('start')
    def test_command_is_closed_and_no_operational_override(self):
        cp=(str(C.frozen.ROOT/'target/classes'),);args=L.command('NORMAL',cp)
        self.assertEqual(('java','-Dexternal.usage.v9.lifecycle=SYNTHETIC_LIFECYCLE_V1','-cp'),args[:3]);self.assertEqual((L.JAVA,'NORMAL'),args[-2:])
        for mode in ('APPROVED','--live',None):
            with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_MODE$'):L.command(mode,cp)
        with self.assertRaisesRegex(L.Stopped,'^V9_LIFECYCLE_CLASSPATH$'):L.command('NORMAL',('relative',))
    def test_default_never_reads_or_creates(self):
        out=StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),redirect_stdout(out):self.assertEqual(0,L.main())
        self.assertIn('V9_LIFECYCLE_DISABLED',out.getvalue())


if __name__=='__main__':unittest.main()
