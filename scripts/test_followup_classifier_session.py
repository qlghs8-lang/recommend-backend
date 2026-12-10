"""Synthetic Session/journal tests; no network, credentials, service DB or canonical paid writes."""
import contextlib
import hashlib
import io
import json
import threading
import time
import unittest
import uuid
from pathlib import Path
from unittest.mock import Mock, patch
import followup_classifier_session as x
from test_external_integration_v2_bridge import request as legacy_request


def request(s, web=False):
    value = json.loads(legacy_request(s, web))
    if not web:
        value['instructions'] = ('Enabled Korean OTT/where-to-watch exception: Enabled Korean review-keyword exception: '
                                 'Enabled Korean box-office/attention exception: whether a catalog work or a TMDB_EXTERNAL work')
    return json.dumps(value, ensure_ascii=False).encode()


class SessionTests(unittest.TestCase):
    def setUp(self):
        self.folder = x.ROOT/x.OFFLINE/uuid.uuid4().hex
        self.clock = [0.0]; self.lease = x.Lease(self.folder, lambda: self.clock[0])
        self.transport = x.SyntheticTransport(); self.session = x.Session(self.lease, self.transport,
            advance=lambda n: self.clock.__setitem__(0, self.clock[0]+n))
        self.session.control('/rooms', dict(A=1, B=2, C=3, D=4))

    def rows(self):
        rows = [json.loads(line) for line in (self.folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        head = '0'*64
        for i, row in enumerate(rows):
            self.assertEqual(i, row['sequence']); self.assertEqual(head, row['previousSha256'])
            self.assertEqual(x.SCOPE, row['protocolScope']); self.assertTrue(row['syntheticOnly'])
            head = hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.assertNotIn('private-canary', json.dumps(rows)); return rows

    def locator(self):
        room = self.session.rooms[self.lease.current['room']]; loc = self.session.latest[room]
        return dict(ownerId=loc.owner, roomId=loc.room, assistantId=loc.assistant_id, ordinal=loc.ordinal,
                    identities=[list(v) for v in loc.identities])

    def begin(self, index):
        s = self.lease.scenarios[index]
        while self.session.control('/begin', dict(scenario=s['id']))['status'] != 'BEGUN': pass
        if s['id'] not in ('A1','B1','C1','D1'): self.session.control('/prior', self.locator())
        return s

    def saved(self, s):
        room = self.session.rooms[s['room']]; internal = [352] if s['room'] in ('B','D') else []
        external = [261145] if s['room']=='A' else []
        previous = self.session.latest.get(room)
        data = dict(scenario=s['id'], turn=dict(room=dict(id=room), messages=[dict(role='user', text=s['question']),
            dict(role='assistant', text='합성 고정 답변', contents=[dict(id=v) for v in internal])]),
            proof=dict(ownerId=1, internalIds=internal, externalIds=external, historyMatches=True),
            serverLocator=dict(ownerId=1, roomId=room, assistantId=100+self.lease.index,
                ordinal=previous.ordinal+1 if previous else 1,
                identities=[] if s['id']=='C1' else [list(x.V4.V.identity(s))]))
        self.session.control('/saved', data); self.session.control('/finish', {})

    def prefix(self, count):
        for index in range(count):
            s = self.begin(index); self.session.sdk(request(s))
            if s['purpose']: self.session.sdk(request(s, True))
            self.saved(s)

    def fail_a4(self, fault='A4_UNSUPPORTED'):
        self.transport.source.fault = fault; self.prefix(2); s = self.begin(2)
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(s))

    def test_all_eleven_turns_preserve_limits_scope_chain_and_no_rejection_diagnostic(self):
        with patch('socket.socket', side_effect=AssertionError('NETWORK_FORBIDDEN')), \
             patch('subprocess.run', side_effect=AssertionError('CHILD_FORBIDDEN')), \
             patch('os.getenv', side_effect=AssertionError('ENV_FORBIDDEN')):
            self.prefix(11)
        rows = self.rows()
        self.assertEqual(11, self.lease.index); self.assertEqual({'CLASSIFY':11,'WEB':5}, self.lease.calls)
        self.assertEqual('1.37', str(self.lease.reserved)); self.assertFalse(self.lease.stopped)
        self.assertEqual(16, sum(r['stage']=='RECEIVED' for r in rows))
        self.assertFalse(any(r['stage']=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in rows))

    def test_a4_rejection_after_received_has_bounded_diagnostic_then_terminal_stop(self):
        self.fail_a4(); rows = self.rows()
        self.assertEqual(['RECEIVED','FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2','STOPPED_REVIEW_REQUIRED'], [r['stage'] for r in rows[-3:]])
        diag = rows[-2]
        self.assertEqual(('A4','OPERATION_FIELDS','operation','OBJECT','UNSUPPORTED',6,0),
                         tuple(diag[k] for k in ('scenario','reason','field','operationType','operationRoute','missingDetailFields','extraDetailFields')))
        self.assertEqual({'CLASSIFY':3,'WEB':1}, self.lease.calls); self.assertEqual('0.29', str(self.lease.reserved))
        self.assertEqual(2, self.lease.index); self.assertTrue(self.lease.stopped)
        self.assertFalse((self.folder/'A4-saved.json').exists())

    def test_null_and_missing_detail_fields_remain_rejected_with_distinct_observation(self):
        self.fail_a4('A4_NULL'); diag = self.rows()[-2]
        self.assertEqual(('NULL','NOT_OBJECT'), (diag['operationType'],diag['operationRoute']))

    def test_missing_field_observation_does_not_repair_response(self):
        self.fail_a4('A4_MISSING_FIELD'); diag = self.rows()[-2]
        self.assertEqual(('OBJECT','DETAIL',1,0), tuple(diag[k] for k in ('operationType','operationRoute','missingDetailFields','extraDetailFields')))

    def test_following_sdk_public_and_control_calls_cannot_append_or_dispatch(self):
        self.fail_a4(); before = (self.folder/'journal.jsonl').read_bytes()
        with patch.object(self.transport, 'request_observed') as sdk, patch.object(self.transport, 'request') as public:
            for call in (lambda:self.session.sdk(request(self.lease.current)),
                         lambda:self.session.public('/tmdb/3/tv/261145'), lambda:self.session.control('/begin',dict(scenario='A2'))):
                with self.assertRaises(x.V4.P.PreparationError): call()
            sdk.assert_not_called(); public.assert_not_called()
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_unknown_usage_stops_without_classifier_diagnostic(self):
        s = self.begin(0); old = self.transport.source.request
        def bad(*args):
            value = x.V4.B.decode(old(*args)); value.pop('usage'); return json.dumps(value).encode()
        self.transport.source.request = bad
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(s))
        self.assertEqual('REMOTE_OUTCOME_UNKNOWN', self.rows()[-1]['stage'])
        self.assertFalse(any(r['stage']=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in self.rows()))
        self.assertEqual('0.02', str(self.lease.reserved))

    def test_timeout_late_worker_cannot_publish_classifier_or_change_journal(self):
        self.prefix(2); s = self.begin(2)
        release = threading.Event(); finished = threading.Event(); old = self.transport.source.request
        def slow(*args):
            release.wait(3)
            try:return old(*args)
            finally:finished.set()
        self.transport.source.request = slow; self.session.turn_clock = lambda: 19.8; self.session.turn_started = 0
        self.transport._http.clock = self.session.turn_clock
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(s))
        before = (self.folder/'journal.jsonl').read_bytes(); release.set(); self.assertTrue(finished.wait(3))
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())
        self.assertEqual('REMOTE_OUTCOME_UNKNOWN', self.rows()[-1]['stage'])
        self.assertFalse(any(r['stage']=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in self.rows()))
        self.assertEqual('0.29', str(self.lease.reserved))

    def test_concurrent_stop_ignores_late_received_usage_and_classifier(self):
        s = self.begin(0); started = threading.Event(); release = threading.Event(); errors = []
        old = self.transport.source.request
        def slow(*args): started.set(); release.wait(3); return old(*args)
        def worker():
            try:self.session.sdk(request(s))
            except x.V4.P.PreparationError:errors.append(True)
        self.transport.source.request = slow; thread = threading.Thread(target=worker); thread.start()
        self.assertTrue(started.wait(3))
        with self.lease.mutex:
            self.lease.stopped = True; self.lease.event('SYNTHETIC_CONCURRENT_STOP', {})
        before = (self.folder/'journal.jsonl').read_bytes(); release.set(); thread.join(3)
        self.assertFalse(thread.is_alive()); self.assertEqual([True], errors)
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_diagnostic_write_failure_stops_retains_reservation_without_another_row(self):
        real = x.V4.B.ledger.durable
        def fail(path,value,mode='x'):
            if value.get('stage')=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2': raise OSError('private-canary')
            return real(path,value,mode)
        with patch.object(x.V4.B.ledger, 'durable', side_effect=fail): self.fail_a4()
        self.assertEqual('RECEIVED', self.rows()[-1]['stage']); self.assertTrue(self.lease.stopped)
        self.assertEqual('0.29', str(self.lease.reserved))
        before = (self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(self.lease.current))
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_written_but_unconfirmed_diagnostic_is_preserved_and_never_resumed(self):
        real = x.V4.B.ledger.durable
        def fail(path,value,mode='x'):
            real(path,value,mode)
            if value.get('stage')=='FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2': raise OSError('private-canary')
        with patch.object(x.V4.B.ledger, 'durable', side_effect=fail): self.fail_a4()
        self.assertTrue(self.lease.stopped); self.assertEqual('FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2', self.rows()[-1]['stage'])
        before = (self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(x.V4.P.PreparationError): self.session.sdk(request(self.lease.current))
        self.assertEqual(before, (self.folder/'journal.jsonl').read_bytes())

    def test_reservation_write_failure_never_reaches_transport(self):
        s = self.begin(0); real = x.V4.B.ledger.durable
        def fail(path,value,mode='x'):
            if value.get('stage')=='RESERVED_BEFORE_DISPATCH':raise OSError('private-canary')
            return real(path,value,mode)
        with patch.object(x.V4.B.ledger,'durable',side_effect=fail),patch.object(self.transport,'request_observed') as remote:
            with self.assertRaises(x.V4.P.PreparationError):self.session.sdk(request(s))
            remote.assert_not_called()
        self.assertTrue(self.lease.stopped); self.assertEqual('0.02',str(self.lease.reserved)); self.rows()

    def test_approved_mode_external_transport_and_reused_folder_are_rejected(self):
        before = (self.folder/'journal.jsonl').read_bytes()
        with self.assertRaises(x.V4.P.PreparationError):x.Session(self.lease,self.transport,'APPROVED')
        with self.assertRaises(x.V4.P.PreparationError):x.Session(self.lease,Mock())
        with self.assertRaises(x.V4.P.PreparationError):x.Lease(self.folder)
        self.assertEqual(before,(self.folder/'journal.jsonl').read_bytes())
        for path in (x.ROOT/x.V4.PAID, x.ROOT/x.OFFLINE/'not-a-uuid', x.ROOT/x.OFFLINE/'..'/uuid.uuid4().hex):
            with self.assertRaises(x.V4.P.PreparationError):x.folder_check(path)

    def test_default_and_unknown_flags_do_not_start_a_server_or_read_pins(self):
        out = io.StringIO()
        with patch.object(x,'inputs') as pins,patch.object(x,'offline_bridge') as bridge,contextlib.redirect_stdout(out):
            self.assertEqual(0,x.main([])); self.assertEqual(2,x.main(['--synthetic-fault','A4_UNSUPPORTED']))
            pins.assert_not_called();bridge.assert_not_called()
        for flag in ('--live','--approved-entry'):
            with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as e:x.main([flag])
            self.assertEqual(2,e.exception.code)


if __name__ == '__main__':unittest.main()
