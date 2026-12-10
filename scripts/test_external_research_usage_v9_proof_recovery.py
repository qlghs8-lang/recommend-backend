"""Synthetic files in owned UUID directories; never edits Eclipse bytecode."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
from pathlib import Path
import struct
import unittest
import uuid
from unittest.mock import patch

import external_research_usage_v9_proof_recovery as R
F=R.F


def bytecode(name='example/Test'):
    name=name.encode('ascii')
    return b'\xca\xfe\xba\xbe'+struct.pack('>HHH',0,61,3)+b'\x01'+struct.pack('>H',len(name))+name+b'\x07\x00\x01'+struct.pack('>HHH',0,2,0)


class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.root=R.O.ROOT/R.WORK/'fixtures'/uuid.uuid4().hex;self.root.mkdir(parents=True)
        self.path=self.root/'example/Test.class';self.path.parent.mkdir();self.path.write_bytes(bytecode())
        self.group=dict(directory=str(self.root),pattern='*.class',members=['example/Test.class'])
        self.index=dict(schemaVersion=1,files={str(self.path):F.sha(self.path)},groups=[self.group]);self.digest=F.digest(self.index)
        self.stage=R.O.ROOT/R.WORK/'rehearsals'/uuid.uuid4().hex
    def assess(self):return R._assess(self.index,F.digest(self.index))

    def test_exact_original_and_same_hash_extra_are_distinct_states(self):
        self.assertEqual([],self.assess()['differences'])
        extra=self.root/'example/Extra.class';extra.write_bytes(self.path.read_bytes())
        value=self.assess();self.assertEqual([],value['changedLeaves']);self.assertEqual([],value['missingLeaves'])
        self.assertEqual({'example/Extra.class':F.sha(extra)},value['differences'][0]['extraSha256'])
        with self.assertRaisesRegex(F.ProofError,'^PROOF_EXACT_SET$'):F.verify(self.index,expected_digest=self.digest)

    def test_changed_and_missing_expected_leaves_are_not_explained_by_extras(self):
        self.path.write_bytes(b'changed');self.assertEqual([str(self.path)],self.assess()['changedLeaves'])
        self.path.unlink();report=self.assess();self.assertEqual([str(self.path)],report['missingLeaves'])
        self.assertEqual(['example/Test.class'],report['differences'][0]['missing'])

    def test_bad_digest_before_filesystem_observation(self):
        with patch.object(R,'safe',side_effect=AssertionError):
            with self.assertRaises(R.Rejected):R._assess(self.index,'0'*64)

    def test_private_and_traversal_paths_rejected(self):
        for name in (str(R.O.ROOT/'.env'),str(R.O.ROOT/'target/../test.class')):
            index=deepcopy(self.index);index['files']={name:'a'*64}
            with self.assertRaises((R.Rejected,F.ProofError)):R._assess(index,F.digest(index))

    def test_class_parser_reads_identity_without_decoding_string_literals(self):
        self.assertEqual('example/Test',R.class_name(bytecode()))
        raw=bytecode();count=struct.pack('>H',4)
        raw=raw[:8]+count+raw[10:-6]+b'\x01\x00\x02\xc0\x80'+raw[-6:]
        self.assertEqual('example/Test',R.class_name(raw))

    def test_class_parser_bounds_tags_and_bad_references(self):
        for raw in (b'bad',bytecode()[:-5],bytecode().replace(b'\xca\xfe',b'\x00\x00'),
                    bytecode()[:10]+b'\xff',b'x'*(R.MAX_CLASS_BYTES+1)):
            with self.assertRaises(R.Rejected):R.class_name(raw)

    def test_staged_projection_exact_hashes_and_source_untouched(self):
        (self.root/'example/Extra.class').write_bytes(b'preserve')
        before={p.name:p.read_bytes() for p in self.path.parent.iterdir()}
        derived=R._stage(self.index,self.digest,self.group,self.stage)
        self.assertEqual(self.path.read_bytes(),(self.stage/'example/Test.class').read_bytes())
        self.assertEqual(before,{p.name:p.read_bytes() for p in self.path.parent.iterdir()})
        self.assertNotEqual(F.digest(derived),self.digest)
        self.assertEqual(1,F.verify(derived,expected_digest=F.digest(derived))['files'])
        with self.assertRaises(F.ProofError):F.verify(self.index,expected_digest=self.digest)

    def test_stage_duplicate_never_overwrites(self):
        R._stage(self.index,self.digest,self.group,self.stage);raw=(self.stage/'example/Test.class').read_bytes()
        with self.assertRaises(FileExistsError):R._stage(self.index,self.digest,self.group,self.stage)
        self.assertEqual(raw,(self.stage/'example/Test.class').read_bytes())

    def test_stage_source_change_leaves_partial_slot_and_original_untouched(self):
        self.path.write_bytes(b'changed')
        with self.assertRaises(R.Rejected):R._stage(self.index,self.digest,self.group,self.stage)
        self.assertTrue(self.stage.is_dir());self.assertEqual(b'changed',self.path.read_bytes())
        self.assertFalse((self.stage/'example/Test.class').exists())

    def test_stage_foreign_destination_and_unsafe_member_refused(self):
        for folder in (self.root,self.stage.parent/'named',R.O.ROOT/'target'/uuid.uuid4().hex):
            with self.assertRaises(R.Rejected):R._stage(self.index,self.digest,self.group,folder)
        altered=deepcopy(self.index);altered['groups'][0]['members']=['../Test.class']
        with self.assertRaises(F.ProofError):R._stage(altered,F.digest(altered),altered['groups'][0],self.stage)
        self.assertFalse(self.stage.exists())

    def test_stage_rejects_nonclass_and_digest_before_creation(self):
        for digest in ('0'*64,None):
            with self.assertRaises(R.Rejected):R._stage(self.index,digest,self.group,self.stage)
        altered=deepcopy(self.index);altered['groups'][0]['pattern']='*'
        with self.assertRaises(R.Rejected):R._stage(altered,F.digest(altered),altered['groups'][0],self.stage)
        self.assertFalse(self.stage.exists())

    def test_reparse_component_is_rejected(self):
        from types import SimpleNamespace
        with patch.object(Path,'lstat',return_value=SimpleNamespace(st_mode=0,st_file_attributes=0x400)):
            with self.assertRaises(F.ProofError):R.safe(self.path)

    def test_defaults_exact_false_and_cli_are_inert(self):
        with patch.object(R,'_original',side_effect=AssertionError):
            for enabled in (False,None,0,1,'yes',[],{}):
                with self.assertRaises(R.Rejected):R.inspect(enabled=enabled)
                with self.assertRaises(R.Rejected):R.rehearse(enabled=enabled)
        out=StringIO()
        with redirect_stdout(out):self.assertEqual(0,R.main())
        self.assertIn('DISABLED',out.getvalue())

    def test_failed_inspection_sanitizes_exception(self):
        with patch.object(R,'_original',side_effect=RuntimeError('PRIVATE_CANARY')):
            with self.assertRaisesRegex(R.Rejected,'^V9_PROOF_RECOVERY_INSPECTION$'):R.inspect(enabled=True)


if __name__=='__main__':unittest.main()
