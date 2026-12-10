import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

import external_fresh_artifact_proof as F

CANARY='private-canary-proof-file-response-exception'


class FreshProofTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=F.ROOT/'target',prefix='fresh-proof-')
        self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        (self.root/'nested').mkdir();self.a=self.root/'a.json';self.b=self.root/'nested/b.class'
        self.a.write_text(CANARY);self.b.write_bytes(b'public-synthetic-class')
        self.index=dict(schemaVersion=1,files={str(p):F.sha(p) for p in (self.a,self.b)},
            groups=[dict(directory=str(self.root),pattern='*',members=['a.json','nested/b.class'])])
        self.pin=F.digest(self.index)

    def verify(self):return F.verify(self.index,expected_digest=self.pin)

    def reject(self,code=None):
        with self.assertRaises(F.ProofError) as caught:self.verify()
        self.assertNotIn(CANARY,str(caught.exception))
        if code:self.assertEqual(code,str(caught.exception))

    def test_fresh_hashes_every_call_no_success_cache(self):
        with patch.object(F,'sha',wraps=F.sha) as sha:
            self.verify();self.verify();self.assertEqual(4,sha.call_count)
        self.a.write_text('changed');self.reject('PROOF_FILE_CHANGED')

    def test_digest_rejects_index_changes_before_file_reads(self):
        self.index['files'][str(self.a)]='0'*64
        with patch.object(F,'sha') as sha:
            self.reject('PROOF_INDEX_CHANGED');sha.assert_not_called()

    def test_extra_missing_and_renamed_files_reject(self):
        (self.root/'extra.class').write_bytes(b'new');self.reject('PROOF_EXACT_SET')
        (self.root/'extra.class').unlink();self.b.rename(self.root/'nested/renamed.class')
        self.reject('PROOF_PATH_UNAVAILABLE')

    def test_non_class_extra_is_allowed_only_for_class_only_set(self):
        self.index['groups'][0].update(pattern='*.class',members=['nested/b.class']);self.pin=F.digest(self.index)
        (self.root/'ignored.txt').write_text('not executable');self.verify()
        (self.root/'extra.class').write_bytes(b'new');self.reject('PROOF_EXACT_SET')

    def test_link_or_junction_flag_rejects_before_hashing(self):
        for mode,attributes in ((0o120777,0),(0o040777,0x400)):
            info=SimpleNamespace(st_mode=mode,st_file_attributes=attributes)
            with self.subTest(mode=mode),patch.object(F,'_status',return_value=info),patch.object(F,'sha') as sha:
                self.reject('PROOF_LINK');sha.assert_not_called()

    def test_link_added_during_hash_is_caught_by_end_check(self):
        original=F.sha;mutated=[False];original_status=F._status
        def sha(path,**kwargs):
            value=original(path,**kwargs);mutated[0]=True;return value
        def linked(path):
            return SimpleNamespace(st_mode=0o040777,st_file_attributes=0x400) if mutated[0] and path==self.root else original_status(path)
        with patch.object(F,'sha',side_effect=sha),patch.object(F,'_status',linked):self.reject('PROOF_LINK')

    def test_exact_set_is_reenumerated_after_hashes(self):
        original=F.sha;added=[False]
        def sha(path,**kwargs):
            value=original(path,**kwargs)
            if not added[0]:(self.root/'late.class').write_bytes(b'late');added[0]=True
            return value
        with patch.object(F,'sha',side_effect=sha):self.reject('PROOF_EXACT_SET')

    def test_shared_ancestors_checked_twice_per_invocation_not_per_leaf(self):
        original=F._status;calls=[]
        def check(path):calls.append(path);return original(path)
        with patch.object(F,'_status',check):self.verify()
        # Directory enumeration also checks descendants; the shared root's ancestors are checked twice.
        self.assertEqual(2,calls.count(F.ROOT.parent))

    def test_untrusted_roots_aliases_secret_suffixes_and_missing_members_reject(self):
        for path in ('C:/Windows/win.ini',str(self.root/'../outside'),str(self.root/'.env'),str(self.root/'application.properties')):
            value=dict(schemaVersion=1,files={path:'0'*64},groups=[])
            with self.subTest(path=path),self.assertRaises(F.ProofError):F.verify(value,expected_digest=F.digest(value))
        self.index['groups'][0]['members'].append('not-pinned.class');self.pin=F.digest(self.index)
        self.reject('PROOF_MEMBER_NOT_PINNED')

    def test_malformed_schema_digest_and_bounds_fail_before_content(self):
        cases=[{},dict(self.index,extra=CANARY),dict(self.index,schemaVersion=True),dict(self.index,files={}),
               dict(self.index,groups=self.index['groups']*(F.MAX_GROUPS+1))]
        for value in cases:
            with self.subTest(value=list(value)),patch.object(F,'sha') as sha,self.assertRaises(F.ProofError):
                F.verify(value,expected_digest=F.digest(value))
            sha.assert_not_called()
        with self.assertRaises(F.ProofError):F.verify(self.index,expected_digest=CANARY)

    def test_projection_contains_counts_only(self):
        report=self.verify();self.assertEqual(2,report['files']);self.assertEqual(1,report['groups'])
        self.assertFalse(report['hashesCachedAcrossCalls']);self.assertNotIn(CANARY,json.dumps(report))

    def test_leaf_short_alias_without_actual_name_is_rejected(self):
        original=F._canonical_names
        def names(parent):
            value=original(parent)
            if parent==self.a.parent:value.discard(F.os.path.normcase(self.a.name))
            return value
        with patch.object(F,'_canonical_names',side_effect=names):self.reject('PROOF_LEAF_ALIAS')

    def test_parent_canonical_redirection_is_rejected(self):
        original=Path.resolve
        def resolve(path,*args,**kwargs):return self.root/'redirected' if path==self.b.parent else original(path,*args,**kwargs)
        with patch.object(Path,'resolve',resolve):self.reject('PROOF_REDIRECT')

    def test_deadline_exhaustion_does_not_reuse_last_success(self):
        F.verify(self.index,expected_digest=self.pin,deadline=6.,clock=lambda:0.)
        with patch.object(F,'sha') as sha,self.assertRaises(F.ProofError) as caught:
            F.verify(self.index,expected_digest=self.pin,deadline=6.,clock=lambda:6.)
        self.assertEqual('PROOF_DEADLINE',str(caught.exception));sha.assert_not_called()

    def test_deadline_is_rechecked_during_file_reads(self):
        original=F.sha;clock=[0.]
        def sha(path,**kwargs):
            clock[0]=6.;return original(path,**kwargs)
        with patch.object(F,'sha',side_effect=sha),self.assertRaises(F.ProofError) as caught:
            F.verify(self.index,expected_digest=self.pin,deadline=6.,clock=lambda:clock[0])
        self.assertEqual('PROOF_DEADLINE',str(caught.exception))


if __name__=='__main__':unittest.main()
