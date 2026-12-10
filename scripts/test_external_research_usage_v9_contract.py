"""Independent public fixtures only. Audit forbids network/private registry/processes."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from io import StringIO
from contextlib import redirect_stdout
import hashlib
import json
from pathlib import Path
import shutil
import sys
import unittest
from unittest.mock import patch
import uuid

import external_research_usage_v9_contract as C


def deny(event, args):
    if event.startswith(('socket.', 'winreg.')) or event in ('subprocess.Popen', 'os.system'):
        raise AssertionError('V9_TEST_EXTERNAL_ACCESS_FORBIDDEN')
sys.addaudithook(deny)


NOW = datetime(2026, 12, 5, 10, tzinfo=timezone.utc)


def put(root, rel, value):
    p = root/rel; p.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(value, sort_keys=True).encode(); p.write_bytes(raw)
    return hashlib.sha256(raw).hexdigest()


def fixture(prepared=None):
    root = C.frozen.ROOT/C.OFFLINE/uuid.uuid4().hex
    root.mkdir(parents=True)
    if prepared is None:
        prepared = dict(schemaVersion=1, scope=C.SCOPE, status='PREPARED_NOT_APPROVED', liveReady=False,
            paidExecutionApproved=False, executionArtifacts=dict(working='a'*64, eclipse='b'*64),
            contractSha256='c'*64, parentEvidenceSha256=C.PARENT_SHA, billingPolicySha256=C.POLICY_SHA,
            limits=deepcopy(C.frozen.V.LIMITS), registry=C.REGISTRY, paidDirectory=C.PAID,
            readinessDirectory=C.FRESH,
            parentRegistries={k: dict(launchId='d'*32, approvalSha256='e'*64, sha256='f'*64) for k in ('v1','v2','v3','v4','v6')},
            parentTerminals={k: dict(stage='DRIVER_STOPPED_REVIEW_REQUIRED', scenario=None, reservedUsd='0', journalSha256='1'*64) for k in ('v1','v2','v3','v4','v6')})
    h = put(root, C.PREPARED, prepared)
    common = {k: deepcopy(prepared[k]) for k in ('executionArtifacts','contractSha256','parentEvidenceSha256','billingPolicySha256')}
    common.update(schemaVersion=1, sourceManifestSha256=prepared['executionArtifacts']['working'],
        approvedAt=NOW.isoformat(), expiresAt=(NOW+timedelta(minutes=30)).isoformat())
    read = dict(common, scope=C.READONLY, explicitReadOnly=True, maxTmdbGets=4, maxDatabaseBatches=2, maxAccountHttpRequests=5)
    put(root,C.READ_APPROVAL,read)
    paid = dict(common, scope=C.SCOPE, explicitPaidExecution=True, **{C.SUCCESSOR:True},
        parentRegistries=prepared['parentRegistries'],parentTerminals=prepared['parentTerminals'],
        readinessSha256=put(root,C.FRESH+'/readiness.json',dict(syntheticOnly=True, status='HASH_ONLY_NOT_READINESS_CERTIFIED')),
        operatorFactsSha256=put(root,C.FRESH+'/operator-facts.json',dict(syntheticOnly=True, status='HASH_ONLY_NOT_FACTS_CERTIFIED')),
        readinessDirectory=C.FRESH,accountIds=[16,17],limits=prepared['limits'],checks={k:'READY' for k in C.frozen.CHECKS},
        overallLimitUsd='5.00',confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.89',newCapUsd='1.50',
        budgetBasis='USER_SELECTED_HISTORICAL_WITH_UNRESOLVED')
    approval_sha=put(root,C.PAID_APPROVAL,paid)
    claim={k:deepcopy(paid[k]) for k in C.CLAIM_KEYS if k in paid}
    claim.update(scope=C.SCOPE,state='CONSUMED_NO_RESUME',canonicalRunPath=C.PAID,launchId='2'*32,approvalSha256=approval_sha,syntheticOnly=False)
    run=dict(scope=C.SCOPE,state='CLAIMED_NO_REQUESTS',owner='3'*32,syntheticOnly=False)
    hello=dict(scope=C.SCOPE,mode='APPROVED',accountIds=[16,17],syntheticOnly=False,launchId=claim['launchId'],approvalSha256=approval_sha,owner=run['owner'])
    put(root,C.REGISTRY+'/successor.lock',claim);put(root,C.PAID+'/run.lock',run)
    return C.PublicReader(root,h,fixture=True),hello,prepared,read,paid


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.roots=[];self.authority=object.__new__(C.EvidenceAuthority)
        self.verify=patch.object(C.EvidenceAuthority,'verify',return_value=None).start()
        self.addCleanup(patch.stopall)
        self.addCleanup(self.cleanup)
    def cleanup(self):
        for root in self.roots:shutil.rmtree(root)
    def new(self):
        values=fixture();self.roots.append(values[0].root);return values
    def inspect(self,r,h):return r.inspect_binding(h,self.authority,current=NOW)
    def test_independent_honest_records_flow_unchanged_to_wire(self):
        r,h,p,read,paid=self.new();before=deepcopy(h)
        result=self.inspect(r,h)
        self.assertEqual('V9_BINDING_REVIEW_ONLY',result['status']);self.assertFalse(result['operationallyApproved'])
        self.assertTrue(result['syntheticOnly']);self.assertEqual(h,before)
        self.assertEqual(h,result['hello']);self.assertIn(C.REGISTRY,C.binding_wire(result))
        self.verify.assert_called_once_with(p)
    def test_success_cannot_be_reused(self):
        r,h,*_=self.new();self.inspect(r,h)
        with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_CONSUMED$'):self.inspect(r,h)
    def test_failure_stays_consumed_after_repair(self):
        r,h,*_=self.new();bad=deepcopy(h);bad['owner']='4'*32
        with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_BINDING$'):self.inspect(r,bad)
        with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_CONSUMED$'):self.inspect(r,h)
        self.verify.assert_not_called()
    def test_v8_or_registry_v6_never_accepted(self):
        for key,value in (('scope','EXTERNAL_RESEARCH_USAGE_V8'),('registry','target/external-integration-paid-registry-v6')):
            r,h,p,*_=self.new();p[key]=value;r.prepared_sha256=put(r.root,C.PREPARED,p)
            with self.subTest(key=key),self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PREPARED$'):self.inspect(r,h)
    def test_prepared_exact_schema_and_nonapproval_flags(self):
        for key,value in (('liveReady',True),('paidExecutionApproved',True),('schemaVersion',True),('extra','CANARY_PRIVATE')):
            r,h,p,*_=self.new();p[key]=value;r.prepared_sha256=put(r.root,C.PREPARED,p)
            with self.subTest(key=key),self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PREPARED$'):self.inspect(r,h)
    def test_approval_missing_null_falsy_truthy_wrong_types(self):
        for value in (None,False,0,1,'true',[],{},True):
            r,h,p,read,paid=self.new()
            if value is True:paid.pop('explicitPaidExecution')
            else:paid['explicitPaidExecution']=value
            put(r.root,C.PAID_APPROVAL,paid)
            with self.subTest(value=value),self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_APPROVAL$'):self.inspect(r,h)
    def test_old_approval_and_parent_sets_rejected(self):
        for mutate in ('oldscope','oldflag','missingparent','extra_parent'):
            r,h,p,read,paid=self.new()
            if mutate=='oldscope':paid['scope']='EXTERNAL_RESEARCH_USAGE_V8'
            elif mutate=='oldflag':paid['explicitSuccessorOfConsumedV1V2V3V4AndV7ReadOnly']=paid.pop(C.SUCCESSOR)
            elif mutate=='missingparent':paid['parentRegistries'].pop('v6')
            else:paid['parentRegistries']['v5']=paid['parentRegistries']['v4']
            put(r.root,C.PAID_APPROVAL,paid)
            with self.subTest(mutate=mutate),self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_APPROVAL$'):self.inspect(r,h)
    def test_expiry_future_naive_and_overlong_window(self):
        for start,end in ((NOW-timedelta(hours=1),NOW),(NOW+timedelta(seconds=1),NOW+timedelta(minutes=20)),
                (NOW.replace(tzinfo=None),NOW+timedelta(minutes=20)),(NOW,NOW+timedelta(minutes=31))):
            r,h,p,read,paid=self.new();paid.update(approvedAt=start.isoformat(),expiresAt=end.isoformat());put(r.root,C.PAID_APPROVAL,paid)
            with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_APPROVAL$'):self.inspect(r,h)
    def test_read_approval_still_required_and_bounded(self):
        for key,value in (('maxTmdbGets',5),('maxDatabaseBatches',True),('scope',C.SCOPE)):
            r,h,p,read,_=self.new();read[key]=value;put(r.root,C.READ_APPROVAL,read)
            with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_APPROVAL$'):self.inspect(r,h)
    def test_limits_budget_and_accounts_cannot_be_changed(self):
        for key,value in (('newCapUsd','1.51'),('unresolvedReservationsUsd','0.87'),('accountIds',[1,2]),('limits',{})):
            r,h,p,read,paid=self.new();paid[key]=value;put(r.root,C.PAID_APPROVAL,paid)
            with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_APPROVAL$'):self.inspect(r,h)
    def test_byte_hashes_bind_preparation_approval_and_evidence(self):
        for rel,phase in ((C.PREPARED,'PREPARED'),(C.PAID_APPROVAL,'BINDING'),(C.FRESH+'/readiness.json','APPROVAL'),(C.FRESH+'/operator-facts.json','APPROVAL')):
            r,h,*_=self.new();path=r.root/rel;path.write_bytes(path.read_bytes()+b' ')
            with self.subTest(rel=rel),self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_'+phase+'$'):self.inspect(r,h)
    def test_claim_run_and_hello_field_tampering(self):
        for target,key,value in (('claim','canonicalRunPath','target/external-research-usage-v8-approved-v1'),('claim','launchId','4'*32),
                ('claim','parentEvidenceSha256','0'*64),('claim','scope','EXTERNAL_RESEARCH_USAGE_V8'),('run','owner','5'*32),
                ('run','state','STOPPED'),('hello','syntheticOnly',True),('hello','accountIds',[16,True]),('hello','mode','READ_ONLY')):
            r,h,*_=self.new()
            if target=='hello':h[key]=value
            else:
                rel=C.REGISTRY+'/successor.lock' if target=='claim' else C.PAID+'/run.lock'
                doc=C.decode((r.root/rel).read_bytes());doc[key]=value;put(r.root,rel,doc)
            with self.subTest(target=target,key=key),self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_BINDING$'):self.inspect(r,h)
    def test_first_rejection_and_canary_not_disclosed(self):
        r,h,p,read,paid=self.new();paid['scope']='CANARY_SECRET_VALUE';put(r.root,C.PAID_APPROVAL,paid);h['owner']='also_bad'
        with self.assertRaises(C.Rejected) as e:self.inspect(r,h)
        self.assertEqual('V9_INSPECTION_APPROVAL',str(e.exception));self.verify.assert_not_called()
    def test_unknown_exception_message_withheld(self):
        r,h,*_=self.new();self.verify.side_effect=RuntimeError('CANARY_PRIVATE_KEY_AND_URL')
        with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PROOF$'):self.inspect(r,h)
    def test_record_reread_and_fail_after_proof(self):
        r,h,*_=self.new()
        self.verify.side_effect=lambda _:put(r.root,C.PAID+'/run.lock',{})
        with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_REREAD$'):self.inspect(r,h)
    def test_single_concurrent_winner(self):
        r,h,*_=self.new()
        def attempt():
            try:self.inspect(r,h);return True
            except C.Rejected:return False
        with ThreadPoolExecutor(2) as pool:self.assertEqual([False,True],sorted(pool.map(lambda _:attempt(),range(2))))
    def test_root_and_path_allowlists_before_open(self):
        r,h,*_=self.new()
        for rel in ('../secret','src/main/resources/application.properties','target/other.json'):
            with self.assertRaisesRegex(C.Rejected,'^V9_PATH_ALLOWLIST$'):r._read(rel)
        with self.assertRaisesRegex(C.Rejected,'^V9_FIXTURE_ROOT$'):C.PublicReader(C.frozen.ROOT,'a'*64,fixture=True)
        with self.assertRaisesRegex(C.Rejected,'^V9_CANONICAL_ONLY$'):C.PublicReader(C.frozen.ECLIPSE,'a'*64)
    def test_redirect_and_missing_are_closed(self):
        r,h,*_=self.new();(r.root/C.REGISTRY/'successor.lock').unlink()
        with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PREPARED$'):self.inspect(r,h)
        r,h,*_=self.new()
        with patch.object(Path,'resolve',return_value=C.frozen.ROOT):
            with self.assertRaisesRegex(C.Rejected,'^V9_REDIRECT$'):r._read(C.PREPARED)
    def test_size_shape_duplicate_and_json_limits(self):
        values=[b'',b'null',b'[]',b'{"scope":1,"scope":2}',b'{"x":NaN}',b'\xff',b' '* (C.MAX_BYTES+1),
            json.dumps({'x':list(range(C.MAX_NODES+1))}).encode(), ('{"x":'*20+'0'+'}'*20).encode()]
        for raw in values:
            with self.subTest(size=len(raw)),self.assertRaisesRegex(C.Rejected,'^V9_JSON_REJECTED$'):C.decode(raw)
    def test_file_size_and_change_during_open(self):
        r,h,*_=self.new();(r.root/C.PREPARED).write_bytes(b' '* (C.MAX_BYTES+1))
        with self.assertRaisesRegex(C.Rejected,'^V9_FILE_BOUND$'):r._read(C.PREPARED)
        r,h,*_=self.new()
        with patch('os.fstat',side_effect=OSError('CANARY')):
            with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PREPARED$'):self.inspect(r,h)
    def test_default_and_forged_authority_do_no_io(self):
        output=StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),redirect_stdout(output):self.assertEqual(0,C.main())
        self.assertIn('V9_PREPARATION_DISABLED',output.getvalue())
        r,h,*_=self.new()
        with patch.object(r,'_read',side_effect=AssertionError('NO_IO')) as read:
            with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PREPARED$'):r.inspect_binding(h,object(),current=NOW)
            read.assert_not_called()

    def test_reparse_component_refused_before_open(self):
        from types import SimpleNamespace
        r,h,*_=self.new()
        # Preserve resolve; inject the Windows reparse bit in the lstat observation.
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)),patch.object(Path,'open') as opened:
            with self.assertRaisesRegex(C.Rejected,'^V9_REDIRECT$'):r._read(C.PREPARED)
            opened.assert_not_called()

    def test_path_open_identity_swap_is_rejected(self):
        r,h,*_=self.new();path=r.root/C.PREPARED
        actual=Path.open
        def changed(p,*args,**kwargs):
            if p==path:
                with actual(p,'ab') as writer:writer.write(b' ')
            return actual(p,*args,**kwargs)
        with patch.object(Path,'open',changed):
            with self.assertRaisesRegex(C.Rejected,'^V9_FILE_CHANGED$'):r._read(C.PREPARED)

    def test_canonical_clock_cannot_be_overridden_before_io(self):
        reader=C.PublicReader(C.frozen.CANONICAL,'a'*64)
        with patch.object(reader,'_read') as read:
            with self.assertRaisesRegex(C.Rejected,'^V9_INSPECTION_PREPARED$'):reader.inspect_binding({},self.authority,current=NOW)
            read.assert_not_called()


def authority_index():
    sources=('scripts/external_research_usage_v9_contract.py','scripts/test_external_research_usage_v9_contract.py',
        'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9Binding.java',
        'src/test/java/com/example/recommend/chat/config/ExternalResearchUsageV9BindingTest.java',
        'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_CONTRACT_2026-12-05.md')
    return dict(schemaVersion=1,files={str(root/rel):'a'*64 for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE) for rel in sources},
        groups=[dict(directory=str(root/'target/external-research-usage-v9-contract-20261205/classes'),pattern='*.class',members=[]) for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE)])


class AuthorityTests(unittest.TestCase):
    def test_index_digest_coverage_and_defensive_copy(self):
        import external_fresh_artifact_proof as F
        index=authority_index();authority=C.EvidenceAuthority(index,F.digest(index));index['files'].clear()
        self.assertEqual(10,len(authority.index['files']))
        with self.assertRaisesRegex(C.Rejected,'^V9_INDEX_IDENTITY$'):C.EvidenceAuthority(authority_index(),'0'*64)
        for part in ('files','groups'):
            index=authority_index();index[part].clear()
            with self.assertRaises(C.Rejected):C.EvidenceAuthority(index,F.digest(index))

    def test_fresh_authorities_and_artifact_identity_remain_required(self):
        import external_fresh_artifact_proof as F
        import external_registry_gated_offline as old
        index=authority_index();authority=C.EvidenceAuthority(index,F.digest(index))
        reader,hello,prepared,*_=fixture()
        try:
            prepared['executionArtifacts']=authority.artifacts();prepared['contractSha256']='a'*64
            parent=dict(parentRegistries=deepcopy(prepared['parentRegistries']),parentTerminals=deepcopy(prepared['parentTerminals']))
            registry=prepared['parentRegistries']['v6']
            # Keep all authorities in the call path; mock only file observations.
            with patch.object(old.ReferenceProof,'preparation') as prep,patch.object(old.ReferenceProof,'parent') as prior,\
                 patch.object(C.frozen,'parent_evidence',return_value=parent),patch.object(C.frozen,'read',return_value=registry),\
                 patch.object(C.frozen,'sha',side_effect=lambda p:registry['sha256'] if p.name=='successor.lock' else '1'*64),\
                 patch.object(F,'verify') as fresh:
                for _ in range(2):authority.verify(prepared)
                self.assertEqual(2,prep.call_count);self.assertEqual(2,prior.call_count);self.assertEqual(2,fresh.call_count)
                prepared['executionArtifacts']['working']='0'*64
                with self.assertRaisesRegex(C.Rejected,'^V9_EXACT$'):authority.verify(prepared)
        finally:shutil.rmtree(reader.root)


if __name__=='__main__':unittest.main()
