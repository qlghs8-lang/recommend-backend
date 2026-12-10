"""Default-inert V9 per-SDK gate over the frozen memory-only Session."""
import json
import math
import os
import stat
import time
import uuid

import external_research_usage_v9_lifecycle as L
import external_usage_offline_session as O

S, C = L.S, L.C
WORK = 'target/external-research-usage-v9-sdk-20261205'
SLOT = 'synthetic-v9-sdk'
SOURCES = ('scripts/external_research_usage_v9_sdk.py',
           'scripts/test_external_research_usage_v9_sdk.py',
           'docs/AI_EXTERNAL_RESEARCH_USAGE_V9_SDK_2026-12-05.md')


class Stopped(ValueError):
    pass


def need(ok, code):
    if not ok:
        raise Stopped('V9_SDK_' + code)


def _path(root, name):
    C.PublicReader(root, '0'*64, fixture=True)
    need(name in (SLOT, SLOT+'/binding.json'), 'PATH')
    path = root/name
    need(path == path.resolve(), 'REDIRECT')
    for p in (path, *path.parents):
        try:
            info = p.lstat()
        except FileNotFoundError:
            continue
        need(not stat.S_ISLNK(info.st_mode) and not getattr(info, 'st_file_attributes', 0)&0x400, 'REDIRECT')
    return path


class _Reader(C.PublicReader):
    def _path(self, rel):
        need(rel == SLOT+'/binding.json', 'PATH')
        return _path(self.root, rel)


class SyntheticSession(O.Session):
    """No injectable transport, operational Grant, key loader or launch entry.

    The inherited sdk owns wire/usage/Lease decisions. Its existing dispatch_hook
    is the seam after wire validation and before reserve. Its allowance after
    reserve/DISPATCHED fsync still recomputes the original turn deadline.
    """
    def __init__(self, driver, *, enabled=False, fault='NONE', scenario='A1',
                 turn_clock=time.monotonic, lease_clock=time.monotonic, advance=None):
        need(enabled is True and type(self) is SyntheticSession and type(driver) is L.Driver,
             'SYNTHETIC_DISABLED')
        need(driver.state == 'RUN_PERMITTED' and type(driver.consumer) is S.Consumer
             and type(driver.consumer.reader) is S.FixtureReader, 'LIFECYCLE')
        required = {str(root/rel) for root in (C.frozen.CANONICAL, C.frozen.ECLIPSE) for rel in SOURCES}
        need(required <= set(driver.consumer.authority.index['files']), 'INDEX_COVERAGE')
        need(type(fault) is str and fault in O.FAULTS and type(scenario) is str
             and scenario in O.SCENARIOS and callable(turn_clock) and callable(lease_clock), 'ARGUMENT')
        self.driver = driver
        self.reader = _Reader(driver.root, driver.consumer.reader.prepared_sha256, fixture=True)
        self.gate_samples = []
        self._entered = False
        self._last_clock = None
        self._bound = None
        try:
            driver._unchanged()
            # Exclusive fixture slot: a partial creation is consumed, never repaired.
            _path(driver.root, SLOT).mkdir(exist_ok=False)
            folder = O.ROOT/O.OFFLINE/uuid.uuid4().hex
            lease = O.Lease(folder, lease_clock)
            super().__init__(lease, O.SyntheticTransport(fault, scenario), enabled=True,
                             advance=advance, turn_clock=turn_clock)
            self.transport.clock = turn_clock
            self._bound = dict(schemaVersion=1, syntheticOnly=True, scope=C.SCOPE,
                               lifecycleOwner=driver.start['owner'], leaseOwner=lease.owner,
                               leaseDirectory=folder.name,
                               evidenceSha256=driver.start['evidenceSha256'],
                               preparationSha256=driver.start['preparationSha256'])
            with _path(driver.root, SLOT+'/binding.json').open('xb') as out:
                out.write(json.dumps(self._bound, sort_keys=True, separators=(',', ':')).encode())
                out.flush(); os.fsync(out.fileno())
            self._binding()
            self.dispatch_hook = self._authorize
        except BaseException:
            if hasattr(self, 'lease'):
                self.lease.stopped = True
            raise Stopped('V9_SDK_BINDING_FAILED_NO_RESUME') from None

    def _binding(self):
        path = self.reader._path(SLOT+'/binding.json')
        need(path.stat().st_size <= 4096, 'BINDING_BOUND')
        C.exact(C.decode(self.reader._read(SLOT+'/binding.json')), self._bound)
        need(self.lease.synthetic is True and type(self.lease) is O.Lease
             and type(self.transport) is O.SyntheticTransport
             and self.lease.owner == self._bound['leaseOwner']
             and self.lease.directory == O.ROOT/O.OFFLINE/self._bound['leaseDirectory'], 'BINDING')

    def _clock(self):
        now = self.turn_clock()
        need(type(now) in (int, float) and math.isfinite(now)
             and (self._last_clock is None or now >= self._last_clock), 'CLOCK')
        self._last_clock = now
        return now

    def _authorize(self):
        # This is executed in frozen sdk's mutex, after all original wire guards.
        try:
            need(self._entered and len(self.gate_samples) < 16, 'SEQUENCE')
            started = self._clock()
            need(self.driver.state == 'RUN_PERMITTED', 'LIFECYCLE')
            self._binding(); self.driver._unchanged()
            raw, _ = self.driver.consumer._validate(self.driver.consumer.hello)
            C.exact(raw, self.driver.consumer.raw)
            self.driver._unchanged(); self._binding()
            need(self.driver.state == 'RUN_PERMITTED', 'LIFECYCLE')
            ended = self._clock()
            # No fresh 20s allocation. Validation, disk IO, and any earlier call
            # in this turn all count against frozen turn_started + 20.
            left = self.allowance()
            self.gate_samples.append(dict(gateMs=math.ceil((ended-started)*1000),
                                          remainingMs=math.floor(left*1000)))
        except BaseException:
            self.lease.stopped = True
            raise Stopped('V9_SDK_AUTHORIZATION_REJECTED_NO_RESUME') from None

    def sdk(self, raw):
        with self.mutex:
            if self._entered or self.dispatch_hook != self._authorize:
                self.lease.stopped = True
                raise Stopped('V9_SDK_REENTRY_OR_HOOK')
            # FINISH/abort cannot interleave between this call's V9 gate and
            # frozen dispatch/receive. No new lifecycle permit is minted.
            with self.driver.mutex:
                self._entered = True
                try:
                    return super().sdk(raw)
                finally:
                    self._entered = False

    def report(self):
        return dict(status='SYNTHETIC_SDK_GATE_ONLY', gateSamples=[dict(v) for v in self.gate_samples],
                    syntheticOnly=True, operationallyApproved=False, liveReady=False,
                    actualCalls=0, realClaims=0, newReservationUsd='0.00',
                    coldStability='UNVERIFIED', providerLatency='UNVERIFIED')


def main():
    print('{"status":"V9_SDK_DISABLED","actualCalls":0,"operationallyApproved":false}')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
