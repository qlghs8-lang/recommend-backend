"""Public synthetic evidence only. No network, private setting or process access."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from datetime import timedelta
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import shutil
import unittest
from unittest.mock import patch

import external_research_usage_v9_semantic as S
import test_external_research_usage_v9_contract as base
from test_external_integration_v2_preflight import rows as public_rows
import external_fresh_artifact_proof as F

C = S.C


def rebind(root, hello):
    report = C.decode((root/C.FRESH/'readiness.json').read_bytes())
    for key, paths in (('evidenceSha256',S.EVIDENCE),('receiptSha256',S.frozen.RECEIPTS)):
        report[key] = {rel:S.sha((root/C.FRESH/rel).read_bytes()) for rel in paths}
    base.put(root,C.FRESH+'/readiness.json',report)
    paid=C.decode((root/C.PAID_APPROVAL).read_bytes())
    paid['readinessSha256']=S.sha((root/C.FRESH/'readiness.json').read_bytes())
    paid['operatorFactsSha256']=S.sha((root/C.FRESH/'operator-facts.json').read_bytes())
    approval_sha=base.put(root,C.PAID_APPROVAL,paid)
    claim=C.decode((root/C.REGISTRY/'successor.lock').read_bytes())
    for key in ('readinessSha256','operatorFactsSha256'):claim[key]=paid[key]
    claim['approvalSha256']=approval_sha;base.put(root,C.REGISTRY+'/successor.lock',claim)
    hello['approvalSha256']=approval_sha


def fixture(prepared=None):
    reader,hello,prepared,auth,paid=base.fixture(prepared)
    root=reader.root;stamp=base.NOW.isoformat()
    base.put(root,S.MARKER,S.PURPOSE)
    base.put(root,C.FRESH+'/run.lock',dict(scope=C.READONLY,owner='9'*32,syntheticOnly=False,
        approvalSha256=S.sha((root/C.READ_APPROVAL).read_bytes()),startedAt=stamp))
    # Byte-identical authorization, not a relabeled V8 approval.
    (root/C.FRESH/'read-only-authorization.json').write_bytes((root/C.READ_APPROVAL).read_bytes())
    local=S.frozen.V.local('\n'.join(json.dumps(row) for row in public_rows()));local['observedAt']=stamp
    for i,name in enumerate(('local-initial','local-final'),1):
        base.put(root,C.FRESH+'/'+name+'/report.json',deepcopy(local))
        base.put(root,C.FRESH+'/'+name+'/attempt.lock',dict(batch=i,reservedAt=stamp))
    identities=[]
    for media,tid,title,date in (('TV',261145,'어메이징 디지털 서커스','2023-10-13'),('MOVIE',1154154,'대도시의 사랑법','2024-10-01'),('TV',236956,'대도시의 사랑법','2024-10-21')):
        identities.append(dict(media=media,tmdbId=tid,title=title,releaseDate=date,sourceUrl='https://www.themoviedb.org/'+('tv/' if media=='TV' else 'movie/')+str(tid),fetchedAt=stamp))
    base.put(root,C.FRESH+'/tmdb/report.json',dict(status='V9_PUBLIC_IDENTITIES_OBSERVED',identities=identities,tmdbGets=4,finishedAt=stamp))
    for i,kind in enumerate(S.frozen.KINDS,1):base.put(root,C.FRESH+f'/tmdb/attempt-{i}.lock',dict(sequence=i,kind=kind,reservedAt=stamp))
    methods=(('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'),('POST','/login'),('GET','/api/chat/rooms/0/messages'))
    for i,(method,path) in enumerate(methods,1):base.put(root,C.FRESH+f'/account-attempt-{i}.lock',dict(sequence=i,method=method,path=path))
    base.put(root,C.FRESH+'/account-driver.lock',dict(scope=C.READONLY,owner='9'*32,
        approvalSha256=S.sha((root/C.READ_APPROVAL).read_bytes()),syntheticOnly=False))
    base.put(root,C.FRESH+'/account-report.json',dict(status='ACCOUNT_AUTH_READINESS_PASS',observedAt=stamp,accountIds=[16,17],loginStatuses=[200,200],authenticatedMissingRoomStatuses=[404,404],unauthenticatedStatus=401,httpRequests=5,openAiCalls=0,tmdbCalls=0,applicationWriteEndpointsCalled=0,jwtSignatureVerified=True))
    report=dict(scope=C.READONLY,status='READ_ONLY_READY_PAID_APPROVAL_REQUIRED',observedAt=stamp,sourceManifestSha256=prepared['executionArtifacts']['working'],readOnlyApproval=auth,
        evidenceSha256={},receiptSha256={},tmdbGets=4,databaseBatches=2,openAiCalls=0,serviceDatabaseWrites=0,paidExecutionApproved=False)
    base.put(root,C.FRESH+'/readiness.json',report)
    policy=C.frozen.read(C.frozen.CANONICAL/C.frozen.POLICY_PATH)
    facts=dict(pricing=dict(model='gpt-6-luna',tier='Standard',regionalProcessing=False,extraPaidOptions=False,shortInputPerMillion='0.10',shortOutputPerMillion='0.50',longInputPerMillion='0.20',longOutputPerMillion='0.75',webSearchPerCall='0.01',contextWindow=1050000,sourceUrl='https://developers.openai.com/api/docs/pricing',observedAt=stamp),
        billing=dict(policy=S.frozen.V.POLICY,policySha256=C.POLICY_SHA,confirmedSpendUsd='0.95',unresolvedReservationsUsd='0.89',lastConfirmationReceivedAt=policy['lastConfirmationReceivedAt'],currentSpendVerified=False,additionalExternalUsage='UNVERIFIED',allPendingIncluded='UNVERIFIED'),
        sourceReview=dict(observedAt=stamp,allowedDomains={k:sorted(v) for k,v in S.frozen.B.DOMAINS.items()},reviewReady=True,humanReview='PENDING'))
    base.put(root,C.FRESH+'/operator-facts.json',facts);rebind(root,hello)
    return S.FixtureReader(root,reader.prepared_sha256),hello,prepared


def authority():
    index=base.authority_index()
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
        for rel in S.SOURCES:index['files'][str(root/rel)]='a'*64
    return C.EvidenceAuthority(index,F.digest(index))


class SemanticTests(unittest.TestCase):
    def setUp(self):
        self.roots=[];self.clock=[base.NOW]
        self.proof=patch.object(C.EvidenceAuthority,'verify',return_value=None).start()
        self.addCleanup(patch.stopall);self.addCleanup(self.cleanup)
    def cleanup(self):
        for root in self.roots:
            if root.exists():shutil.rmtree(root)
    def new(self):
        reader,hello,_=fixture();self.roots.append(reader.root)
        return S.Consumer(reader,authority(),clock=lambda:self.clock[0]),hello
    def edit(self,consumer,hello,rel,change,*,bind=True):
        root=consumer.reader.root;p=root/C.FRESH/rel;doc=C.decode(p.read_bytes());change(doc);base.put(root,C.FRESH+'/'+rel,doc)
        if bind:rebind(root,hello)
    def rejected(self,consumer,hello,phase):
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_'+phase+'$'):consumer.consume(hello)
        self.assertFalse((consumer.reader.root/S.SLOT).exists())
    def test_full_semantics_then_durable_consume_and_java_review(self):
        consumer,h=self.new()
        with patch.object(S.frozen._Engine,'validate_facts',wraps=S.frozen._Engine.validate_facts) as facts:
            consumer.consume(h);review=consumer.handoff()
            self.assertEqual(4,facts.call_count)
        self.assertEqual('V9_SEMANTIC_SYNTHETIC_REVIEW_ONLY',review['status']);self.assertFalse(review['operationallyApproved'])
        self.assertIn('V9_BINDING|',C.binding_wire(review['bindingReview']));self.assertEqual(2,self.proof.call_count)
        record=C.decode((consumer.reader.root/S.SLOT/'consumed.json').read_bytes());self.assertTrue(record['syntheticOnly'])
    def test_missing_extra_stopped_and_duplicate_receipts_are_closed(self):
        for mode in ('missing','extra','stopped','duplicate'):
            c,h=self.new();root=c.reader.root
            if mode=='missing':(root/C.FRESH/'tmdb/attempt-1.lock').unlink()
            elif mode=='extra':base.put(root,C.FRESH+'/tmdb/attempt-5.lock',{})
            elif mode=='stopped':base.put(root,C.FRESH+'/stopped.json',{})
            else:(root/C.FRESH/'account-attempt-1.lock').write_bytes(b'{"sequence":1,"sequence":1}')
            self.rejected(c,h,'CAPTURE' if mode!='duplicate' else 'READINESS')
    def test_receipt_counts_types_methods_and_event_order_even_after_rehash(self):
        cases=[('tmdb/attempt-1.lock',lambda d:d.update(sequence=True)),('tmdb/attempt-2.lock',lambda d:d.update(kind='OTHER')),
            ('tmdb/attempt-1.lock',lambda d:d.update(reservedAt=(base.NOW-timedelta(seconds=1)).isoformat())),
            ('local-final/attempt.lock',lambda d:d.update(batch=1)),('account-attempt-2.lock',lambda d:d.update(method='GET'))]
        for rel,mutate in cases:
            c,h=self.new();self.edit(c,h,rel,mutate);self.rejected(c,h,'READINESS')
    def test_read_claim_owner_approval_and_authorization_bytes(self):
        for rel,mutate in [('run.lock',lambda d:d.update(syntheticOnly=True)),('run.lock',lambda d:d.update(approvalSha256='0'*64)),
                ('account-driver.lock',lambda d:d.update(owner='8'*32)),('read-only-authorization.json',lambda d:d.update(scope='EXTERNAL_RESEARCH_USAGE_V8_READONLY_V1'))]:
            c,h=self.new();self.edit(c,h,rel,mutate);self.rejected(c,h,'READINESS')
    def test_readiness_scope_counter_types_and_missing_null_truthiness(self):
        for key,value in (('scope','EXTERNAL_RESEARCH_USAGE_V8_READONLY_V1'),('tmdbGets',True),('paidExecutionApproved',0),('databaseBatches',None),('readOnlyApproval',{})):
            c,h=self.new();self.edit(c,h,'readiness.json',lambda d:d.update({key:value}));self.rejected(c,h,'READINESS')
    def test_local_identity_schema_projection_and_pre_post_drift(self):
        for change in (lambda d:d['catalog'][0].update(id=352.0),lambda d:d['engines'].update(contents='MyISAM'),
                lambda d:d['mappings'][0].update(tmdbId=261145),lambda d:d['columns'].pop(),lambda d:d.update(serviceDatabaseWrites=1)):
            c,h=self.new();self.edit(c,h,'local-final/report.json',change);self.rejected(c,h,'READINESS')
    def test_valid_noncharacter_column_length_null_remains_accepted(self):
        c,h=self.new()
        for name in ('local-initial','local-final'):
            self.edit(c,h,name+'/report.json',lambda d:d['columns'][0].update(type='bigint',length=None))
        c.consume(h);self.assertEqual('V9_SEMANTIC_SYNTHETIC_REVIEW_ONLY',c.handoff()['status'])
    def test_tmdb_identity_title_url_date_and_extra_fields(self):
        for key,value in (('tmdbId',True),('title','CANARY_PRIVATE'),('sourceUrl','https://untrusted.invalid/CANARY'),('releaseDate','2024-99-99'),('extra','CANARY')):
            c,h=self.new();self.edit(c,h,'tmdb/report.json',lambda d:d['identities'][0].update({key:value}));self.rejected(c,h,'READINESS')
    def test_account_ids_jwt_ownership_statuses_and_no_writes(self):
        for key,value in (('jwtSignatureVerified',False),('accountIds',[1,2]),('loginStatuses',[200,401]),('authenticatedMissingRoomStatuses',[200,404]),('applicationWriteEndpointsCalled',1),('httpRequests',True)):
            c,h=self.new();self.edit(c,h,'account-report.json',lambda d:d.update({key:value}));self.rejected(c,h,'READINESS')
    def test_fact_price_model_staleness_and_source_review(self):
        cases=[('pricing','model','other'),('pricing','shortInputPerMillion','0.09'),('pricing','observedAt',(base.NOW-timedelta(minutes=31)).isoformat()),
            ('sourceReview','allowedDomains',{}),('sourceReview','reviewReady',False),('sourceReview','humanReview','APPROVED')]
        for section,key,value in cases:
            c,h=self.new();self.edit(c,h,'operator-facts.json',lambda d:d[section].update({key:value}));self.rejected(c,h,'FACTS')
    def test_billing_remains_historical_unknown_and_unverified(self):
        for key,value in (('confirmedSpendUsd','0.96'),('unresolvedReservationsUsd','0.87'),('currentSpendVerified',True),('additionalExternalUsage','NONE'),('allPendingIncluded',True),('policySha256','0'*64)):
            c,h=self.new();self.edit(c,h,'operator-facts.json',lambda d:d['billing'].update({key:value}));self.rejected(c,h,'FACTS')
    def test_frozen_policy_hash_not_replaceable(self):
        c,h=self.new()
        with patch.object(S.frozen,'sha',return_value='0'*64):self.rejected(c,h,'FACTS')
    def test_first_rejection_order_before_proof_or_consumption(self):
        c,h=self.new();self.edit(c,h,'account-report.json',lambda d:d.update(jwtSignatureVerified=False))
        self.edit(c,h,'operator-facts.json',lambda d:d['pricing'].update(model='CANARY'))
        self.rejected(c,h,'READINESS');self.proof.assert_not_called()
    def test_expiry_after_fresh_proof_stops_before_consume(self):
        c,h=self.new();self.proof.side_effect=lambda _:self.clock.__setitem__(0,base.NOW+timedelta(minutes=31))
        self.rejected(c,h,'APPROVAL')
    def test_new_semantic_record_change_during_proof_is_caught(self):
        c,h=self.new();self.proof.side_effect=lambda _:base.put(c.reader.root,C.FRESH+'/account-report.json',{})
        self.rejected(c,h,'REREAD')
    def test_slot_is_single_use_across_new_objects(self):
        c,h=self.new();c.consume(h)
        d=S.Consumer(S.FixtureReader(c.reader.root,c.reader.prepared_sha256),authority(),clock=lambda:base.NOW)
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_CONSUMPTION_NO_RESUME$'):d.consume(h)
        c.handoff()
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_INSTANCE_CONSUMED$'):c.handoff()
    def test_partial_empty_directory_is_permanently_consumed(self):
        c,h=self.new();(c.reader.root/S.SLOT).mkdir()
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_CONSUMPTION_NO_RESUME$'):c.consume(h)
        self.assertTrue((c.reader.root/S.SLOT).is_dir())
    def test_fsync_failure_retains_file_and_cannot_resume(self):
        c,h=self.new()
        with patch.object(S.os,'fsync',side_effect=OSError('CANARY_PRIVATE')):
            with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_CONSUMPTION_NO_RESUME$'):c.consume(h)
        self.assertTrue((c.reader.root/S.SLOT/'consumed.json').is_file())
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_INSTANCE_CONSUMED$'):c.consume(h)
    def test_write_failure_after_directory_creation_retains_slot(self):
        c,h=self.new();original=Path.open
        def blocked(p,*a,**kw):
            if p.name=='consumed.json':raise OSError('CANARY')
            return original(p,*a,**kw)
        with patch.object(Path,'open',blocked):
            with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_CONSUMPTION_NO_RESUME$'):c.consume(h)
        self.assertTrue((c.reader.root/S.SLOT).is_dir())
    def test_concurrent_distinct_consumers_have_one_winner(self):
        c,h=self.new();d=S.Consumer(S.FixtureReader(c.reader.root,c.reader.prepared_sha256),authority(),clock=lambda:base.NOW)
        def consume(v):
            try:v.consume(h);return True
            except S.Stopped:return False
        with ThreadPoolExecutor(2) as pool:self.assertEqual([False,True],sorted(pool.map(consume,[c,d])))
    def test_consumed_record_or_evidence_tamper_denies_handoff(self):
        for kind in ('marker','evidence','slot'):
            c,h=self.new();c.consume(h)
            if kind=='marker':base.put(c.reader.root,S.MARKER,{})
            elif kind=='evidence':self.edit(c,h,'account-report.json',lambda d:d.update(jwtSignatureVerified=False))
            else:base.put(c.reader.root,S.SLOT+'/consumed.json',{})
            with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_HANDOFF$'):c.handoff()
            self.assertTrue((c.reader.root/S.SLOT).is_dir())
    def test_root_marker_missing_or_false_and_index_coverage_rejected(self):
        c,h=self.new();base.put(c.reader.root,S.MARKER,dict(syntheticOnly=False,purpose='CANARY'));self.rejected(c,h,'CAPTURE')
        r,h,_=fixture();self.roots.append(r.root)
        index=base.authority_index();a=C.EvidenceAuthority(index,F.digest(index))
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_INDEX_COVERAGE$'):S.Consumer(r,a)
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_FIXTURE_ONLY$'):S.Consumer(object(),a)
    def test_traversal_reparse_and_tree_bound(self):
        from types import SimpleNamespace
        c,h=self.new()
        with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_PATH$'):c.reader._read('../private')
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)):
            with self.assertRaisesRegex(S.Stopped,'^V9_SEMANTIC_REDIRECT$'):c.reader._read(S.MARKER)
        for n in range(65):base.put(c.reader.root,C.FRESH+f'/extra-{n}.json',{})
        self.rejected(c,h,'CAPTURE')
    def test_default_inert_and_exception_canary_withheld(self):
        output=StringIO()
        with patch.object(Path,'open',side_effect=AssertionError('NO_IO')),redirect_stdout(output):self.assertEqual(0,S.main())
        self.assertIn('V9_SEMANTIC_DISABLED',output.getvalue())
        c,h=self.new();self.proof.side_effect=RuntimeError('CANARY_PRIVATE_URL_SECRET')
        self.rejected(c,h,'BINDING_PROOF')


if __name__=='__main__':unittest.main()
