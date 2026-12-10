"""Seam tests with explicit proof mocks; integration runs full fresh proofs."""
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import external_research_usage_v9_product as P
import test_external_research_usage_v9_sdk as fixture


class ProductTests(unittest.TestCase):
    def setUp(self):
        self.base=fixture.SdkTests();self.base.setUp();self.addCleanup(self.base.doCleanups)
        self.session=self.base.session
        self.adapter=P.Compatibility(self.session,'PERMIT|RUN|PUBLIC_FIXTURE')

    def test_legacy_hello_projects_only_test_metadata_without_mutating_session(self):
        self.assertEqual(dict(scope='EXTERNAL_RESEARCH_USAGE_V8',mode='OFFLINE',accountIds=[1,2],syntheticOnly=True),self.adapter.control('/hello',{}))
        self.assertEqual('OFFLINE',self.session.mode)
        self.assertIs(self.session.lease,self.adapter.lease)

    def test_unexpected_original_hello_is_rejected_instead_of_corrected(self):
        for value in ({},dict(scope='CANARY',mode='OFFLINE',accountIds=[1,2]),dict(scope=P.O.V.SCOPE,mode='APPROVED',accountIds=[16,17])):
            with patch.object(self.session,'control',return_value=value):
                with self.assertRaises(P.C.Rejected):self.adapter.control('/hello',{})

    def test_provider_raw_bytes_and_same_return_object_pass_unchanged(self):
        raw=b'CANARY_REQUEST';result=b'CANARY_RESPONSE'
        with patch.object(self.session,'sdk',return_value=result) as sdk:
            self.assertIs(result,self.adapter.sdk(raw));sdk.assert_called_once_with(raw)

    def test_original_sdk_runs_the_gate_and_shared_clock(self):
        s=self.base.begin(0);before=self.base.proof.call_count
        self.adapter.sdk(fixture.request(s))
        self.assertEqual(before+1,self.base.proof.call_count)
        self.assertEqual(1,len(self.session.gate_samples));self.assertEqual(0,self.session.turn_started)

    def test_binding_is_review_only_and_does_not_run_new_proof_or_mint_permit(self):
        before=self.base.proof.call_count
        value=self.adapter.control('/v9-binding',{})
        self.assertEqual('PERMIT|RUN|PUBLIC_FIXTURE',value['permit'])
        self.assertTrue(value['syntheticOnly']);self.assertFalse(value['liveReady'])
        self.assertEqual(before,self.base.proof.call_count)
        self.session.lease.stopped=True
        with self.assertRaises(Exception):self.adapter.control('/v9-binding',{})

    def test_no_arbitrary_session_or_missing_permit(self):
        for obj,permit in ((object(),'PERMIT|RUN|x'),(self.session,'PERMIT|START|x'),(self.session,None)):
            with self.assertRaisesRegex(ValueError,'^V9_PRODUCT_REJECTED$'):P.Compatibility(obj,permit)

    def test_invalid_receipt_shape_bool_truthy_and_canary_never_read_journal(self):
        valid=dict(status='PASS_V9_PRODUCT_SYNTHETIC',case='NORMAL',rooms=4,messages=22,ownershipChecked=True,actualCalls=0)
        for value in ({},dict(valid,extra='CANARY_SECRET'),dict(valid,rooms=True),dict(valid,actualCalls=False),dict(valid,ownershipChecked='true')):
            with patch.object(Path,'read_bytes',side_effect=AssertionError('NO_READ')):
                with self.assertRaises(P.C.Rejected) as e:P.complete(self.base.driver,self.session,'NORMAL',value)
            self.assertNotIn('CANARY',str(e.exception))


class EntryTests(unittest.TestCase):
    def test_index_canonical_path_keys_reach_original_authority(self):
        files={str(r/rel):'a'*64 for r in (P.C.frozen.CANONICAL,P.C.frozen.ECLIPSE) for rel in P.SOURCES}
        self.assertTrue(any(len(p)>128 for p in files))
        index=dict(files=files,groups=[dict(directory=str(r/P.WORK/'classes-v4'),pattern='*.class') for r in (P.C.frozen.CANONICAL,P.C.frozen.ECLIPSE)])
        raw=json.dumps(index).encode();identity=json.dumps(dict(sha256=P.S.sha(raw),digest='b'*64)).encode()
        with patch.object(Path,'read_bytes',side_effect=(raw,identity)),patch.object(P.C,'EvidenceAuthority',side_effect=RuntimeError('AUTHORITY_REACHED')) as authority:
            with self.assertRaisesRegex(RuntimeError,'^AUTHORITY_REACHED$'):
                P.create(dict(fixtureRoot='unused',preparedSha256='a'*64,hello={},case='NORMAL'))
        authority.assert_called_once_with(index,'b'*64)

    def test_default_live_and_malformed_flags_remain_inert(self):
        for args in ([],['--live'],['--approved'],['--fixture-stdio','retry']):
            with patch.object(P,'serve',side_effect=AssertionError('NO_RUN')),redirect_stdout(StringIO()) as out:
                self.assertEqual(0,P.main(args))
            self.assertEqual('V9_PRODUCT_DISABLED',json.loads(out.getvalue())['status'])

    def test_audit_only_allows_loopback_and_denies_process_registry_dns(self):
        for event,args in (('socket.connect',(None,('api.openai.com',443))),('socket.bind',(None,('0.0.0.0',0))),('socket.getaddrinfo',('CANARY',)),('subprocess.Popen',()),('winreg.OpenKey',())):
            with self.assertRaises((ValueError,RuntimeError)) as e:P.deny_external(event,args)
            self.assertNotIn('CANARY',str(e.exception))
        for event,args in (('socket.bind',(None,('127.0.0.1',0))),('socket.connect',(None,('::1',8080))),('socket.getaddrinfo',('localhost',))):P.deny_external(event,args)


if __name__=='__main__':unittest.main()
