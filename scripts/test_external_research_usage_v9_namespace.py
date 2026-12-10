"""Real Windows sharing locks; synthetic files only, never live class mutation."""
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import json
import unittest
import uuid
from unittest.mock import patch

import external_research_usage_v9_namespace as N
F=N.F


class NamespaceTests(unittest.TestCase):
    def setUp(self):
        self.root=N.R.O.ROOT/N.WORK/'fixtures'/uuid.uuid4().hex
        self.base=self.root/'classes';self.base.mkdir(parents=True)
        (self.base/'Pinned.class').write_bytes(b'pinned')
        (self.base/'Extra.class').write_bytes(b'extra')
        (self.base/'Other.class').write_bytes(b'other')
        self.expected={'Pinned.class':F.sha(self.base/'Pinned.class')}
        self.extras={p:F.sha(self.base/p) for p in ('Extra.class','Other.class')}
        self.folder=self.root/'transaction'
        self.tx=N._Transaction(self.base,self.folder,self.expected,self.extras,fixture=True)

    def test_complete_backup_detach_read_locks_and_exact_restoration(self):
        before=N._tree(self.base)
        try:
            self.tx.enter();self.assertEqual(self.expected,N._tree(self.base))
            for rel,sha in self.extras.items():self.assertEqual(sha,F.sha(self.folder/'backup'/rel))
            with self.assertRaises(PermissionError):(self.base/'Pinned.class').write_bytes(b'changed')
            with self.assertRaises(PermissionError):(self.folder/'separated/Extra.class').write_bytes(b'changed')
        finally:self.tx.close()
        self.assertTrue(self.tx.restored);self.assertEqual(before,N._tree(self.base))
        self.assertEqual('RESTORED',json.loads((self.folder/'restoration.json').read_bytes())['status'])
        # All sharing locks released, including pinned files.
        with (self.base/'Pinned.class').open('r+b') as out:out.write(b'pinned')

    def test_body_failure_still_restores(self):
        try:
            self.tx.enter();raise RuntimeError('FAKE_BODY_ERROR')
        except RuntimeError:pass
        finally:self.tx.close()
        self.assertTrue(self.tx.restored)

    def test_all_backups_precede_first_rename(self):
        original=Path.rename
        def rename(path,destination):
            self.assertTrue(all((self.folder/'backup'/p).is_file() for p in self.extras))
            return original(path,destination)
        with patch.object(Path,'rename',rename):
            try:self.tx.enter()
            finally:self.tx.close()
        self.assertTrue(self.tx.restored)

    def test_partial_rename_failure_rolls_back_and_consumes_slot(self):
        original=Path.rename;calls=[]
        def fail(path,destination):
            if destination.is_relative_to(self.folder/'separated'):
                calls.append(path)
                if len(calls)==2:raise OSError('CANARY')
            return original(path,destination)
        with patch.object(Path,'rename',fail):
            with self.assertRaises(N.Rejected):self.tx.enter()
        self.assertTrue(self.tx.restored);self.assertEqual(self.expected|self.extras,N._tree(self.base))
        with self.assertRaises(N.Rejected):self.tx.enter()

    def test_existing_transaction_is_never_adopted_or_modified(self):
        self.folder.mkdir();(self.folder/'previous.json').write_bytes(b'PRESERVE')
        with self.assertRaises(FileExistsError):self.tx.enter()
        self.tx.close();self.assertEqual(['previous.json'],[p.name for p in self.folder.iterdir()])
        self.assertEqual(self.expected|self.extras,N._tree(self.base))

    def test_create_during_window_detected_and_never_discarded(self):
        self.tx.enter();created=self.base/'Concurrent.class';created.write_bytes(b'new')
        with self.assertRaises(N.Rejected):self.tx.check()
        with self.assertRaises(N.Rejected):self.tx.close()
        self.assertEqual(b'new',created.read_bytes())
        for rel,sha in (self.expected|self.extras).items():self.assertEqual(sha,F.sha(self.base/rel))

    def test_restore_conflict_preserves_both_versions_without_overwrite(self):
        self.tx.enter();conflict=self.base/'Extra.class';conflict.write_bytes(b'concurrent')
        with self.assertRaises(N.Rejected):self.tx.close()
        self.assertEqual(b'concurrent',conflict.read_bytes())
        self.assertEqual(b'extra',(self.folder/'backup/Extra.class').read_bytes())
        self.assertEqual(b'extra',(self.folder/'separated/Extra.class').read_bytes())
        self.assertEqual(self.extras['Other.class'],F.sha(self.base/'Other.class'))

    def test_identical_concurrent_regeneration_is_preserved_and_hashes_match(self):
        self.tx.enter();(self.base/'Extra.class').write_bytes(b'extra')
        with self.assertRaises(N.Rejected):self.tx.check()
        self.tx.close();self.assertTrue(self.tx.restored)
        self.assertTrue((self.folder/'separated/Extra.class').exists())

    def test_lost_separated_name_recovers_only_from_verified_backup(self):
        self.tx.enter();(self.folder/'separated/Extra.class').unlink()
        self.tx.close();self.assertTrue(self.tx.restored)

    def test_rename_before_journal_update_still_restores(self):
        self.tx.enter();self.tx.moved=[]
        self.tx.close();self.assertTrue(self.tx.restored)

    def test_source_mutation_before_entry_never_moves_any_file(self):
        (self.base/'Extra.class').write_bytes(b'changed')
        with self.assertRaises(N.Rejected):self.tx.enter()
        self.assertEqual(b'changed',(self.base/'Extra.class').read_bytes())
        self.assertFalse((self.folder/'separated').exists());self.assertFalse(self.tx.locks)

    def test_lock_failure_releases_partial_locks_without_moves(self):
        original=N._ReadLock;calls=[]
        def lock(path,allow):
            calls.append(path)
            if len(calls)==2:raise OSError('CANARY')
            return original(path,allow)
        with patch.object(N,'_ReadLock',side_effect=lock):
            with self.assertRaises(N.Rejected):self.tx.enter()
        self.assertFalse(self.tx.locks);self.assertFalse(self.tx.moved)
        self.assertEqual(self.expected|self.extras,N._tree(self.base))

    def test_second_restore_is_no_op(self):
        self.tx.enter();self.tx.close();before=(self.folder/'restoration.json').read_bytes()
        self.tx.close();self.assertEqual(before,(self.folder/'restoration.json').read_bytes())

    def test_paths_and_scope_reject_before_mutation(self):
        for name in ('../A.class','/A.class','A\\B.class','C:/A.class','A.java'):
            with self.assertRaises(N.Rejected):N._path(self.base,name)
        with self.assertRaises(N.Rejected):N._Transaction(self.base,self.folder,self.expected,self.extras,fixture=False)

    def test_default_and_cli_do_not_read_live_audit(self):
        with patch.object(F,'sha',side_effect=AssertionError):
            for enabled in (False,None,0,1,'true',[],{}):
                with self.assertRaises(N.Rejected):
                    with N.temporary(enabled=enabled):pass
        out=StringIO()
        with redirect_stdout(out):self.assertEqual(0,N.main())
        self.assertIn('DISABLED',out.getvalue())


if __name__=='__main__':unittest.main()
