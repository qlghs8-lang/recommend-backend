"""Offline fixture worker scheduling only; default disabled.

No proof replacement/cache/clock hook, claim writer, private loader or real entry.
Only the owning marked fixture process can receive a temporary Windows priority.
"""
from contextlib import contextmanager
import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import sys

import external_research_usage_v9_connection as P
C,S=P.C,P.S
WORK='target/external-research-usage-v9-proof-stability-20261206'
SOURCES=('scripts/external_research_usage_v9_proof_worker.py',
         'scripts/test_external_research_usage_v9_proof_worker.py',
         'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_PROOF_STABILITY_2026-12-06.md')
NORMAL=0x20
ABOVE_NORMAL=0x8000


class Rejected(ValueError):pass


def need(ok):
    if not ok:raise Rejected('V9_OFFLINE_PROOF_WORKER_REJECTED')


def fixture(root):
    """Same marked public fixture boundary; never accept canonical/live roots."""
    need(type(root) is type(Path()) and root.is_absolute())
    base=P.V.ROOT/C.OFFLINE
    need(root.parent==base and len(root.name)==32 and all(c in '0123456789abcdef' for c in root.name))
    try:
        reader=S.FixtureReader(root,'a'*64)
        C.exact(C.decode(reader._read(S.MARKER)),S.PURPOSE)
    except (OSError,C.Rejected):raise Rejected('V9_OFFLINE_PROOF_WORKER_REJECTED') from None


class _Windows:
    def __init__(self):
        need(sys.platform=='win32')
        self.api=ctypes.WinDLL('kernel32',use_last_error=True)
        self.api.GetCurrentProcess.restype=wintypes.HANDLE
        self.api.GetPriorityClass.argtypes=(wintypes.HANDLE,)
        self.api.GetPriorityClass.restype=wintypes.DWORD
        self.api.SetPriorityClass.argtypes=(wintypes.HANDLE,wintypes.DWORD)
        self.api.SetPriorityClass.restype=wintypes.BOOL
        # A pseudo handle addresses this process only. No arbitrary PID API.
        self.handle=self.api.GetCurrentProcess()

    def get(self):return self.api.GetPriorityClass(self.handle)
    def set(self,value):need(bool(self.api.SetPriorityClass(self.handle,value)))


@contextmanager
def scheduled(root,*,enabled=False):
    """Only NORMAL -> ABOVE_NORMAL, restored exactly. No higher priority class.

    Enter before loading/claiming the *synthetic* Grant. Kernel lookup is after
    fixture validation, and no subprocess/network/registry is used here.
    """
    need(enabled is True)
    fixture(root)
    api=_Windows();old=api.get()
    need(old==NORMAL)
    changed=False
    try:
        changed=True  # Restore even if the update/readback reports failure.
        api.set(ABOVE_NORMAL);need(api.get()==ABOVE_NORMAL)
        yield
    finally:
        if changed:
            api.set(old);need(api.get()==old)


def main():
    print('{"status":"V9_OFFLINE_PROOF_WORKER_DISABLED","actualCalls":0,"realClaims":0,"liveReady":false}')
    return 0


if __name__=='__main__':raise SystemExit(main())
