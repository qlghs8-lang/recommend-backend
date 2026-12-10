"""Default-disabled, one-shot temporary class namespace for synthetic checks.

No provider, settings discovery, approval or paid launcher. Original index stays
unchanged. All removed live names have verified independent backups first.
"""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import re
import sys

import external_research_usage_v9_proof_recovery as R
F=R.F
WORK='target/external-research-usage-v9-namespace-20261206'
AUDIT_SHA='6c31ce0eb58b2e0392b89df7c50995c74d510bb3b23ae40bfc05194362805cf8'
SOURCES=('scripts/external_research_usage_v9_namespace.py','scripts/test_external_research_usage_v9_namespace.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_NAMESPACE_2026-12-06.md')


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_NAMESPACE_REJECTED')


def _path(base,rel):
    need(type(rel) is str and rel.endswith('.class') and '\\' not in rel and ':' not in rel
         and all(part not in ('','.','..') for part in rel.split('/')))
    path=R.safe(base/rel);need(path.is_relative_to(base));return path


def _tree(base):
    return {rel:F.sha(_path(base,rel)) for rel in sorted(F._scan(R.safe(base),'*.class',lambda:None))}


def _record(folder,name,value):
    path=R.safe(folder/name);raw=json.dumps(value,sort_keys=True,indent=2).encode()
    with path.open('xb') as out:need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno())
    need(path.read_bytes()==raw)


class _ReadLock:
    def __init__(self,path,allow_rename):
        need(sys.platform=='win32');self.api=ctypes.WinDLL('kernel32',use_last_error=True);self.handle=None
        self.api.CreateFileW.argtypes=(wintypes.LPCWSTR,wintypes.DWORD,wintypes.DWORD,ctypes.c_void_p,wintypes.DWORD,wintypes.DWORD,wintypes.HANDLE)
        self.api.CreateFileW.restype=wintypes.HANDLE
        self.api.CloseHandle.argtypes=(wintypes.HANDLE,);self.api.CloseHandle.restype=wintypes.BOOL
        # READ access, READ sharing, optional DELETE sharing for our renames.
        # Every handle denies write access through any NTFS hard-link alias.
        handle=self.api.CreateFileW(str(R.safe(path)),0x80000000,1|(4 if allow_rename else 0),None,3,0x00200000,None)
        need(handle not in (None,ctypes.c_void_p(-1).value));self.handle=handle
    def close(self):
        if self.handle is not None:
            handle=self.handle;self.handle=None;need(bool(self.api.CloseHandle(handle)))


class _Transaction:
    def __init__(self,base,folder,expected,extras,*,fixture):
        need(type(fixture) is bool and type(base) is type(Path()) and type(folder) is type(Path()))
        if fixture:
            root=base.parent
            need(base==root/'classes' and folder==root/'transaction' and root.parent==R.O.ROOT/WORK/'fixtures'
                 and re.fullmatch('[a-f0-9]{32}',root.name) is not None)
        else:
            need(base==F.ECLIPSE/'target/test-classes' and folder==F.ECLIPSE/WORK/'transaction-v1')
        need(type(expected) is dict and type(extras) is dict and expected and extras
             and len(expected)+len(extras)<=F.MAX_FILES and set(expected).isdisjoint(extras))
        for rel,sha in (expected|extras).items():
            _path(base,rel);need(type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha) is not None)
        self.base,self.folder,self.expected,self.extras=R.safe(base),R.safe(folder),dict(expected),dict(extras)
        self.locks=[];self.moved=[];self.started=False;self.consumed=False;self.detached=False;self.closed=False;self.restored=False

    def _close_locks(self):
        failed=False
        for lock in reversed(self.locks):
            try:lock.close()
            except Exception:failed=True
        self.locks=[];need(not failed)

    def enter(self):
        need(not self.started);self.started=True
        self.folder.mkdir(parents=True,exist_ok=False)  # Consumed even after failure.
        self.consumed=True
        try:
            need(_tree(self.base)==self.expected|self.extras)
            for rel in sorted(self.expected|self.extras):self.locks.append(_ReadLock(_path(self.base,rel),rel in self.extras))
            need(_tree(self.base)==self.expected|self.extras)
            _record(self.folder,'manifest.json',dict(status='SYNTHETIC_TEMPORARY_NAMESPACE_NO_RESUME',
                originalIndexDigest=R.ORIGINAL_DIGEST,expectedSha256=self.expected,extraSha256=self.extras,
                liveReady=False,paidExecutionApproved=False))
            # Finish and verify every independent backup before moving any name.
            for rel,sha in sorted(self.extras.items()):
                source=_path(self.base,rel);backup=_path(self.folder/'backup',rel)
                backup.parent.mkdir(parents=True,exist_ok=True);R.safe(backup)
                with source.open('rb') as inp:raw=inp.read(R.MAX_CLASS_BYTES+1)
                need(len(raw)<=R.MAX_CLASS_BYTES and F.hashlib.sha256(raw).hexdigest()==sha)
                with backup.open('xb') as out:need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno())
                need(F.sha(backup)==sha)
            for rel,sha in sorted(self.extras.items()):
                need(_tree(self.base)==self.expected|{p:h for p,h in self.extras.items() if p not in self.moved})
                source=_path(self.base,rel);destination=_path(self.folder/'separated',rel)
                destination.parent.mkdir(parents=True,exist_ok=True);need(not destination.exists() and F.sha(source)==sha)
                source.rename(destination)  # Windows rename never overwrites an existing name.
                self.moved.append(rel);need(F.sha(destination)==sha)
            self.detached=True;self.check()
            _record(self.folder,'detached.json',dict(status='DETACHED_SYNTHETIC_ONLY',classes=len(self.moved)))
            return self
        except BaseException:
            self.close();raise Rejected('V9_NAMESPACE_PREPARATION') from None

    def check(self):
        need(self.detached and not self.closed)
        # Existing files are write/delete locked; class creation is detected here.
        need(F._scan(self.base,'*.class',lambda:None)==set(self.expected))

    def close(self):
        if self.closed:return
        self.closed=True
        if not self.consumed:return
        conflicts=[]
        try:
            # Discover every known extra name, including a rename completed just
            # before interruption but not yet appended to the in-memory journal.
            for rel in reversed(sorted(self.extras)):
                try:
                    target=_path(self.base,rel);separated=_path(self.folder/'separated',rel)
                    backup=_path(self.folder/'backup',rel);sha=self.extras[rel]
                    if target.exists():
                        # A concurrent compiler owns this name. Never overwrite it.
                        need(F.sha(target)==sha)
                    elif separated.exists():
                        need(F.sha(separated)==sha);separated.rename(target)
                    else:
                        # An external deletion of the separated name cannot lose
                        # the independent backup. Recreate only an absent name.
                        need(F.sha(backup)==sha)
                        with backup.open('rb') as inp:raw=inp.read(R.MAX_CLASS_BYTES+1)
                        need(F.hashlib.sha256(raw).hexdigest()==sha)
                        with target.open('xb') as out:need(out.write(raw)==len(raw));out.flush();os.fsync(out.fileno())
                    need(F.sha(target)==sha)
                except Exception:conflicts.append(rel)
            self.restored=not conflicts and _tree(self.base)==self.expected|self.extras
            _record(self.folder,'restoration.json',dict(status='RESTORED' if self.restored else 'RESTORATION_CONFLICT',
                conflicts=conflicts,movedClasses=len(self.moved),completeSha256Match=self.restored,
                originalIndexUnchanged=True,liveReady=False,paidExecutionApproved=False))
        finally:self._close_locks()
        need(self.restored)


@contextmanager
def temporary(*,enabled=False):
    need(enabled is True);transaction=None
    try:
        audit_path=R.safe(F.ROOT/R.WORK/'audit-result.json')
        with audit_path.open('rb') as source:raw=source.read(512*1024+1)
        need(len(raw)<=512*1024 and F.hashlib.sha256(raw).hexdigest()==AUDIT_SHA)
        audit=json.loads(raw);need(R.inspect(enabled=True)==audit)
        difference=audit['differences'][0];need(len(audit['differences'])==1 and len(difference['extraSha256'])==82)
        index=R._original();base=F.ECLIPSE/'target/test-classes'
        group=next(g for g in index['groups'] if g['directory']==str(base))
        expected={rel:index['files'][str(base/rel)] for rel in group['members']}
        transaction=_Transaction(base,F.ECLIPSE/WORK/'transaction-v1',expected,difference['extraSha256'],fixture=False)
        transaction.enter();yield transaction
    finally:
        if transaction is not None:transaction.close()


def main():
    print('{"status":"V9_NAMESPACE_DISABLED","actualCalls":0,"liveReady":false}');return 0


if __name__=='__main__':raise SystemExit(main())
