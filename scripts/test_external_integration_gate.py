from datetime import datetime,timedelta,timezone
import io
import contextlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock,patch
import external_integration_gate as g


def outcome(kind='CLASSIFY'):
    return dict(status='completed',inputTokens=10,outputTokens=3,totalTokens=13,billableSearches=1 if kind=='WEB' else 0)


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=g.preparation.ROOT/'target');self.root=Path(self.tmp.name);self.clock=[0.0]
        self.scenarios=g.preparation.read_json(g.preparation.ROOT/g.preparation.FIXTURE)['scenarios']
    def tearDown(self):self.tmp.cleanup()
    def lease(self,name='lease'):return g.CanonicalLease(self.root/name,self.scenarios,lambda:self.clock[0])
    def call(self,lease,kind):
        permit=lease.reserve(kind);result=lease.dispatch(permit,lambda:outcome(kind));self.clock[0]+=11;return result
    def approval(self):
        now=datetime.now(timezone.utc)
        return dict(scope=g.SCOPE,explicitPaidExecution=True,sourceManifestSha256='a'*64,readinessSha256='b'*64,
                    approvedAt=now.isoformat(),expiresAt=(now+timedelta(minutes=20)).isoformat(),overallLimitUsd='5.00',
                    confirmedSpendUsd='1.00',unresolvedReservationsUsd='0.50',newCapUsd='1.50',budgetReconciled=True,
                    checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')})
    def test_one_fixed_run_records_sixteen_requests_and_full_reservation(self):
        lease=self.lease()
        for s in self.scenarios:
            lease.begin(s);self.call(lease,'CLASSIFY')
            if s['purpose']:self.call(lease,'WEB')
            lease.finish('SUPPORTED' if s['purpose'] else None)
        self.assertEqual({'CLASSIFY':11,'WEB':5},lease.calls);self.assertEqual(g.Decimal('1.37'),lease.reserved)
        text=(lease.directory/'journal.jsonl').read_text(encoding='utf-8');self.assertNotIn(self.scenarios[0]['question'],text);self.assertIn('humanCertification',text)
    def test_same_directory_cannot_be_claimed_again_even_after_exception(self):
        lease=self.lease();lease.begin(self.scenarios[0]);permit=lease.reserve('CLASSIFY')
        with self.assertRaises(g.preparation.PreparationError):lease.dispatch(permit,Mock(side_effect=TimeoutError('private-marker')))
        with self.assertRaises(g.preparation.PreparationError):self.lease()
        self.assertEqual(g.Decimal('0.02'),lease.reserved);self.assertNotIn('private-marker',(lease.directory/'journal.jsonl').read_text(encoding='utf-8'))
    def test_cross_process_claim_has_one_winner(self):
        code="import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import external_integration_gate as g\ntry:g.CanonicalLease(Path(sys.argv[2]),[]);print('CLAIMED')\nexcept g.preparation.PreparationError:print('BLOCKED')"
        args=[sys.executable,'-c',code,str(g.preparation.ROOT/'scripts'),str(self.root/'cross-process')]
        workers=[subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for _ in range(2)]
        results=[p.communicate(timeout=15)[0].strip() for p in workers];self.assertEqual(['BLOCKED','CLAIMED'],sorted(results));self.assertTrue(all(p.returncode==0 for p in workers))
    def test_replayed_permit_and_wrong_owner_never_call_transport(self):
        lease=self.lease();lease.begin(self.scenarios[0]);permit=lease.reserve('CLASSIFY');lease.dispatch(permit,lambda:outcome());transport=Mock()
        with self.assertRaises(g.preparation.PreparationError):lease.dispatch(permit,transport)
        transport.assert_not_called()
        lease=self.lease('other');lease.begin(self.scenarios[0]);permit=lease.reserve('CLASSIFY')
        with self.assertRaises(g.preparation.PreparationError):lease.dispatch(g.Permit('other',permit.sequence,permit.kind),transport)
        transport.assert_not_called()
    def test_missing_usage_and_multiple_search_billing_stop_followups(self):
        for name,result in [('missing',{}),('incomplete',{**outcome(),'status':'incomplete'}),('tool',{**outcome(),'billableSearches':2}),('output',{**outcome(),'outputTokens':801,'totalTokens':811})]:
            lease=self.lease(name);lease.begin(self.scenarios[0]);permit=lease.reserve('CLASSIFY')
            with self.assertRaises(g.preparation.PreparationError):lease.dispatch(permit,lambda:result)
            with self.assertRaises(g.preparation.PreparationError):lease.finish()
            self.assertEqual(g.Decimal('0.02'),lease.reserved)
    def test_source_review_required_before_next_scenario(self):
        lease=self.lease();lease.begin(self.scenarios[0]);self.call(lease,'CLASSIFY');lease.finish();lease.begin(self.scenarios[1]);self.call(lease,'CLASSIFY');self.call(lease,'WEB')
        with self.assertRaises(g.preparation.PreparationError):lease.finish()
        with self.assertRaises(g.preparation.PreparationError):lease.begin(self.scenarios[2])
    def test_unexpected_kind_and_deadline_rejected_before_dispatch(self):
        lease=self.lease();lease.begin(self.scenarios[0])
        with self.assertRaises(g.preparation.PreparationError):lease.reserve('WEB')
        self.assertEqual(g.Decimal('0'),lease.reserved)
        lease=self.lease('time');lease.begin(self.scenarios[0]);self.clock[0]=901
        with self.assertRaises(g.preparation.PreparationError):lease.reserve('CLASSIFY')
        self.assertEqual(g.Decimal('0'),lease.reserved)
    def test_journal_failure_blocks_callback_before_dispatch(self):
        lease=self.lease();lease.begin(self.scenarios[0]);transport=Mock()
        with patch.object(g,'durable',side_effect=OSError('private-file-marker')):
            with self.assertRaises(g.preparation.PreparationError):lease.reserve('CLASSIFY')
        self.assertTrue(lease.stopped);transport.assert_not_called()
    def test_approval_binds_source_readiness_budget_and_fresh_explicit_request(self):
        approval=self.approval();g.validate_approval(approval,'a'*64,'b'*64)
        for key,value in [('explicitPaidExecution',False),('budgetReconciled',False),('confirmedSpendUsd','4.00'),('newCapUsd','2.00'),('overallLimitUsd','10.00'),('unresolvedReservationsUsd','NaN'),('sourceManifestSha256','c'*64),('expiresAt',(datetime.now(timezone.utc)-timedelta(minutes=1)).isoformat())]:
            bad={**approval,key:value}
            with self.assertRaises((g.preparation.PreparationError,ValueError)):g.validate_approval(bad,'a'*64,'b'*64)
        with self.assertRaises(g.preparation.PreparationError):g.validate_approval({**approval,'apiKey':'private-marker'},'a'*64,'b'*64)
    def test_unverified_runtime_or_sources_do_not_authorize(self):
        approval=self.approval();approval['checks']['executionArtifactIdentity']='UNVERIFIED'
        with self.assertRaises(g.preparation.PreparationError):g.validate_approval(approval,'a'*64,'b'*64)
    def test_execution_copy_stops_before_reading_approval_or_claiming_lock(self):
        with patch.object(g,'CANONICAL',self.root/'canonical'),patch.object(g.preparation,'read_json') as read:
            with self.assertRaises(g.preparation.PreparationError):g.approved_entry(self.root,self.root/'approval.json')
            read.assert_not_called()
        self.assertFalse((self.root/g.LEASE_PATH).exists())
    def test_default_entry_is_disabled_and_no_approval_is_generated(self):
        out=io.StringIO()
        with patch.object(g,'approved_entry') as entry,contextlib.redirect_stdout(out):self.assertEqual(0,g.main([]));entry.assert_not_called()
        self.assertIn('DISABLED',out.getvalue());self.assertFalse((self.root/g.LEASE_PATH).exists())


if __name__=='__main__':unittest.main()
