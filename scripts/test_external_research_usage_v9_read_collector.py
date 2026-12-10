"""Fake public responses only; no operational collector/review calls."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import redirect_stdout
from copy import deepcopy
from datetime import timedelta
from io import StringIO
import json
import unittest
from unittest.mock import patch

import external_research_usage_v9_read_collector as L
import external_fresh_artifact_proof as F
import test_external_research_usage_v9_read_claim as T
from test_external_integration_v2_preflight import rows
C,K,A,E,G,I,S=L.C,L.K,L.A,L.E,L.G,L.I,L.S
NOW=T.NOW
CANARY='PRIVATE_CANARY_NEVER_PERSIST'


def authority():
    a=T.authority();index=deepcopy(a.index)
    for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):index['files'].update({str(root/p):'a'*64 for p in L.SOURCES})
    return C.EvidenceAuthority(index,F.digest(index))


class Fake:
    def __init__(self):self.calls=[];self.hook=lambda *_:None
    def database(self,sql):
        self.calls.append(('DATABASE',sql));self.hook(self.calls[-1])
        return '\n'.join(json.dumps(r) for r in rows()).encode()
    def tmdb(self,path,timeout):
        self.calls.append(('TMDB',path,timeout));self.hook(self.calls[-1])
        i=S.frozen.PATHS.index(path)
        if i==0:return G.encode(dict(results=[dict(media_type='tv',id=261145,adult=False)],ignored=CANARY))
        tid=(261145,1154154,236956)[i-1];tv=i!=2
        return G.encode(dict(id=tid,**{('name' if tv else 'title'):'어메이징 디지털 서커스' if i==1 else '대도시의 사랑법',
            ('first_air_date' if tv else 'release_date'):('2023-10-13','2024-10-01','2024-10-21')[i-1]},ignored=CANARY))
    def account(self,i,method,path):
        self.calls.append(('ACCOUNT',i,method,path));self.hook(self.calls[-1])
        return G.encode(dict(status=(401,200,404,200,404)[i-1],jwtSignatureVerified=i>1))


class CollectorTests(unittest.TestCase):
    def setUp(self):
        self.a=authority();self.verify=patch.object(C.EvidenceAuthority,'verify',autospec=True).start();self.addCleanup(patch.stopall)
        self.new();self.verify.reset_mock()
    def new(self):
        self.root,self.ph,self.ah=T.ClaimTests.fresh(self)
        self.kh=K.claim_fixture(self.root,self.ph,self.ah,self.a,enabled=True,clock=lambda:NOW);self.adapter=Fake()
    def collect(self,clock=lambda:NOW):
        return L.collect_fixture(self.root,self.ph,self.ah,self.kh,self.a,self.adapter,enabled=True,clock=clock)
    def review(self,h,clock=lambda:NOW):
        return L.review_fixture(self.root,h,self.ph,self.ah,self.kh,self.a,enabled=True,clock=clock)
    def snapshot(self):return {p.relative_to(self.root).as_posix():p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
    def assert_private_absent(self):
        self.assertFalse(any(CANARY.encode() in v for v in self.snapshot().values()))

    def test_default_exact_bool_before_io_or_adapter(self):
        with patch.object(L,'_collect',side_effect=AssertionError),patch.object(L,'_review',side_effect=AssertionError):
            for v in (False,None,0,1,'true',[],{},object()):
                for call in (lambda:L.collect(None,None,None,None,None,enabled=v),lambda:L.review(None,None,None,None,None,enabled=v),
                    lambda:L.collect_fixture(None,None,None,None,None,None,enabled=v),lambda:L.review_fixture(None,None,None,None,None,None,enabled=v)):
                    with self.assertRaises(L.Rejected):call()

    def test_complete_original_semantics_counts_handoff_and_immutable_upstream(self):
        before=self.snapshot()
        with patch.object(S,'validate_readiness',wraps=S.validate_readiness) as semantic:
            h=self.collect();result=self.review(h);self.assertEqual(2,semantic.call_count)
        self.assertEqual('READ_COLLECTOR_REVIEW_ONLY',result['status']);self.assertFalse(result['operationallyApproved'])
        self.assertIs(h.synthetic_only,True);self.assertGreaterEqual(self.verify.call_count,25)
        self.assertEqual(11,len(self.adapter.calls));self.assertEqual(2,sum(c[0]=='DATABASE' for c in self.adapter.calls))
        self.assertEqual(4,sum(c[0]=='TMDB' for c in self.adapter.calls));self.assertEqual(5,sum(c[0]=='ACCOUNT' for c in self.adapter.calls))
        for p,b in before.items():self.assertEqual(b,self.snapshot()[p])
        self.assert_private_absent();self.assertFalse((self.root/K.STOP).exists())

    def test_fixed_requests_and_durable_receipts_precede_callbacks(self):
        def inspect(c):
            if c[0]=='DATABASE':
                self.assertEqual(S.frozen.D.preflight.SQL,c[1]);i=sum(v[0]=='DATABASE' for v in self.adapter.calls)
                name=('local-initial','local-final')[i-1];self.assertTrue((self.root/C.FRESH/name/'attempt.lock').exists())
            elif c[0]=='TMDB':
                i=S.frozen.PATHS.index(c[1])+1;self.assertEqual(4,c[2]);self.assertTrue((self.root/C.FRESH/f'tmdb/attempt-{i}.lock').exists())
            else:
                self.assertEqual(L.METHODS[c[1]-1],c[2:]);self.assertTrue((self.root/C.FRESH/f'account-attempt-{c[1]}.lock').exists())
        self.adapter.hook=inspect;self.collect()

    def test_duplicate_and_review_never_reexecute(self):
        h=self.collect();before=self.snapshot();count=len(self.adapter.calls)
        with self.assertRaises(L.Rejected):self.collect()
        self.assertEqual(self.review(h),self.review(h));self.assertEqual(before,self.snapshot());self.assertEqual(count,len(self.adapter.calls))

    def test_concurrent_collector_single_winner(self):
        def attempt(_):
            try:return self.collect()
            except L.Rejected:return None
        with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(attempt,range(3)))
        good=[h for h in results if h is not None];self.assertEqual(1,len(good));self.assertEqual(11,len(self.adapter.calls));self.review(good[0])

    def test_each_adapter_failure_stops_without_retry_or_raw_exception(self):
        for boundary in range(1,12):
            if boundary>1:self.new()
            def fail(_):
                if len(self.adapter.calls)==boundary:raise RuntimeError(CANARY)
            self.adapter.hook=fail
            with self.assertRaises(L.Rejected) as ctx:self.collect()
            self.assertNotIn(CANARY,str(ctx.exception));self.assertEqual(boundary,len(self.adapter.calls))
            self.assertTrue((self.root/K.STOP).exists());self.assertFalse((self.root/L.RECEIPT).exists());self.assert_private_absent()
            before=self.snapshot()
            with self.assertRaises(L.Rejected):self.collect()
            self.assertEqual(before,self.snapshot());self.assertEqual(boundary,len(self.adapter.calls))

    def test_expiry_after_callback_prevents_projection_and_next_call(self):
        current=[NOW];self.adapter.hook=lambda _:current.__setitem__(0,NOW+timedelta(minutes=31))
        with self.assertRaisesRegex(L.Rejected,'^V9_READ_COLLECTOR_DATABASE_INITIAL$'):self.collect(clock=lambda:current[0])
        self.assertEqual(1,len(self.adapter.calls));self.assertFalse((self.root/C.FRESH/'local-initial/report.json').exists())

    def test_expiry_during_original_proof_blocks_callback(self):
        current=[NOW];calls=[0]
        def expire(*_):
            calls[0]+=1
            if calls[0]==2:current[0]=NOW+timedelta(minutes=31)
        self.verify.side_effect=expire
        with self.assertRaises(L.Rejected):self.collect(clock=lambda:current[0])
        self.assertEqual([],self.adapter.calls)

    def test_claim_copy_tamper_during_callback_stops(self):
        def tamper(_):
            with (self.root/K.AUTH).open('ab') as out:out.write(b' ')
        self.adapter.hook=tamper
        with self.assertRaises(L.Rejected):self.collect()
        self.assertEqual(1,len(self.adapter.calls));self.assertTrue((self.root/K.STOP).exists())

    def test_wrong_claim_hash_mode_and_owner_block_all_adapters(self):
        for h in (K.Handoff(self.kh.owner,'0'*64,self.kh.receipt_sha256,True),
                  K.Handoff(self.kh.owner,self.kh.claim_sha256,self.kh.receipt_sha256,False),
                  K.Handoff('0'*32,self.kh.claim_sha256,self.kh.receipt_sha256,True)):
            with self.assertRaises(L.Rejected):L.collect_fixture(self.root,self.ph,self.ah,h,self.a,self.adapter,enabled=True,clock=lambda:NOW)
        self.assertEqual([],self.adapter.calls);self.assertFalse((self.root/L.DIRECTORY).exists())

    def test_partial_slot_and_existing_output_never_adopted(self):
        (self.root/L.DIRECTORY).mkdir();before=self.snapshot()
        with self.assertRaises(L.Rejected):self.collect()
        self.assertEqual(before,self.snapshot());self.assertEqual([],self.adapter.calls)
        self.new();p=self.root/C.FRESH/'unexpected.json';p.write_bytes(b'PUBLIC_OLD_OUTPUT')
        with self.assertRaises(L.Rejected):self.collect()
        self.assertEqual(b'PUBLIC_OLD_OUTPUT',p.read_bytes());self.assertEqual([],self.adapter.calls)

    def test_database_malformed_duplicate_private_extra_and_bounds_not_persisted(self):
        values=(b'null',b'{"kind":"catalog","kind":"catalog"}',G.encode(dict(kind='engine',table='users',engine='InnoDB',extra=CANARY)),
                (json.dumps(dict(kind='column',table='chat_rooms',column='id',type=CANARY,length=80,nullable='YES'))).encode(),b'x'*(C.MAX_BYTES+1))
        for i,raw in enumerate(values):
            if i:self.new()
            self.adapter.database=lambda _:raw
            with self.assertRaises(L.Rejected):self.collect()
            self.assertFalse((self.root/C.FRESH/'local-initial/report.json').exists());self.assert_private_absent()

    def test_tmdb_search_falsy_wrong_type_duplicate_and_bound_stop(self):
        values=(b'null',b'false',b'{"results":null}',b'{"results":[]}',b'{"results":[{"id":true,"media_type":"tv","adult":false}]}',
                b'{"results":[],"results":[]}',b'['*18+b']'*18)
        for i,raw in enumerate(values):
            if i:self.new()
            self.adapter.tmdb=lambda *_:raw
            with self.assertRaises(L.Rejected):self.collect()
            self.assertFalse((self.root/C.FRESH/'tmdb/attempt-2.lock').exists());self.assert_private_absent()

    def test_wrong_identity_stops_before_later_request(self):
        original=self.adapter.tmdb
        self.adapter.tmdb=lambda p,t:original(p,t) if p==S.frozen.PATHS[0] else G.encode(dict(id=261145,name=CANARY,first_air_date='2023-10-13'))
        with self.assertRaises(L.Rejected):self.collect()
        self.assertFalse((self.root/C.FRESH/'tmdb/attempt-3.lock').exists());self.assert_private_absent()

    def test_changed_final_database_facts_stop_before_accounts(self):
        original=self.adapter.database
        def changed(sql):
            raw=original(sql)
            return raw if len(self.adapter.calls)==1 else raw.replace(b'"length": 80',b'"length": 81')
        self.adapter.database=changed
        with self.assertRaisesRegex(L.Rejected,'^V9_READ_COLLECTOR_DATABASE_FINAL$'):self.collect()
        self.assertEqual(6,len(self.adapter.calls));self.assertFalse((self.root/C.FRESH/'account-driver.lock').exists())

    def test_account_status_signature_extra_secrets_are_not_accepted_or_saved(self):
        for i,raw in enumerate((G.encode(dict(status=True,jwtSignatureVerified=False)),G.encode(dict(status=200,jwtSignatureVerified=False)),
                               G.encode(dict(status=401,jwtSignatureVerified=False,token=CANARY)))):
            if i:self.new()
            self.adapter.account=lambda *_:raw
            with self.assertRaises(L.Rejected):self.collect()
            self.assertFalse((self.root/C.FRESH/'account-attempt-2.lock').exists());self.assert_private_absent()

    def test_original_semantic_failure_retains_consumed_stop_and_no_handoff(self):
        with patch.object(S,'validate_readiness',side_effect=ValueError(CANARY)):
            with self.assertRaisesRegex(L.Rejected,'^V9_READ_COLLECTOR_READINESS$'):self.collect()
        self.assertTrue((self.root/K.STOP).exists());self.assertFalse((self.root/L.RECEIPT).exists());self.assert_private_absent()

    def test_review_wrong_handoff_and_changed_readiness_fail_without_callbacks(self):
        h=self.collect();count=len(self.adapter.calls)
        with self.assertRaises(L.Rejected):self.review(L.Handoff('0'*64,h.receipt_sha256,True))
        with (self.root/L.READINESS).open('ab') as out:out.write(b' ')
        with self.assertRaises(L.Rejected):self.review(h)
        self.assertEqual(count,len(self.adapter.calls))

    def test_review_unexpected_empty_directory_or_stopped_reject(self):
        h=self.collect();(self.root/C.FRESH/'unexpected').mkdir()
        with self.assertRaises(L.Rejected):self.review(h)
        self.new();h=self.collect();(self.root/K.STOP).write_bytes(b'{}')
        with self.assertRaises(L.Rejected):self.review(h)

    def test_fixture_canonical_or_eclipse_routes_reject(self):
        for root in (C.frozen.CANONICAL,C.frozen.ECLIPSE):
            with self.assertRaises(L.Rejected):L.collect_fixture(root,self.ph,self.ah,self.kh,self.a,self.adapter,enabled=True,clock=lambda:NOW)
        self.assertEqual([],self.adapter.calls)

    def test_cli_always_disabled(self):
        out=StringIO()
        with redirect_stdout(out),patch.object(L,'_collect',side_effect=AssertionError):self.assertEqual(0,L.main())
        self.assertIn('DISABLED',out.getvalue())


if __name__=='__main__':unittest.main()
