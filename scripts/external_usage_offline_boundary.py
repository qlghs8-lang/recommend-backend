"""Opt-in, memory-only receive seam. No Session, operational lease, files or paid entry.

The sibling _receive preserves frozen X.receive's ordering and error mapping; only
its B.usage/request-output pair is delegated to the separate authoritative wrapper.
New reports are published by the caller AFTER confirmed legacy transport reporting.
"""
from copy import deepcopy
import threading
import time

import external_transport_diagnostics as X
import external_usage_contract_diagnostics as D

B = X.B


class OfflineClosedError(RuntimeError):
    pass


class MemoryReply:
    """One synthetic HTTP response, consumed in memory; no injected remote factory."""
    def __init__(self, payload, *, status=200, content_type='application/json'):
        B.require(type(payload) is bytes and len(payload) <= 4 * 1024 * 1024 + 1,
                  'OFFLINE_RESPONSE_BYTES')
        B.require(type(status) is int and 100 <= status <= 599
                  and type(content_type) is str, 'OFFLINE_HTTP_SHAPE')
        self.payload = payload
        self.status = status
        self.content_type = content_type
        self.sock = None
        self.requests = 0
        self.closed = False
        self._claimed = False
        self._claim_lock = threading.Lock()

    def _claim(self):
        with self._claim_lock:
            if self._claimed: return False
            self._claimed = True
            return True

    def connect(self): pass

    def request(self, method, path, body, headers):
        B.require(method == 'POST' and path == '/v1/responses' and body == b'{}'
                  and 'Authorization' not in headers, 'OFFLINE_REQUEST_ONLY')
        self.requests += 1

    def getresponse(self): return self
    def getheader(self, *args): return self.content_type

    def read1(self, count):
        part = self.payload[:count]
        self.payload = self.payload[count:]
        return part

    def close(self): self.closed = True


class _CallLease:
    """Just the receive interface, not a claim/reservation/dispatch or durable ledger."""
    def __init__(self, boundary, token):
        self.boundary = boundary
        self.token = token
        self.mutex = boundary._lock
        self.transport_confirmed = False

    @property
    def stopped(self): return not self.boundary._owns(self.token)

    def event(self, stage, values):
        self.boundary._record_legacy(self.token, stage, values)
        if stage == 'SAFE_TRANSPORT_DIAGNOSTIC': self.transport_confirmed = True


def _receive(transport, wait, request, kind, lease, observation, clock):
    """Frozen receive sibling; never monkeypatches or replays the usage authority."""
    probe = X.Probe(wait, clock)
    try:
        body = B.bounded(X.ObservedTransport(transport, probe), 'SDK', '/v1/responses', b'{}', wait)
        probe.observe('JSON')
        try: decoded = B.decode(body)
        except Exception: raise X.SafeFailure('JSON_INVALID') from None
        probe.observe('USAGE')
        try:
            safe = {k: v for k, v in decoded.get('usage', {}).items()
                    if k in {'input_tokens', 'output_tokens', 'total_tokens'}
                    and type(v) is int and 0 <= v <= 2_000_000_000}
            billed = decoded.get('tool_usage', {}).get('web_search', {}).get('num_requests')
            if type(billed) is int and 0 <= billed <= 2_000_000_000: safe['reportedBillableSearches'] = billed
            with lease.mutex:
                B.require(not lease.stopped, 'RUN_STOPPED_LATE_RESULT_IGNORED')
                lease.event('SAFE_RESPONSE_DIAGNOSTIC', safe)
            usage = D.validate(decoded, kind, request, observation=observation)
        except Exception: raise X.SafeFailure('USAGE_CONTRACT') from None
    except Exception as error:
        report = probe.seal(error)
        with lease.mutex:
            if not lease.stopped: lease.event('SAFE_TRANSPORT_DIAGNOSTIC', report)
        raise X.SafeFailure(report['error']) from None
    report = probe.seal()
    with lease.mutex:
        B.require(not lease.stopped, 'RUN_STOPPED_LATE_RESULT_IGNORED')
        lease.event('SAFE_TRANSPORT_DIAGNOSTIC', report)
    return body, decoded, usage


class OfflineBoundary:
    """Disabled by default. At most one rejection report; only the last call's legacy rows.

    A call's worker handles memory HTTP only. Caller-owned tokens exclude duplicate,
    foreign, stale and late publication. Any call failure/stop is terminal, including
    diagnostic append failure before or after an in-memory append. No retries exist.
    """
    def __init__(self, *, enabled=False):
        self._enabled = enabled is True
        self._lock = threading.RLock()
        self._active = None
        self._stopped = False
        self._events = []
        self._legacy = []

    @property
    def events(self):
        with self._lock: return tuple(deepcopy(self._events))

    @property
    def legacy_events(self):
        with self._lock: return tuple(deepcopy(self._legacy))

    @property
    def stopped(self):
        with self._lock: return self._stopped

    def stop(self):
        with self._lock:
            self._stopped = True
            self._active = None

    def _owns(self, token):
        return (not self._stopped and self._active is token
                and token[1] == threading.get_ident())

    def _begin(self, reply):
        with self._lock:
            if not self._enabled or self._stopped or self._active is not None:
                raise OfflineClosedError('OFFLINE_DISABLED_BUSY_OR_STOPPED')
            if type(reply) is not MemoryReply or not reply._claim():
                raise OfflineClosedError('OFFLINE_SINGLE_USE_MEMORY_REPLY_REQUIRED')
            token = (object(), threading.get_ident())
            self._active = token
            self._legacy = []
            return token

    def _append_legacy(self, stage, values):
        B.require(stage in {'SAFE_RESPONSE_DIAGNOSTIC', 'SAFE_TRANSPORT_DIAGNOSTIC'}
                  and len(self._legacy) < 2, 'OFFLINE_LEGACY_ROW_BOUND')
        self._legacy.append(dict(stage=stage, **deepcopy(values)))

    def _record_legacy(self, token, stage, values):
        with self._lock:
            B.require(self._owns(token), 'RUN_STOPPED_LATE_RESULT_IGNORED')
            self._append_legacy(stage, values)

    def _append_report(self, report):
        B.require(not self._events, 'OFFLINE_DIAGNOSTIC_ROW_BOUND')
        row = deepcopy(report)
        row['contractStage'] = row.pop('stage', 'UNAVAILABLE')
        row['stage'] = 'USAGE_CONTRACT_DIAGNOSTIC_OFFLINE_V1'
        self._events.append(row)

    def _fail(self, token, report=None):
        with self._lock:
            if not self._owns(token): return False
            # Close before recording: failure or an unconfirmed append never reopens the scope.
            self._stopped = True
            self._active = None
            if report is not None:
                try: self._append_report(report)
                except Exception: pass
            return True

    def receive(self, reply, request, kind='CLASSIFY', *, wait=20, clock=time.monotonic):
        # This is synthetic request metadata, not a captured/validated historical wire.
        B.require(type(request) is dict and set(request) == {'max_output_tokens'}
                  and type(request['max_output_tokens']) is int
                  and 16 <= request['max_output_tokens'] <= 800
                  and type(kind) is str and kind in {'CLASSIFY', 'WEB'}, 'OFFLINE_REQUEST_SCOPE')
        token = self._begin(reply)
        lease = _CallLease(self, token)
        try: observation = D.Observation(enabled=True)
        except Exception: observation = None
        transport = X.OfflineHttpTransport(lambda *args, **kwargs: reply, clock)
        try:
            result = _receive(transport, wait, request, kind, lease, observation, clock)
            with self._lock:
                B.require(self._owns(token), 'RUN_STOPPED_LATE_RESULT_IGNORED')
                self._active = None
            return result
        except Exception:
            # If even legacy reporting failed confirmation, no new report is eligible.
            try: report = observation.report if lease.transport_confirmed else None
            except Exception: report = None
            self._fail(token, report)
            raise


if __name__ == '__main__':
    print('{"status":"DISABLED_MEMORY_ONLY_NO_INPUT","providerCalls":0,"newClaims":0,"newReservations":0}')
