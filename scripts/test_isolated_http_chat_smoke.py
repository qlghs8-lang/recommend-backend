"""Mock orchestration and argument-file checks; actual HTTP is run separately."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import unittest
from unittest.mock import patch
import isolated_http_chat_smoke as S
import isolated_chat_smoke as P
import isolated_evidence_build as B
import isolated_evidence_contract as C
import isolated_evidence_review as V
import test_isolated_evidence_build as Fixtures


class HttpSmokeTests(unittest.TestCase):
    def setUp(self):
        self.fixture=Fixtures.BuildTests('test_seal_binds_exact_sources_copies_classpath_and_no_grant')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.root=self.fixture.root;built=self.fixture.build();self.release=self.root/built['location']
        self.sources={name:(S.ROOT/name).read_bytes() for name in (S.SOURCE,P.SOURCE)}
        for name,raw in self.sources.items():Fixtures.put(self.root/name,raw)
        self.pins=(built['manifestSha256'],C.sha((self.release/'build-plan.json').read_bytes()),
            C.sha((self.release/'receipt.json').read_bytes()),C.sha(self.sources[S.SOURCE]),C.sha(self.sources[P.SOURCE]))
        for module in (S,V):
            p=patch.object(module,'ROOT',self.root);p.start();self.addCleanup(p.stop)
        p=patch.object(V,'review',return_value=dict(status='SYNTHETIC_REVIEW',executionAuthority='NONE'))
        self.review=p.start();self.addCleanup(p.stop)
        p=patch.object(P,'jar_boundary',return_value=13);self.boundary=p.start();self.addCleanup(p.stop)
        p=patch.object(S,'execute',side_effect=self.execute);self.executor=p.start();self.addCleanup(p.stop)

    def execute(self,run,release,value,sources):
        for n,raw in sources.items():Fixtures.put(run/Path(n).name,raw)
        return {'PUBLIC_FIXTURE.class':'a'*64}
    def smoke(self,pins=None):return S.smoke(*(self.pins if pins is None else pins),enabled=True)
    def rejected(self,phase):
        with self.assertRaisesRegex(S.Rejected,'^ISOLATED_HTTP_'+phase+'$'):self.smoke()

    def test_api_and_cli_default_disabled(self):
        for enabled in (False,1,'true'):
            with self.assertRaises(S.Rejected):S.smoke(*self.pins,enabled=enabled)
        out=StringIO()
        with redirect_stdout(out):S.main()
        self.assertIn('ISOLATED_HTTP_CHAT_DISABLED',out.getvalue());self.review.assert_not_called()

    def test_success_reuses_review_and_preserves_release(self):
        before=B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL);result=self.smoke()
        self.assertEqual(2,self.review.call_count);self.assertEqual(result['preReview'],result['postReview'])
        self.assertEqual('NONE',result['executionAuthority']);self.assertEqual(0,result['actualExternalCalls'])
        for key in ('serviceDatabaseAccessed','credentialsPersisted','readAuthorized','paidExecutionApproved','liveReady'):
            self.assertIs(result[key],False)
        self.assertNotIn('Bearer ',str(result))
        self.assertEqual(before,B.hashes(B.tree(self.release),C.CAPS['dependencies'],C.MAX_TOTAL))

    def test_both_source_pins_are_required_before_review(self):
        for index in (3,4):
            pins=list(self.pins);pins[index]='0'*64
            with self.assertRaisesRegex(S.Rejected,'IDENTITY'):self.smoke(pins)
        self.review.assert_not_called()

    def test_path_injection_rejected_before_review(self):
        with self.assertRaisesRegex(S.Rejected,'IDENTITY'):self.smoke(('../escape',*self.pins[1:]))
        self.review.assert_not_called()

    def test_pre_review_failure_starts_no_java(self):
        self.review.side_effect=ValueError('PRIVATE_CANARY');self.rejected('PRE_REVIEW');self.executor.assert_not_called()
        self.assertFalse((self.root/S.WORK/'runs').exists())

    def test_jar_expansion_rejection_starts_no_java(self):
        self.boundary.side_effect=ValueError('outside jar');self.rejected('PREPARE');self.executor.assert_not_called()

    def test_child_failure_is_sanitized_and_still_reviews(self):
        self.executor.side_effect=ValueError('PRIVATE_CANARY');self.rejected('JAVA');self.assertEqual(2,self.review.call_count)

    def test_child_timeout_is_distinct_and_still_reviews(self):
        self.executor.side_effect=P.Rejected('ISOLATED_CHAT_CHILD_TIMEOUT');self.rejected('CHILD_TIMEOUT')
        self.assertEqual(2,self.review.call_count)

    def test_post_review_failure_never_publishes_success(self):
        self.review.side_effect=[dict(status='A'),dict(status='B')];self.rejected('POST_REVIEW')
        self.assertFalse(list((self.root/S.WORK/'runs').glob('*/result.json')))

    def test_shared_harness_source_drift_rejected(self):
        def changed(run,release,value,sources):
            result=self.execute(run,release,value,sources);Fixtures.put(self.root/P.SOURCE,b'changed');return result
        self.executor.side_effect=changed;self.rejected('POST_REVIEW')

    def test_result_bool_and_unknown_fields_are_strict(self):
        for value in (dict(S.EXPECTED,credentialsPersisted=0),dict(S.EXPECTED,extra=True)):
            with self.assertRaises(C.Rejected):C.exact(value,S.EXPECTED)

    def test_argument_files_have_only_closed_classpath_and_no_keys(self):
        run=self.root/'target/http-execute';run.mkdir(parents=True)
        value=C._decode((self.release/'manifest.json').read_bytes());calls=[]
        def child(command,directory,timeout):
            calls.append((command,timeout))
            if command[0].endswith('javac.exe'):
                for n in S.CLASS_NAMES:Fixtures.put(run/'harness-classes'/n,b'PUBLIC_CLASS_FIXTURE')
            else:Fixtures.put(run/'http-result.json',C.encode(S.EXPECTED))
        # Invoke the original function while orchestration tests keep their mock.
        with patch.object(P,'child',side_effect=child):
            ORIGINAL_EXECUTE(run,self.release,value,self.sources)
        self.assertEqual([30,90],[t for _,t in calls])
        args=(run/'java.args').read_text();self.assertIn('IsolatedHttpChatSmoke',args)
        self.assertNotIn('JWT_SECRET',args);self.assertNotIn('Bearer',args)
        self.assertIn('empty-source',(run/'javac.args').read_text())


ORIGINAL_EXECUTE=S.execute
if __name__=='__main__':unittest.main()
