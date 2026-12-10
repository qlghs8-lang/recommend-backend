import copy
import shutil
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
import chat_quality_sdk_mock as M
import prepare_chat_quality_review as Q


class MockEvidenceTests(unittest.TestCase):
    def test_default_cli_is_disabled(self):
        out=StringIO()
        with patch.object(M,'mock',side_effect=AssertionError()),redirect_stdout(out):self.assertEqual(0,M.main())
        self.assertEqual('SDK_MOCK_DISABLED',Q.decode(out.getvalue().encode())['status'])

    def test_explicit_enable_required_before_any_reads(self):
        with patch.object(M.Q,'read',side_effect=AssertionError()):
            for enabled in (False,None,1,'yes'):
                with self.assertRaises(ValueError):M.mock({}, {}, '',enabled=enabled)

    def test_provider_origin_and_authority_rejected(self):
        for key,value in (('origin','PROVIDER'),('executionAuthority','APPROVED'),('actualExternalCalls',True)):
            raw=dict(protocol=M.PROTOCOL,origin='MOCK_SDK',executionAuthority='NONE',actualExternalCalls=0,
                serviceDatabaseAccessed=False,semanticQuality='UNJUDGED',humanReview='PENDING',scenarios=[],policyChecks=[])
            raw[key]=value
            with self.assertRaises(ValueError):M.validate(raw,{})

    def test_recorded_wire_mutations_rejected(self):
        # Optional real artifact path is bound by the test runner, never guessed from newest timestamp.
        path=getattr(self,'evidence',None)
        self.assertIsNotNone(path,'Use target/chat-quality-sdk-20261211/run_checks.py to bind verified SDK evidence')
        raw=Q.decode(Path(path).read_bytes());fixture=Q.decode((M.ROOT/Q.FIXTURE).read_bytes())
        M.validate(raw,fixture)
        mutations=[lambda x:x.update(origin='PROVIDER'),
            lambda x:x['scenarios'][0]['requests'][0]['countWire'].update(instructions='changed'),
            lambda x:x['scenarios'][0]['requests'][0].update(reservationRetained=False),
            lambda x:x['scenarios'][0]['requests'][0].update(reservedOutput=545),
            lambda x:x['scenarios'][0]['requests'][0]['usage'].update(totalTokens=999),
            lambda x:x['scenarios'][0]['turns'][0].update(selectedContentIds=[999999]),
            lambda x:x['scenarios'][1]['turns'][1].update(status='RECORDED'),
            lambda x:x['scenarios'][0]['tools'][0].update(name='get_my_interactions'),
            lambda x:x['scenarios'][0].update(stopCode='INPUT_LIMIT'),
            lambda x:x['scenarios'].pop(),
            lambda x:x['scenarios'][0]['requests'][0]['generationWire'].update(new_field='drift'),
            lambda x:x['scenarios'][0]['requests'][0]['usage'].update(inputTokens=True),
            lambda x:x['scenarios'][0]['requests'][0].update(countLatencyNanos=-1),
            lambda x:x['policyChecks'].pop(),
            lambda x:x['scenarios'][3].update(generationHttpRequests=1)]
        for mutation in mutations:
            with self.subTest(mutation=mutations.index(mutation)):
                changed=copy.deepcopy(raw);mutation(changed)
                with self.assertRaises((ValueError,KeyError,TypeError)):M.validate(changed,fixture)

    def test_pinned_artifacts_reject_tamper_missing_lock_and_extra_file(self):
        evidence=getattr(self,'evidence',None);self.assertIsNotNone(evidence,'Use the verified runner')
        source=Path(evidence).parent;relative=source.relative_to(M.ROOT)
        expected=Q.sha((source/'result.json').read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory).resolve();target=root/relative
            shutil.copytree(source,target)
            for rel in (*M.SOURCES,Q.FIXTURE):
                path=root/rel;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes((M.ROOT/rel).read_bytes())
            M.verify_files(root,relative,expected)
            for rel in ('NONE/sdk-1.lock','fixture.json','evidence.json','result.json'):
                path=target/rel;original=path.read_bytes();path.write_bytes(original+b' ')
                with self.subTest(file=rel),self.assertRaises(ValueError):M.verify_files(root,relative,expected)
                path.write_bytes(original)
            path=target/'NONE/sdk-1.lock';original=path.read_bytes();path.unlink()
            with self.assertRaises(ValueError):M.verify_files(root,relative,expected)
            path.write_bytes(original)
            (target/'extra.json').write_bytes(b'{}')
            with self.assertRaises(ValueError):M.verify_files(root,relative,expected)


if __name__=='__main__':unittest.main()
