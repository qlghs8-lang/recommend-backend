import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch
import external_integration as r


class PreparationTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(dir=r.ROOT/'target')
        self.root = Path(self.tmp.name)
        for relative in r.OWN_FILES:
            p = self.root/relative
            p.parent.mkdir(parents=True, exist_ok=True)
            source = r.ROOT/relative
            p.write_bytes(source.read_bytes() if source.is_file() else b'synthetic')
        for relative in ('src/main/java/test.java', 'src/main/resources/application.properties'):
            p = self.root/relative;p.parent.mkdir(parents=True, exist_ok=True);p.write_text('synthetic', encoding='utf-8')
        policy = {'inputsSha256': {}, 'paidSha256': {}}
        for group in policy:
            p = self.root/'target'/group;p.parent.mkdir(parents=True, exist_ok=True);p.write_text('do not parse private body', encoding='utf-8')
            policy[group][p.relative_to(self.root).as_posix()] = r.sha(p)
        p = self.root/r.POLICY;p.parent.mkdir(parents=True, exist_ok=True);p.write_text(json.dumps(policy), encoding='utf-8')
        for i, relative in enumerate(r.PRESERVED):
            evidence = self.root/f'target/evidence-{i}';evidence.write_text('preserve', encoding='utf-8')
            p = self.root/relative;p.parent.mkdir(parents=True, exist_ok=True);p.write_text(json.dumps({evidence.relative_to(self.root).as_posix():r.sha(evidence)}), encoding='utf-8')
    def tearDown(self):
        self.tmp.cleanup()
    def test_default_and_prepare_never_read_environment_or_dispatch(self):
        original_prepare=r.prepare
        with patch.dict('os.environ', {'OPENAI_API_KEY':'private-test-marker'}, clear=True), patch.object(r, 'prepare', wraps=lambda: original_prepare(self.root)):
            stream=io.StringIO()
            with contextlib.redirect_stdout(stream): self.assertEqual(0,r.main([]))
            self.assertNotIn('private-test-marker',stream.getvalue())
        path,plan=r.prepare(self.root)
        self.assertEqual(11,len(plan['protocol']['scenarios']));self.assertFalse(plan['liveDispatchImplemented'])
        self.assertEqual({'UNVERIFIED'},set(plan['liveReadiness'].values()));self.assertEqual(0,plan['newLiveReservations'])
    def test_source_change_does_not_repin_existing_preparation(self):
        path,_=r.prepare(self.root);before=path.read_bytes();(self.root/'src/main/java/test.java').write_text('changed',encoding='utf-8')
        with self.assertRaises(r.PreparationError):r.prepare(self.root)
        with self.assertRaises(r.PreparationError):r.check(self.root)
        self.assertEqual(before,path.read_bytes())
    def test_old_evidence_body_is_only_hashed_and_drift_blocks(self):
        r.prepare(self.root);(self.root/'target/paidSha256').write_text('modified',encoding='utf-8')
        with self.assertRaisesRegex(r.PreparationError,'PREVIOUS_EVIDENCE_CHANGED'):r.check(self.root)
    def test_wrong_counts_and_edited_questions_are_rejected(self):
        p=self.root/r.FIXTURE;original=p.read_bytes();data=json.loads(original);data['limits']['web']=6;p.write_text(json.dumps(data),encoding='utf-8')
        with self.assertRaises(r.PreparationError):r.prepare(self.root)
        data=json.loads(original);data['scenarios'][0]['question']='different';p.write_text(json.dumps(data),encoding='utf-8')
        with self.assertRaises(r.PreparationError):r.prepare(self.root)
    def test_offline_subprocess_is_only_exact_new_tests_and_preserves_manifest(self):
        path,_=r.prepare(self.root);before=path.read_bytes();process=Mock(return_value=Mock(returncode=0))
        result=r.offline(self.root,process);args,kwargs=process.call_args
        self.assertEqual(['-o','-q','-Dtest='+r.TESTS,'test'],args[0][1:]);self.assertNotIn('env',kwargs);self.assertEqual(0,result['actualProviderCalls']);self.assertEqual(before,path.read_bytes())
    def test_failed_offline_tests_never_report_pass(self):
        r.prepare(self.root)
        with self.assertRaisesRegex(r.PreparationError,'OFFLINE_TESTS_FAILED'):r.offline(self.root,Mock(return_value=Mock(returncode=1)))
    def test_live_flag_rejects_before_prepare_check_or_subprocess(self):
        with patch.object(r,'prepare') as prepare,patch.object(r,'check') as check,patch.object(r,'offline') as offline:
            out=io.StringIO()
            with contextlib.redirect_stdout(out):self.assertEqual(2,r.main(['--live']))
            prepare.assert_not_called();check.assert_not_called();offline.assert_not_called();self.assertIn('LIVE_DISPATCH_NOT_IMPLEMENTED',out.getvalue())
    def test_path_escape_and_duplicate_json_keys_fail(self):
        with self.assertRaises(r.PreparationError):r.inside(self.root,'../outside')
        p=self.root/'duplicate.json';p.write_text('{"a":1,"a":2}',encoding='utf-8')
        with self.assertRaises(r.PreparationError):r.read_json(p)


if __name__=='__main__':unittest.main()
