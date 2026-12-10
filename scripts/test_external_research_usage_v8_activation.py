"""Separate synthetic Session/durable journal: frozen behavior plus bounded usage rejection."""
import ast
import contextlib
import hashlib
import inspect
import io
import json
from pathlib import Path
import threading
import unittest
from unittest.mock import Mock, patch
import uuid

import external_research_usage_v8_connected as S
import external_research_usage_v8_activation as A
from test_external_integration_v2_preflight import rows as public_rows
import external_research_usage_v8_gate as G
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from concurrent.futures import ThreadPoolExecutor
import test_external_research_followup_v5 as legacy_tests
from test_followup_classifier_session import request

CANARY = 'private-canary-usage-question-url-exception'


class SessionTests(legacy_tests.FailureLifetimeTests):
    def setUp(self):
        self.folder = S.ROOT / S.OFFLINE / uuid.uuid4().hex
        self.clock = [0.0]
        self.lease = S.Lease(self.folder, lambda: self.clock[0])
        self.transport = S.SyntheticTransport()
        self.session = S.Session(self.lease, self.transport, enabled=True,
            advance=lambda n: self.clock.__setitem__(0, self.clock[0] + n))
        self.session.control('/rooms', dict(A=1, B=2, C=3, D=4))

    def rows(self):
        rows = [json.loads(row) for row in (self.folder / 'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        head = '0' * 64
        for index, row in enumerate(rows):
            self.assertEqual(index, row['sequence']); self.assertEqual(head, row['previousSha256'])
            self.assertEqual(S.SCOPE, row['protocolScope']); self.assertTrue(row['syntheticOnly'])
            head = hashlib.sha256(json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()
        self.assertNotIn(CANARY, json.dumps(rows))
        return rows

    def fail_usage(self, fault='INCOMPLETE', index=0):
        self.transport.source.usage_fault = fault
        self.transport.source.scenario = S.SCENARIOS[index]
        self.prefix(index); scenario = self.begin(index)
        with self.assertRaises(S.B.P.PreparationError): self.session.sdk(request(scenario))
        return self.rows()

    def assert_closed(self):
        before = (self.folder / 'journal.jsonl').read_bytes()
        with patch.object(self.transport, 'request_observed') as sdk, patch.object(self.transport, 'request') as public:
            for call in (lambda: self.session.sdk(request(self.lease.current)),
                         lambda: self.session.public('/tmdb/3/tv/261145'),
                         lambda: self.session.control('/begin', {'scenario': 'A1'})):
                with self.assertRaises(S.B.P.PreparationError): call()
            sdk.assert_not_called(); public.assert_not_called()
        self.assertEqual(before, (self.folder / 'journal.jsonl').read_bytes())

    def test_a1_usage_rejection_records_once_before_unknown_and_never_received(self):
        rows = self.fail_usage()
        self.assertEqual(['SAFE_TRANSPORT_DIAGNOSTIC', S.EVENT, 'REMOTE_OUTCOME_UNKNOWN'], [r['stage'] for r in rows[-3:]])
        report = rows[-2]
        self.assertEqual(('STATUS', 'RESPONSE', 'AT'),
                         (report['condition'], report['contractStage'], report['fields']['outputLimitRelation']))
        self.assertEqual('CAPTURED_WIRE', report['fields']['requestMaximumOrigin'])
        self.assertEqual(1, sum(r['stage'] == S.EVENT for r in rows))
        self.assertEqual(0, sum(r['stage'] in {'RECEIVED', 'TURN_FINISHED'} for r in rows))
        self.assertEqual('0.02', str(self.lease.reserved))
        self.assertFalse(list(self.folder.glob('*-saved.json')))
        self.assert_closed()

    def test_a4_usage_rejection_preserves_prefix_and_prevents_classifier_and_save(self):
        rows = self.fail_usage(index=2)
        self.assertEqual('A4', rows[-2]['scenario'])
        self.assertEqual(3, sum(r['stage'] == 'RECEIVED' for r in rows))
        self.assertEqual(4, sum(r['stage'] == 'DISPATCHED' for r in rows))
        self.assertEqual(2, sum(r['stage'] == 'TURN_FINISHED' for r in rows))
        self.assertFalse(any(r['stage'] == 'FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2' for r in rows))
        self.assertFalse((self.folder / 'A4-saved.json').exists())
        self.assertEqual('0.29', str(self.lease.reserved)); self.assert_closed()

    def test_preceding_projection_and_downstream_total_failures_are_not_usage_diagnostics(self):
        for fault, terminal in (('NULL_USAGE', 'REMOTE_OUTCOME_UNKNOWN'), ('BAD_TOTAL', 'STOPPED_REVIEW_REQUIRED')):
            with self.subTest(fault=fault):
                if self.lease.stopped: self.setUp()
                rows = self.fail_usage(fault)
                self.assertEqual(terminal, rows[-1]['stage'])
                self.assertFalse(any(r['stage'] == S.EVENT for r in rows))
                self.assertFalse(any(r['stage'] == 'RECEIVED' for r in rows))
                self.assert_closed()

    def test_usage_diagnostic_before_and_after_append_fault_never_reopens_or_retries(self):
        for after in (False, True):
            if self.lease.stopped: self.setUp()
            original = S.B.ledger.durable
            def fail(path, value, mode='x'):
                if isinstance(value, dict) and value.get('stage') == S.EVENT:
                    if after: original(path, value, mode)
                    raise OSError(CANARY)
                return original(path, value, mode)
            with patch.object(S.B.ledger, 'durable', side_effect=fail): rows = self.fail_usage()
            self.assertEqual(int(after), sum(r['stage'] == S.EVENT for r in rows))
            self.assertEqual('0.02', str(self.lease.reserved)); self.assertTrue(self.lease.stopped)
            self.assertEqual(S.EVENT if after else 'SAFE_TRANSPORT_DIAGNOSTIC', rows[-1]['stage'])
            self.assert_closed()

    def test_legacy_transport_append_fault_prevents_new_usage_row(self):
        original = S.B.ledger.durable
        def fail(path, value, mode='x'):
            if isinstance(value, dict) and value.get('stage') == 'SAFE_TRANSPORT_DIAGNOSTIC':
                original(path, value, mode); raise OSError(CANARY)
            return original(path, value, mode)
        with patch.object(S.B.ledger, 'durable', side_effect=fail): rows = self.fail_usage()
        self.assertEqual('SAFE_TRANSPORT_DIAGNOSTIC', rows[-1]['stage'])
        self.assertFalse(any(r['stage'] == S.EVENT for r in rows)); self.assert_closed()

    def test_stop_after_legacy_confirmation_suppresses_new_usage_row(self):
        original = self.lease.event
        def stop(stage, values):
            original(stage, values)
            if stage == 'SAFE_TRANSPORT_DIAGNOSTIC': self.lease.stopped = True
        with patch.object(self.lease, 'event', side_effect=stop): rows = self.fail_usage()
        self.assertFalse(any(r['stage'] == S.EVENT for r in rows))
        self.assertEqual('SAFE_TRANSPORT_DIAGNOSTIC', rows[-1]['stage']); self.assert_closed()

    def test_worker_timeout_has_no_new_usage_row_after_late_result(self):
        self.test_timeout_late_worker_cannot_publish_classifier_or_change_journal()
        self.assertFalse(any(r['stage'] == S.EVENT for r in self.rows()))

    def test_request_wire_and_budget_guards_still_precede_reservation(self):
        scenario = self.begin(0); value = S.B.decode(request(scenario))
        before = (self.folder / 'journal.jsonl').read_bytes()
        for update in ({'max_output_tokens': 801}, {'store': True}, {'model': CANARY}):
            with self.assertRaises(S.B.P.PreparationError):
                self.session.sdk(json.dumps(dict(value, **update)).encode())
        self.assertEqual(before, (self.folder / 'journal.jsonl').read_bytes())
        self.assertEqual('0', str(self.lease.reserved))

    def test_usage_capture_is_same_caller_and_single_authority_call(self):
        self.transport.source.usage_fault = 'INCOMPLETE'
        scenario = self.begin(0); owner = threading.get_ident(); threads = []
        original = S.B.usage
        def guard(*args): threads.append(threading.get_ident()); return original(*args)
        with patch.object(S.B, 'usage', side_effect=guard) as authority:
            with self.assertRaises(S.B.P.PreparationError): self.session.sdk(request(scenario))
            authority.assert_called_once()
        self.assertEqual([owner], threads)


class GuardTests(unittest.TestCase):
    def test_disabled_and_cli_live_modes_do_not_create_lease_or_load_secrets(self):
        with patch.object(S, 'Lease') as lease, patch.object(S.V, 'load_private') as private, \
             patch.object(S.V, 'claim') as claim, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(0, S.main([]))
            with self.assertRaises(S.B.P.PreparationError): S.create_session(S.ROOT / S.OFFLINE / uuid.uuid4().hex)
            lease.assert_not_called(); private.assert_not_called(); claim.assert_not_called()
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit): S.main(['--live'])

    def test_only_exclusive_new_synthetic_directory_and_closed_transport_are_accepted(self):
        for path in (S.ROOT / S.V.PAID, S.ROOT / S.V.REGISTRY,
                     S.ROOT / S.OFFLINE / 'not-a-new-id'):
            with self.assertRaises(S.B.P.PreparationError): S.Lease(path)
        folder = S.ROOT / S.OFFLINE / uuid.uuid4().hex
        lease = S.Lease(folder)
        before = (folder / 'journal.jsonl').read_bytes()
        with self.assertRaises(S.B.P.PreparationError): S.Lease(folder)
        with self.assertRaises(S.B.P.PreparationError): S.Session(lease, Mock(), enabled=True)
        self.assertEqual(before, (folder / 'journal.jsonl').read_bytes())

    def test_sdk_sibling_has_only_offline_gate_and_receive_seam_differences(self):
        old = ast.parse(inspect.getsource(S.V.Session.sdk).lstrip()).body[0]
        new = ast.parse(inspect.getsource(S.Session.sdk).lstrip()).body[0]
        # SDK body uses identical frozen wire/limits/permit/classifier sequence; compare
        # normalized source after removing only APPROVED guard and replacing receive.
        def normalize(node):
            class Norm(ast.NodeTransformer):
                def visit_Attribute(self, item):
                    item = self.generic_visit(item)
                    if isinstance(item.value, ast.Name) and item.value.id == 'V' and item.attr == 'F':
                        return ast.Name(id='F', ctx=ast.Load())
                    if isinstance(item.value, ast.Name) and item.value.id == 'B' and item.attr == 'require':
                        return ast.Name(id='require', ctx=ast.Load())
                    if isinstance(item.value, ast.Name) and item.value.id == 'X' and item.attr == 'receive':
                        return ast.Name(id='receive', ctx=ast.Load())
                    return item
                def visit_Expr(self, item):
                    if isinstance(item.value,ast.Call) and ast.unparse(item.value.func)=='self.lease.guard':return None
                    return self.generic_visit(item)
                def visit_If(self, item):
                    if 'APPROVED' in ast.unparse(item.test): return None
                    return self.generic_visit(item)
            return ast.dump(Norm().visit(node), include_attributes=False)
        self.assertEqual(normalize(old), normalize(new))


class FakeApprovedSessionTests(SessionTests):
    def setUp(self):
        super().setUp()
        self.session.mode = 'APPROVED'  # Same closed synthetic types; no operational claim.


def fixture():
    """Strict synthetic root and public memory evidence. Never an operational approval."""
    root = S.ROOT / S.OFFLINE / uuid.uuid4().hex; root.mkdir(parents=True)
    clock = [datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc)]
    engine = A.sandbox(root, lambda: clock[0]); write = A.V.write; stamp = clock[0].isoformat()
    write(root / 'synthetic-only.json', dict(syntheticOnly=True))
    write(engine.path('manifest'), dict(syntheticOnly=True, status='SYNTHETIC_NOT_REAL_PREPARATION'))
    engine.path('contract').write_text('SYNTHETIC_NOT_OPERATIONAL_APPROVAL', encoding='utf-8')
    policy = A.read(S.C.C.ROOT / G.POLICY_PATH); write(engine.path('policy'), policy)
    context = dict(sourceManifestSha256=A.sha(engine.path('manifest')),
        executionArtifacts=dict(working=A.sha(engine.path('manifest')), eclipse='b'*64),
        contractSha256=A.sha(engine.path('contract')), parentEvidenceSha256='d'*64,
        billingPolicySha256=A.sha(engine.path('policy')),
        parentRegistries={k:dict(launchId='e'*32,sha256='f'*64,approvalSha256='a'*64) for k in ('v1','v2','v3','v4')},
        parentTerminals={k:dict(stage='REMOTE_OUTCOME_UNKNOWN',scenario='A1',reservedUsd='0.02',journalSha256='a'*64) for k in ('v1','v2','v3','v4')})
    write(root / 'synthetic-context.json', context)
    common = {k:deepcopy(context[k]) for k in ('sourceManifestSha256','executionArtifacts','contractSha256','parentEvidenceSha256','billingPolicySha256')}
    read_approval = dict(common, schemaVersion=1, scope=A.READONLY, explicitReadOnly=True,
        approvedAt=(clock[0]-timedelta(seconds=1)).isoformat(), expiresAt=(clock[0]+timedelta(minutes=20)).isoformat(),
        maxTmdbGets=4, maxDatabaseBatches=2, maxAccountHttpRequests=5)
    write(engine.path('readApproval'), read_approval)
    return engine, clock


def ready(engine):
    approval = engine.read_claim(); folder = engine.path('fresh'); write = A.V.write; stamp = engine.now().isoformat()
    local = A.V.local('\n'.join(json.dumps(row) for row in public_rows())); local['observedAt'] = stamp
    for i,name in enumerate(('local-initial','local-final'),1):
        write(folder / name / 'attempt.lock', dict(batch=i, reservedAt=stamp))
        write(folder / name / 'report.json', deepcopy(local))
    identities=[]
    for media,tid,title,date in (('TV',261145,'어메이징 디지털 서커스','2023-10-13'),
                               ('MOVIE',1154154,'대도시의 사랑법','2024-10-01'),('TV',236956,'대도시의 사랑법','2024-10-21')):
        identities.append(dict(media=media,tmdbId=tid,title=title,releaseDate=date,
            sourceUrl='https://www.themoviedb.org/'+('tv/' if media=='TV' else 'movie/')+str(tid),fetchedAt=stamp))
    for i,kind in enumerate(A.KINDS,1):write(folder/f'tmdb/attempt-{i}.lock',dict(sequence=i,kind=kind,reservedAt=stamp))
    write(folder/'tmdb/report.json',dict(status='V8_PUBLIC_IDENTITIES_OBSERVED',identities=identities,tmdbGets=4,finishedAt=stamp))
    engine.start_account_phase()
    for i,(method,path) in enumerate((('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages')),1):
        write(folder/f'account-attempt-{i}.lock',dict(sequence=i,method=method,path=path))
    write(folder/'account-report.json',dict(status='ACCOUNT_AUTH_READINESS_PASS',observedAt=stamp,accountIds=[16,17],
        loginStatuses=[200,200],authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,httpRequests=5,
        openAiCalls=0,tmdbCalls=0,applicationWriteEndpointsCalled=0,jwtSignatureVerified=True))
    paths=('local-initial/report.json','tmdb/report.json','local-final/report.json','account-report.json')
    report=dict(scope=A.READONLY,status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED',observedAt=stamp,
        sourceManifestSha256=A.sha(engine.path('manifest')),readOnlyApproval=approval,
        evidenceSha256={r:A.sha(folder/r) for r in paths},receiptSha256={r:A.sha(folder/r) for r in A.RECEIPTS},
        tmdbGets=4,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,paidExecutionApproved=False)
    write(folder/'readiness.json',report)
    policy=A.read(engine.path('policy'))
    facts=dict(pricing=dict(model='gpt-6-luna',tier='Standard',regionalProcessing=False,extraPaidOptions=False,
        shortInputPerMillion='0.10',shortOutputPerMillion='0.50',longInputPerMillion='0.20',longOutputPerMillion='0.75',
        webSearchPerCall='0.01',contextWindow=1050000,sourceUrl='https://developers.openai.com/api/docs/pricing',observedAt=stamp),
        billing=dict(policy=A.V.POLICY,policySha256=A.sha(engine.path('policy')),confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.89',
            lastConfirmationReceivedAt=policy['lastConfirmationReceivedAt'],currentSpendVerified=False,additionalExternalUsage='UNVERIFIED',allPendingIncluded='UNVERIFIED'),
        sourceReview=dict(observedAt=stamp,allowedDomains={k:sorted(v) for k,v in A.B.DOMAINS.items()},reviewReady=True,humanReview='PENDING'))
    write(folder/'operator-facts.json',facts)
    ctx=engine.context()
    paid=dict(ctx,schemaVersion=1,scope=A.SCOPE,explicitPaidExecution=True,explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly=True,
        readinessSha256=A.sha(folder/'readiness.json'),operatorFactsSha256=A.sha(folder/'operator-facts.json'),
        readinessDirectory=S.C.FRESH,accountIds=[16,17],approvedAt=approval['approvedAt'],expiresAt=approval['expiresAt'],
        budgetBasis='USER_SELECTED_HISTORICAL_WITH_UNRESOLVED',overallLimitUsd='5.00',confirmedSpendUsd='0.95',
        unresolvedReservationsUsd='0.89',newCapUsd='1.50',limits=dict(S.V.LIMITS),checks={k:'READY' for k in G.CHECKS})
    write(engine.path('paidApproval'),paid)
    return report,facts,paid


class GateTests(unittest.TestCase):
    def setUp(self): self.engine,self.clock=fixture()

    def rewrite(self,path,value):path.write_text(json.dumps(value,ensure_ascii=False),encoding='utf-8')

    def test_read_claim_is_single_use_and_never_a_paid_approval(self):
        e=self.engine;e.read_claim()
        self.assertTrue(A.read(e.path('fresh')/'run.lock')['syntheticOnly'])
        with self.assertRaises(S.B.P.PreparationError):e.read_claim()
        self.assertFalse(e.path('registry').exists());self.assertFalse(e.path('paid').exists())
        with self.assertRaises((OSError,S.B.P.PreparationError)):e.paid_claim()

    def test_read_and_paid_empty_partial_directories_are_permanently_consumed(self):
        e=self.engine;e.path('fresh').mkdir()
        with self.assertRaises(S.B.P.PreparationError):e.read_claim()
        e,_=fixture();ready(e);e.path('registry').mkdir()
        with self.assertRaises(S.B.P.PreparationError):e.paid_claim()

    def test_read_and_paid_fsync_failure_retains_slot_without_key_lookup(self):
        for paid in (False,True):
            e,_=fixture()
            if paid:ready(e)
            target=e.path('registry' if paid else 'fresh')
            original=A.B.ledger.durable
            def fail(path,value,mode='x'):
                if path.parent==target:raise OSError(CANARY)
                return original(path,value,mode)
            with patch.object(A.B.ledger,'durable',side_effect=fail),patch.object(S.V,'load_private') as private:
                with self.assertRaises(S.B.P.PreparationError):(e.paid_claim if paid else e.read_claim)()
                private.assert_not_called()
            self.assertTrue(target.is_dir())
            with self.assertRaises(S.B.P.PreparationError):(e.paid_claim if paid else e.read_claim)()

    def test_new_readiness_and_facts_then_grant_owner_bind_pass_synthetically(self):
        e=self.engine;ready(e);e.validate_readiness();e.paid_gate()
        grant=e.paid_claim();lease=S.Lease(e.path('paid'),grant=grant);grant.validate()
        self.assertTrue(lease.synthetic);self.assertTrue(A.read(e.path('registry')/'successor.lock')['syntheticOnly'])
        self.assertEqual(lease.owner,A.read(e.path('paid')/'activation-binding.json')['owner'])

    def test_approval_bytes_change_after_claim_is_rejected(self):
        e=self.engine;ready(e);grant=e.paid_claim()
        e.path('paidApproval').write_bytes(e.path('paidApproval').read_bytes()+b' ')
        with self.assertRaises(S.B.P.PreparationError):grant.validate(before_run=True)

    def test_owner_launch_registry_and_stopped_marker_tamper_are_rejected(self):
        for kind in ('owner','launch','registry','stopped'):
            e,_=fixture();ready(e);grant=e.paid_claim();S.Lease(e.path('paid'),grant=grant)
            if kind=='stopped':A.V.write(e.path('paid')/'stopped.json',dict(syntheticOnly=True))
            else:
                path=e.path('registry')/'successor.lock' if kind=='registry' else e.path('paid')/'activation-binding.json'
                value=A.read(path);value['owner' if kind=='owner' else 'launchId']='0'*32;self.rewrite(path,value)
            with self.subTest(kind=kind),self.assertRaises(S.B.P.PreparationError):grant.validate()

    def test_expired_future_naive_wrong_scope_and_bool_limits_never_claim(self):
        for change in ({'scope':S.V.SCOPE},{'explicitReadOnly':False},{'maxTmdbGets':True},
                       {'approvedAt':'2026-12-03T00:00:00'}, {'approvedAt':(self.clock[0]+timedelta(seconds=1)).isoformat()},
                       {'expiresAt':self.clock[0].isoformat()},{'unknown':CANARY}):
            e,_=fixture();value=A.read(e.path('readApproval'));value.update(change);self.rewrite(e.path('readApproval'),value)
            with self.assertRaises((ValueError,S.B.P.PreparationError)):e.read_claim()
            self.assertFalse(e.path('fresh').exists())

    def test_read_receipts_evidence_types_and_order_tamper_reject(self):
        for kind in ('receipt','identity','account-bool','local-order','readiness-extra'):
            e,_=fixture();report,_,_=ready(e);folder=e.path('fresh')
            if kind=='receipt':path=folder/'tmdb/attempt-1.lock';value=A.read(path);value['sequence']=True
            elif kind=='identity':path=folder/'tmdb/report.json';value=A.read(path);value['identities'][0]['tmdbId']=236956
            elif kind=='account-bool':path=folder/'account-report.json';value=A.read(path);value['httpRequests']=True
            elif kind=='local-order':path=folder/'local-final/attempt.lock';value=A.read(path);value['reservedAt']=(e.now()+timedelta(seconds=1)).isoformat()
            else:path=folder/'readiness.json';value=A.read(path);value['extra']=CANARY
            self.rewrite(path,value)
            # Even if the synthetic reporter refreshes a digest, semantic checks must still reject.
            if kind!='readiness-extra':
                for key in ('evidenceSha256','receiptSha256'):
                    rel=path.relative_to(folder).as_posix()
                    if rel in report[key]:report[key][rel]=A.sha(path)
                self.rewrite(folder/'readiness.json',report)
            with self.subTest(kind=kind),self.assertRaises(S.B.P.PreparationError):e.validate_readiness()

    def test_stale_pricing_policy_source_review_and_wrong_budget_reject(self):
        for kind in ('pricing','billing','source','budget','parent','accounts','unready'):
            e,_=fixture();_,facts,paid=ready(e)
            if kind=='pricing':facts['pricing']['observedAt']=(e.now()-timedelta(hours=1)).isoformat()
            elif kind=='billing':facts['billing']['unresolvedReservationsUsd']='0.85'
            elif kind=='source':facts['sourceReview']['humanReview']='APPROVED'
            elif kind=='budget':paid['newCapUsd']=1.5
            elif kind=='parent':paid['parentRegistries'].pop('v3')
            elif kind=='accounts':paid['accountIds']=[1,2]
            else:paid['checks']['usageDiagnosticMockVerified']='PENDING'
            self.rewrite(e.path('fresh')/'operator-facts.json',facts)
            paid['operatorFactsSha256']=A.sha(e.path('fresh')/'operator-facts.json');self.rewrite(e.path('paidApproval'),paid)
            with self.subTest(kind=kind),self.assertRaises(S.B.P.PreparationError):e.paid_claim()
            self.assertFalse(e.path('registry').exists())

    def test_unreviewed_sibling_and_expiry_after_claim_deny_next_action(self):
        e=self.engine;ready(e);(e.root/'synthetic-registry-unreviewed').mkdir()
        with self.assertRaises(S.B.P.PreparationError):e.paid_claim()
        e,clock=fixture();ready(e);grant=e.paid_claim();S.Lease(e.path('paid'),grant=grant)
        clock[0]+=timedelta(minutes=21)
        with self.assertRaises(S.B.P.PreparationError):grant.validate()

    def test_read_and_paid_thread_races_have_one_winner(self):
        for paid in (False,True):
            e,_=fixture()
            if paid:ready(e)
            def attempt():
                try:(e.paid_claim if paid else e.read_claim)();return 1
                except (OSError,S.B.P.PreparationError):return 0
            with ThreadPoolExecutor(max_workers=4) as pool:self.assertEqual(1,sum(pool.map(lambda _:attempt(),range(4))))

    def test_real_transport_and_grant_constructor_reject_synthetic_or_forged_inputs(self):
        e=self.engine;ready(e);grant=e.paid_claim()
        with patch.object(S.V,'load_private') as private,patch.object(S.V,'tls_factory') as tls:
            for invalid in (None,Mock(),grant):
                with self.assertRaises(S.B.P.PreparationError):S.ApprovedTransport(invalid)
            private.assert_not_called();tls.assert_not_called()
        with self.assertRaises(S.B.P.PreparationError):A.Grant(object(),e,{})

    def test_noncanonical_operational_roots_and_synthetic_aliases_reject(self):
        for root in (S.C.ECLIPSE,S.ROOT/'..',self.engine.root):
            with self.assertRaises(S.B.P.PreparationError):A._Engine(root)
        for root in (S.C.CANONICAL,self.engine.root/'..'/uuid.uuid4().hex):
            with self.assertRaises(S.B.P.PreparationError):A.sandbox(root)

    def test_driver_start_is_single_use_and_bound_to_owner_launch(self):
        e=self.engine;ready(e);grant=e.paid_claim();S.Lease(e.path('paid'),grant=grant)
        grant.start_driver()
        self.assertTrue(A.read(e.path('paid')/'driver-start.lock')['syntheticOnly'])
        with self.assertRaises(OSError):grant.start_driver()
        value=A.read(e.path('paid')/'driver-start.lock');value['launchId']='0'*32
        self.rewrite(e.path('paid')/'driver-start.lock',value)
        with self.assertRaises(S.B.P.PreparationError):grant.validate()

    def test_partial_driver_marker_is_consumed_and_never_repaired(self):
        e=self.engine;ready(e);grant=e.paid_claim();S.Lease(e.path('paid'),grant=grant)
        marker=e.path('paid')/'driver-start.lock';marker.write_bytes(b'')
        with self.assertRaises((ValueError,S.B.P.PreparationError)):grant.start_driver()
        self.assertEqual(b'',marker.read_bytes())

    def test_policy_claims_remain_historical_even_with_refreshed_synthetic_fact_hash(self):
        e=self.engine;_,facts,_=ready(e);policy=A.read(e.path('policy'));policy['newPaidExecutionApproved']=True
        self.rewrite(e.path('policy'),policy);facts['billing']['policySha256']=A.sha(e.path('policy'))
        with self.assertRaises(S.B.P.PreparationError):e.validate_facts(facts)

    def test_receive_requires_dispatched_permit_before_any_transport(self):
        folder=S.ROOT/S.OFFLINE/uuid.uuid4().hex;lease=S.Lease(folder);transport=S.SyntheticTransport()
        raw=b'{"max_output_tokens":16}';before=(folder/'journal.jsonl').read_bytes()
        with patch.object(transport,'request_observed') as send:
            with self.assertRaises(S.B.P.PreparationError):S.receive(transport,raw,20,dict(max_output_tokens=16),'CLASSIFY',lease,S.time.monotonic)
            send.assert_not_called()
        self.assertEqual(before,(folder/'journal.jsonl').read_bytes())

    def test_read_approval_raw_bytes_and_virtual_links_are_not_reusable(self):
        e=self.engine;e.read_claim();e.path('readApproval').write_bytes(e.path('readApproval').read_bytes()+b' ')
        with self.assertRaises(S.B.P.PreparationError):e.read_gate(claimed=True)
        candidate=S.ROOT/S.OFFLINE/uuid.uuid4().hex
        for name in ('is_symlink','is_junction'):
            with patch.object(type(candidate),name,side_effect=lambda:True):
                with self.assertRaises(S.B.P.PreparationError):A.sandbox(candidate)

    def test_reconstructed_registry_must_still_match_all_approval_pins(self):
        e=self.engine;ready(e);grant=e.paid_claim();value=deepcopy(grant.binding)
        value['executionArtifacts']['eclipse']='0'*64
        self.rewrite(e.path('registry')/'successor.lock',value)
        with self.assertRaises(S.B.P.PreparationError):e.paid_gate(value)


class GrantedSessionTests(legacy_tests.FailureLifetimeTests):
    def setUp(self):
        self.engine,self.wall=fixture();ready(self.engine);self.grant=self.engine.paid_claim()
        self.clock=[0.0];self.folder=self.engine.path('paid')
        self.lease=S.Lease(self.folder,lambda:self.clock[0],grant=self.grant)
        self.grant.start_driver()
        self.transport=S.SyntheticTransport()
        self.session=S.Session(self.lease,self.transport,enabled=True,mode='APPROVED',
            advance=lambda n:self.clock.__setitem__(0,self.clock[0]+n))
        self.session.control('/rooms',dict(A=1,B=2,C=3,D=4))

    def rows(self):
        rows=[json.loads(line) for line in (self.folder/'journal.jsonl').read_text(encoding='utf-8').splitlines()]
        self.assertTrue(all(row['syntheticOnly'] is True and row['protocolScope']==S.SCOPE for row in rows))
        self.assertNotIn(CANARY,json.dumps(rows));return rows

    def test_expiry_after_dispatched_fsync_prevents_transport_and_retains_reservation(self):
        scenario=self.begin(0);original=self.lease.event
        def expire(stage,values):
            original(stage,values)
            if stage=='DISPATCHED':self.wall[0]+=timedelta(minutes=21)
        with patch.object(self.lease,'event',side_effect=expire),patch.object(self.transport,'request_observed') as transport:
            with self.assertRaises(S.B.P.PreparationError):self.session.sdk(request(scenario))
            transport.assert_not_called()
        self.assertEqual('0.02',str(self.lease.reserved));self.assertTrue(self.lease.stopped)
        self.assertFalse(any(r['stage']==S.EVENT for r in self.rows()))


from test_external_turn_timing_diagnostics import GuardBudgetTests as _BudgetReference

class V8GuardBudgetTests(_BudgetReference):
    setUp = GrantedSessionTests.setUp
    rows = GrantedSessionTests.rows
    begin = legacy_tests.FailureLifetimeTests.begin

# The imported base is a helper, not a second discovery target.
del _BudgetReference

if __name__ == '__main__': unittest.main()




