"""In-memory timing metadata only. Disabled by default; no IO or activation entry.

measure() invokes the supplied operation exactly once and preserves its return value
or original exception. Neither operation arguments/results nor exception details are
observed. This module never grants time, changes a deadline, sends or retries.
"""
import math
import threading
import time

STAGES = frozenset(('ARTIFACTS', 'CONTEXT', 'CLAIM_BINDING', 'WIRE_VALIDATION',
                    'BEFORE_RESERVE_GUARD', 'RESERVATION_FSYNC', 'DISPATCH_FSYNC',
                    'BEFORE_SEND_GUARD', 'TRANSPORT_WAIT'))
MAX_SAMPLES = 16
MAX_ELAPSED_MS = 20_000


class Observation:
    def __init__(self, *, enabled=False):
        if type(enabled) is not bool:
            raise ValueError('TIMING_BOOLEAN_REQUIRED')
        self.enabled = enabled
        self._rows = []
        self._sealed = False
        self._overflow = False
        self._invalid = False
        self._lock = threading.Lock()

    def _start(self, stage):
        with self._lock:
            if not self.enabled or self._sealed:
                return None
            if type(stage) is not str or stage not in STAGES:
                self._invalid = True
                return None
            if len(self._rows) == MAX_SAMPLES:
                self._overflow = True
                return None
            self._rows.append(dict(stage=stage, timing='UNOBSERVABLE', elapsedMs=None,
                                   clipped=False, operation='UNOBSERVED'))
            return len(self._rows) - 1

    def _finish(self, index, start, end, raised):
        with self._lock:
            if self._sealed:
                return
            row = self._rows[index]
            row['operation'] = 'RAISED' if raised else 'RETURNED'
            if start is None or end is None or end < start:
                return
            delta = end - start
            if not math.isfinite(delta):
                return
            row.update(timing='OBSERVED', elapsedMs=int(min(20, delta) * 1000),
                       clipped=delta > 20)

    def report(self):
        with self._lock:
            if not self.enabled:
                return None
            self._sealed = True
            return dict(diagnosticVersion=1, deadlineAuthority=False,
                        sampleLimit=MAX_SAMPLES, overflow=self._overflow,
                        invalidStageObserved=self._invalid,
                        samples=[dict(row) for row in self._rows])


def _sample(clock):
    try:
        value = clock()
        return value if type(value) in (int, float) and math.isfinite(value) else None
    except BaseException:
        return None


def measure(stage, operation, observation=None, *, clock=time.monotonic):
    if type(observation) is not Observation or not observation.enabled:
        return operation()
    try:
        index = observation._start(stage)
    except BaseException:
        index = None
    if index is None:
        return operation()
    start = _sample(clock)
    raised = False
    try:
        return operation()
    except BaseException:
        raised = True
        raise
    finally:
        try:
            observation._finish(index, start, _sample(clock), raised)
        except BaseException:
            pass
