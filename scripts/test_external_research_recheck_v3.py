"""Isolated offline tests. No account/key lookup and no canonical paid writes."""
from dataclasses import replace
from datetime import datetime, timedelta, timezone
import contextlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from unittest.mock import patch
import external_research_recheck_v3 as x


def response(s, **updates):
    value = json.loads(x.D.fake_classification(s))
    value['composition']['requests'][0].update(updates)
    return x.B.decode(x.D.envelope(json.dumps(value)))


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.rows = x.scenarios()
        self.s = next(s for s in self.rows if s['id'] == 'A3')
        self.loc = x.ServerLocator(1, 10, 22, 1, (('TMDB_EXTERNAL', 'TV', 261145),))

    def validate(self, value, loc=None, latest=None):
        loc = self.loc if loc is None else loc
        x.classifier(value, self.s, loc, 1, 10, self.loc if latest is None else latest)

    def test_exact_reordered_questions_and_counts(self):
        old = x.P.read_json(x.ROOT / x.D.preflight.prepared.review.FIXTURE)['scenarios']
        self.assertEqual(list(x.ORDER), [s['id'] for s in self.rows])
        self.assertEqual({s['id']: s for s in old}, {s['id']: s for s in self.rows})
        self.assertEqual(5, sum(s['purpose'] is not None for s in self.rows))

    def test_single_owned_immediate_slot_accepts_zero_and_one_without_response_mutation(self):
        for pos in (0, 1):
            value = response(self.s, referencePosition=pos)
            before = json.dumps(value)
            self.validate(value)
            self.assertEqual(before, json.dumps(value))

    def test_internal_movie_uses_same_single_slot_rule(self):
        s = next(s for s in self.rows if s['id'] == 'B3')
        loc = x.ServerLocator(1, 10, 22, 1, (('CATALOG', 'MOVIE', 352),))
        for pos in (0, 1):
            x.classifier(response(s, referencePosition=pos), s, loc, 1, 10, loc)

    def test_explicit_first_requires_position_one(self):
        s = next(s for s in self.rows if s['id'] == 'A2')
        x.classifier(response(s), s, self.loc, 1, 10, self.loc)
        with self.assertRaises(x.ContractError):
            x.classifier(response(s, referencePosition=0), s, self.loc, 1, 10, self.loc)

    def test_missing_forged_multi_wrong_owner_room_work_media_and_stale_locators_reject(self):
        bad = [dict(owner=1), replace(self.loc, owner=2), replace(self.loc, room=11),
               replace(self.loc, assistant_id=21), replace(self.loc, ordinal=2),
               replace(self.loc, identities=()), replace(self.loc, identities=self.loc.identities * 2),
               replace(self.loc, identities=(('TMDB_EXTERNAL', 'MOVIE', 261145),)),
               replace(self.loc, identities=(('TMDB_EXTERNAL', 'TV', 123),))]
        for loc in bad:
            with self.subTest(locatorType=type(loc).__name__), self.assertRaises(x.ContractError):
                self.validate(response(self.s), loc)
        with self.assertRaises(x.ContractError):
            x.classifier(response(self.s), self.s, None, 1, 10, None)

    def test_bool_out_of_range_turn_title_id_and_rationale_reject(self):
        for updates in ({'referencePosition': True}, {'referencePosition': 2}, {'referenceTurn': True},
                        {'referenceTurn': 2}, {'referenceTurn': 1.0}, {'title': 'private-canary'},
                        {'contentId': 352}, {'releaseYear': 2024}, {'media': 'TV'}, {'route': 'RATIONALE'}):
            with self.subTest(fields=list(updates)), self.assertRaises(x.ContractError) as caught:
                self.validate(response(self.s, **updates))
            report = caught.exception.report
            self.assertEqual(7, len(report))
            self.assertNotIn('private-canary', json.dumps(report))

    def test_empty_room_only_exact_clarify(self):
        s = next(s for s in self.rows if s['id'] == 'C1')
        x.classifier(response(s), s)
        with self.assertRaises(x.ContractError):
            x.classifier(response(s, route='DETAIL'), s)

    def test_duplicate_json_and_refusal_fail_closed(self):
        for value in (x.B.decode(x.D.envelope('{"constraints":[],"constraints":[]}')),
                      {'output': [{'type': 'message', 'content': [{'type': 'refusal', 'text': 'private-canary'}]}]}):
            with self.assertRaises(x.ContractError) as caught:
                self.validate(value)
            self.assertNotIn('private-canary', json.dumps(caught.exception.report))


class LeaseAndSessionTests(unittest.TestCase):
    def test_session_uses_v3_protocol_and_rejects_paid_mode(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios())
            x.Session(lease, lease.scenarios, object(), 'OFFLINE')
            before = (Path(tmp)/'journal.jsonl').read_bytes()
            self.assertIn(b'BOUND_V3_PROTOCOL', before)
            self.assertNotIn(b'BOUND_V2_PROTOCOL', before)
            with self.assertRaises(x.P.PreparationError): x.Session(lease,lease.scenarios,object(),'APPROVED')
            self.assertEqual(before, (Path(tmp)/'journal.jsonl').read_bytes())

    def test_permits_fsync_before_dispatch_and_replay_denied(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios())
            lease.begin(lease.scenarios[0]); permit = lease.reserve('CLASSIFY')
            calls = []
            def send():
                rows = [json.loads(r) for r in (Path(tmp) / 'journal.jsonl').read_text().splitlines()]
                self.assertEqual('DISPATCHED', rows[-1]['stage'])
                self.assertEqual('RESERVED_BEFORE_DISPATCH', rows[-2]['stage'])
                calls.append(1)
                return dict(status='completed', inputTokens=10, outputTokens=3, totalTokens=13, billableSearches=0)
            lease.dispatch(permit, send)
            with self.assertRaises(x.P.PreparationError): lease.dispatch(permit, send)
            self.assertEqual([1], calls)
            with self.assertRaises(x.P.PreparationError): x.Lease(Path(tmp), x.scenarios())

    def test_fsync_failure_prevents_dispatch(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios()); lease.begin(lease.scenarios[0])
            with patch('os.fsync', side_effect=OSError('synthetic')):
                with self.assertRaises(x.P.PreparationError): lease.reserve('CLASSIFY')
            self.assertTrue(lease.stopped)
            self.assertNotIn('DISPATCHED', (Path(tmp) / 'journal.jsonl').read_text())

    def test_timeout_late_worker_cannot_update_journal(self):
        finished = threading.Event(); release = threading.Event()
        class Slow:
            def request(self, *args):
                release.wait(2); finished.set(); return b'{}'
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios()); lease.begin(lease.scenarios[0]); permit = lease.reserve('CLASSIFY')
            with self.assertRaises(x.P.PreparationError):
                lease.dispatch(permit, lambda: x.B.bounded(Slow(), 'SDK', '', b'{}', .01))
            before = (Path(tmp) / 'journal.jsonl').read_bytes()
            release.set(); self.assertTrue(finished.wait(2))
            self.assertEqual(before, (Path(tmp) / 'journal.jsonl').read_bytes())
            self.assertEqual('0.02', str(lease.reserved))

    def test_unverifiable_source_stops_and_never_finishes(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios()); lease.index = 1; lease.begin(lease.scenarios[1])
            with self.assertRaisesRegex(x.P.PreparationError, 'UNVERIFIABLE_SOURCE_STOP'): lease.finish('UNVERIFIABLE')
            self.assertTrue(lease.stopped)
            self.assertNotIn('TURN_FINISHED', (Path(tmp) / 'journal.jsonl').read_text())

    def test_response_after_concurrent_stop_cannot_append_second_stop_or_usage(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios()); lease.begin(lease.scenarios[0]); permit = lease.reserve('CLASSIFY')
            started = threading.Event(); release = threading.Event(); errors = []
            def send():
                started.set(); release.wait(2)
                return dict(status='completed',inputTokens=10,outputTokens=3,totalTokens=13,billableSearches=0)
            def dispatch():
                try: lease.dispatch(permit, send)
                except x.P.PreparationError: errors.append(1)
            worker = threading.Thread(target=dispatch); worker.start(); self.assertTrue(started.wait(2))
            with self.assertRaises(x.P.PreparationError): lease.require(False,'SYNTHETIC_EXTERNAL_STOP')
            before = (Path(tmp)/'journal.jsonl').read_bytes()
            release.set(); worker.join(3)
            self.assertEqual([1], errors)
            self.assertEqual(before, (Path(tmp)/'journal.jsonl').read_bytes())

    def test_prior_attestation_rejects_forged_or_stale_server_metadata(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            lease = x.Lease(Path(tmp), x.scenarios()); lease.index = 1; lease.begin(lease.scenarios[1])
            session = x.Session(lease, lease.scenarios, object(), 'OFFLINE'); session.rooms = dict(A=10)
            session.latest[10] = x.ServerLocator(1, 10, 22, 1, (('TMDB_EXTERNAL', 'TV', 261145),))
            proof = dict(ownerId=1, roomId=10, assistantId=22, ordinal=1, identities=[['TMDB_EXTERNAL','TV',261145]])
            session.control('/prior', proof)
            self.assertEqual(session.latest[10], session.attested)
            for k, v in [('ownerId',2), ('roomId',11), ('assistantId',21), ('ordinal',0), ('identities',[])]:
                with self.assertRaises(x.P.PreparationError): session.control('/prior', dict(proof, **{k:v}))


class SuccessorTests(unittest.TestCase):
    def approval(self):
        now = datetime.now(timezone.utc)
        return dict(scope=x.SCOPE, explicitPaidExecution=True, sourceManifestSha256='m', readinessSha256='r',
                    approvedAt=now.isoformat(), expiresAt=(now+timedelta(minutes=20)).isoformat(),
                    overallLimitUsd='5.00', confirmedSpendUsd='0.94', unresolvedReservationsUsd='0.29', newCapUsd='1.50',
                    budgetReconciled=True, checks={k:'READY' for k in ('currentPricing','testAccounts','executionArtifactIdentity','sourceAccessibility','liveTransportConnection')},
                    parentPaidSetSha256='p', planSha256='q', priorUnresolvedReservationUsd='0.29')

    def test_new_scope_parent_plan_budget_and_expiry_binding(self):
        approval = self.approval()
        x.validate_approval(approval, 'm', 'r', 'p', 'q')
        for k, v in [('scope',x.B.ledger.SCOPE), ('parentPaidSetSha256','wrong'), ('planSha256','wrong'),
                     ('sourceManifestSha256','wrong'), ('readinessSha256','wrong'), ('unresolvedReservationsUsd','0'),
                     ('confirmedSpendUsd','4'), ('explicitPaidExecution',False), ('priorUnresolvedReservationUsd','0')]:
            with self.subTest(field=k), self.assertRaises(x.P.PreparationError):
                x.validate_approval(dict(approval, **{k:v}), 'm','r','p','q')
        with self.assertRaises(x.P.PreparationError):
            x.validate_approval(approval,'m','r','p','q',datetime.now(timezone.utc)+timedelta(hours=1))

    def test_process_race_has_one_winner_reuse_and_failure_resume_reject(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            folder = Path(tmp).resolve() / 'registry'
            code = 'import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import external_research_recheck_v3 as x;x._claim(Path(sys.argv[2]),{"approvalSha256":"synthetic-only"})'
            args = [sys.executable,'-B','-c',code,str(x.ROOT/'scripts'),str(folder)]
            children = [subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) for _ in range(4)]
            self.assertEqual(1, sum(c.wait(timeout=20)==0 for c in children))
            before = (folder/'successor.lock').read_bytes()
            for binding in ({'approvalSha256':'synthetic-only'}, {'approvalSha256':'different'}):
                with self.assertRaises(x.P.PreparationError): x._claim(folder,binding)
            self.assertEqual(before,(folder/'successor.lock').read_bytes())

    def test_partial_claim_failure_consumes_slot(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            folder = Path(tmp).resolve()/'registry'
            with patch('os.fsync', side_effect=OSError('synthetic')):
                with self.assertRaises(x.P.PreparationError): x._claim(folder,{})
            with self.assertRaises(x.P.PreparationError): x._claim(folder,{})

    def test_composed_gate_binds_parent_plan_approval_and_rejects_reuse_without_overwrite(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            folder = Path(tmp).resolve()/'registry'
            values = ['a'*64, 'b'*64, 'c'*64, 'd'*64]
            a = self.approval()
            a.update(sourceManifestSha256=values[0], readinessSha256=values[1],
                     parentPaidSetSha256=values[2], planSha256=values[3])
            with self.assertRaises(x.P.PreparationError):
                x._validated_claim(folder,dict(a,scope=x.B.ledger.SCOPE),*values)
            self.assertFalse(folder.exists())
            x._validated_claim(folder,a,*values)
            lock = (folder/'successor.lock').read_bytes()
            row = json.loads(lock)
            self.assertEqual('0.29', row['priorUnresolvedReservationUsd'])
            self.assertEqual(values[2], row['parentPaidSetSha256'])
            self.assertEqual('CONSUMED_NO_RESUME', row['state'])
            with self.assertRaises(x.P.PreparationError): x._validated_claim(folder,a,*values)
            self.assertEqual(lock, (folder/'successor.lock').read_bytes())

    def test_thread_race_has_one_winner(self):
        with tempfile.TemporaryDirectory(dir=x.ROOT / 'target', prefix='v3-synthetic-') as tmp:
            folder = Path(tmp).resolve()/'registry'; winners = []
            def attempt():
                try:
                    x._claim(folder,{'syntheticOnly':True}); winners.append(1)
                except x.P.PreparationError: pass
            threads = [threading.Thread(target=attempt) for _ in range(8)]
            for thread in threads: thread.start()
            for thread in threads: thread.join(5)
            self.assertEqual([1],winners)

    def test_eclipse_rejected_before_any_history_read(self):
        with patch.object(x.R,'historical_inputs') as history:
            with self.assertRaises(x.P.PreparationError): x.claim_successor(x.R.ECLIPSE,{},'m','r')
            history.assert_not_called()

    def test_default_disabled_and_live_old_approval_blocked_before_read_or_claim(self):
        with patch.object(x.P,'read_json') as read, patch.object(x,'_claim') as claim, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0,x.main([]))
            self.assertEqual(2,x.main(['--live']))
            self.assertEqual(2,x.main(['--approved-entry','nonexistent-old-approval.json']))
            read.assert_not_called(); claim.assert_not_called()


if __name__ == '__main__': unittest.main()
