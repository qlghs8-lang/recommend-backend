"""Offline-only bounded transport diagnostics. No paid launcher, keys, retries or remote factory."""
import argparse
from datetime import datetime
import http.client
import json
import math
from pathlib import Path
import ssl
import threading
import time
import external_research_activation as A

V, B, P = A.V, A.B, A.P
ROOT = Path(__file__).resolve().parents[1]
SCOPE = 'EXTERNAL_TRANSPORT_DIAGNOSTICS_OFFLINE_V1'
BASE = 'target/external-transport-diagnostics-preparation-20261202'
OFFLINE = 'target/external-transport-diagnostics-offline-v1'
FILES = ('scripts/external_transport_diagnostics.py', 'scripts/test_external_transport_diagnostics.py',
         'src/test/java/com/example/recommend/chat/config/ExternalTransportDiagnosticsTest.java',
         'docs/AI_EXTERNAL_TRANSPORT_DIAGNOSTICS_2026-12-02.md')
PHASES = {'UNOBSERVED', 'CONNECT', 'REQUEST', 'HEADERS', 'BODY', 'BODY_COMPLETE', 'JSON', 'USAGE'}
ERRORS = {'NONE', 'TIMEOUT', 'TLS', 'OS_IO', 'HTTP_PROTOCOL', 'HTTP_STATUS', 'CONTENT_TYPE',
          'BODY_LIMIT', 'DEADLINE', 'JSON_INVALID', 'USAGE_CONTRACT', 'OTHER'}


class SafeFailure(Exception):
    def __init__(self, code):
        B.require(code in ERRORS and code != 'NONE', 'DIAGNOSTIC_ENUM')
        self.code = code
        super().__init__(code)


def error_code(error):
    # Never inspect/format exception text, args, URL, headers, response or traceback.
    if type(error) is SafeFailure: return error.code
    if isinstance(error, TimeoutError): return 'TIMEOUT'
    if isinstance(error, ssl.SSLError): return 'TLS'
    if isinstance(error, http.client.HTTPException): return 'HTTP_PROTOCOL'
    if isinstance(error, OSError): return 'OS_IO'
    return 'OTHER'


class Probe:
    """One call, sealed on the caller thread. Workers cannot journal or change sealed results."""
    def __init__(self, timeout, clock=time.monotonic):
        B.require(type(timeout) in (int, float) and math.isfinite(timeout) and 0 < timeout <= 20,
                  'DIAGNOSTIC_TIMEOUT_BOUND')
        self.timeout = timeout; self.clock = clock; self.start = clock()
        self.phase = 'UNOBSERVED'; self.status = None; self.lock = threading.Lock(); self.sealed = None

    def observe(self, phase, status=None):
        B.require(phase in PHASES and (status is None or type(status) is int and 100 <= status <= 599),
                  'DIAGNOSTIC_OBSERVATION')
        with self.lock:
            if self.sealed is None:
                self.phase = phase
                if status is not None: self.status = status

    def seal(self, error=None):
        with self.lock:
            if self.sealed is None:
                end = self.clock()
                valid = (type(self.start) in (int, float) and type(end) in (int, float)
                         and math.isfinite(self.start) and math.isfinite(end) and end >= self.start)
                delta = end - self.start if valid else None
                valid = valid and math.isfinite(delta)
                elapsed = int(min(20, delta) * 1000) if valid else None
                self.sealed = dict(diagnosticVersion=1, outcome='FAILED' if error else 'RETURNED',
                    error=error_code(error) if error else 'NONE', phase=self.phase, httpStatus=self.status,
                    elapsedMs=elapsed, remainingMs=max(0, int(self.timeout * 1000) - elapsed) if valid else None,
                    budgetMs=int(self.timeout * 1000), clockStatus='VALID' if valid else 'INVALID')
            return dict(self.sealed)


class OfflineHttpTransport:
    """SDK HTTP rehearsal with a mandatory injected connection factory; never selects real TLS itself.

    The offline CLI only supplies in-memory connections. This is not connected to the paid runner.
    No credential/header input is accepted. A future live adapter requires separate review.
    """
    def __init__(self, connection_factory, clock=time.monotonic):
        self.factory = connection_factory; self.clock = clock

    def request_observed(self, kind, path, body, timeout, probe):
        B.require(kind == 'SDK' and path == '/v1/responses' and type(body) is bytes, 'OFFLINE_HTTP_SCOPE')
        connection = None; start = self.clock(); cap = 4 * 1024 * 1024
        try:
            probe.observe('CONNECT')
            connection = self.factory('api.openai.com', timeout=timeout)
            connection.connect()
            probe.observe('REQUEST')
            connection.request('POST', path, body, {'Accept': 'application/json', 'Content-Type': 'application/json'})
            probe.observe('HEADERS'); response = connection.getresponse()
            status = response.status
            B.require(type(status) is int and 100 <= status <= 599, 'DIAGNOSTIC_STATUS_BOUND')
            probe.observe('HEADERS', status)
            if status != 200: raise SafeFailure('HTTP_STATUS')
            if not response.getheader('Content-Type', '').lower().startswith('application/json'):
                raise SafeFailure('CONTENT_TYPE')
            probe.observe('BODY'); chunks = []; size = 0
            while True:
                remaining = timeout - (self.clock() - start)
                if not math.isfinite(remaining) or not 0 < remaining <= timeout: raise SafeFailure('DEADLINE')
                if connection.sock: connection.sock.settimeout(remaining)
                part = response.read1(min(8192, cap - size + 1))
                if not part: break
                size += len(part)
                if size > cap: raise SafeFailure('BODY_LIMIT')
                chunks.append(part)
            if not 0 <= self.clock() - start < timeout: raise SafeFailure('DEADLINE')
            probe.observe('BODY_COMPLETE'); return b''.join(chunks)
        finally:
            if connection is not None:
                # A cleanup error must neither replace the original error nor leak its message.
                try: connection.close()
                except Exception: pass


class ObservedTransport:
    def __init__(self, transport, probe): self.transport = transport; self.probe = probe
    def request(self, kind, path, body, timeout):
        observed = getattr(self.transport, 'request_observed', None)
        if observed is not None: return observed(kind, path, body, timeout, self.probe)
        # Opaque injected transports do not prove HTTP phases/status; leave UNOBSERVED/null.
        return self.transport.request(kind, path, body, timeout)


def receive(transport, raw, wait, request, kind, lease, clock=time.monotonic):
    """Runs inside the unchanged durable dispatch. Only this caller thread appends diagnostics."""
    probe = Probe(wait, clock)
    try:
        body = B.bounded(ObservedTransport(transport, probe), 'SDK', '/v1/responses', raw, wait)
        probe.observe('JSON')
        try: decoded = B.decode(body)
        except Exception: raise SafeFailure('JSON_INVALID') from None
        probe.observe('USAGE')
        try:
            # Same safe usage projection and frozen validation as V3, without body/error text.
            safe = {k: v for k, v in decoded.get('usage', {}).items()
                    if k in {'input_tokens', 'output_tokens', 'total_tokens'}
                    and type(v) is int and 0 <= v <= 2_000_000_000}
            billed = decoded.get('tool_usage', {}).get('web_search', {}).get('num_requests')
            if type(billed) is int and 0 <= billed <= 2_000_000_000: safe['reportedBillableSearches'] = billed
            with lease.mutex:
                B.require(not lease.stopped, 'RUN_STOPPED_LATE_RESULT_IGNORED')
                lease.event('SAFE_RESPONSE_DIAGNOSTIC', safe)
            usage = B.usage(decoded, kind)
            B.require(usage['outputTokens'] <= request['max_output_tokens'], 'REQUEST_OUTPUT_LIMIT')
        except Exception: raise SafeFailure('USAGE_CONTRACT') from None
    except Exception as error:
        report = probe.seal(error)
        with lease.mutex:
            if not lease.stopped: lease.event('SAFE_TRANSPORT_DIAGNOSTIC', report)
        # Frozen Lease emits REMOTE_OUTCOME_UNKNOWN, retains reservation and blocks subsequent dispatch.
        raise SafeFailure(report['error']) from None
    report = probe.seal()
    with lease.mutex:
        B.require(not lease.stopped, 'RUN_STOPPED_LATE_RESULT_IGNORED')
        lease.event('SAFE_TRANSPORT_DIAGNOSTIC', report)
    return body, decoded, usage


class Session(V.Session):
    """Offline sibling only. Request validation, permit/limits, classifier and source contract unchanged."""
    def sdk(self, raw):
        with self.mutex:
            self.allowance(); s = self.lease.current
            request, kind = B.wire_request(raw, s, self.lease.output)
            B.require(datetime.now(B.timezone(B.timedelta(hours=9))).date() == self.evaluation_date, 'EVALUATION_DATE_CHANGED')
            B.require((kind == 'WEB') == (len(self.lease.turn_kinds) == 1 and s['purpose'] is not None), 'SDK_KIND_DRIFT')
            wait = self.allowance(5 if kind == 'WEB' else 0)
            permit = self.lease.reserve(kind); box = {}
            def send():
                body, decoded, usage = receive(self.transport, raw, wait, request, kind, self.lease)
                box.update(body=body, decoded=decoded); return usage
            self.lease.dispatch(permit, send)
            if kind == 'CLASSIFY':
                room = self.rooms[s['room']]
                try: V.classifier(box['decoded'], s, self.attested, self.account_ids[0], room, self.latest.get(room))
                except V.ContractError as error:
                    self.lease.event('CLASSIFIER_CONTRACT_DIAGNOSTIC', error.report)
                    self.stop('CLASSIFICATION_MISMATCH')
            if self.advance: self.advance(11)
            return box['body']


class SyntheticTransport(V.SyntheticTransport):
    def __init__(self, fail_web=False): super().__init__(); self.fail_web = fail_web
    def request(self, kind, path, body, timeout):
        if self.fail_web and kind == 'SDK' and self.session.lease.current['id'] == 'A3' and 'tools' in B.decode(body):
            raise TimeoutError('private synthetic exception canary')
        return super().request(kind, path, body, timeout)


def evidence():
    # Historical pins only: no freshness claim, refresh, ledger writes or secret lookup.
    folder = A.R.CANONICAL / 'target/external-research-authorized-v3-20261202'
    pins = {}
    for manifest, base in (('stopped-run-sha256.json', V.PAID), ('registry-sha256.json', V.REGISTRY),
                           ('readonly-sha256.json', A.FRESH), ('paid-before.json', 'target/external-integration-authorized-v1')):
        for rel, expected in A.read(folder / manifest).items():
            path = A.R.CANONICAL / base / rel
            B.require(P.sha(path) == expected, 'HISTORICAL_EVIDENCE_DRIFT')
            pins[path.as_posix()] = expected
    return pins


def snapshot(root=ROOT):
    A.check(root)
    data = dict(scope=SCOPE, status='OFFLINE_ONLY_NOT_LIVE_READY', paidExecutionApproved=False, liveReady=False,
                activationManifestSha256=P.sha(root / A.BASE / 'prepared-v1.json'), historicalEvidenceSha256=evidence(),
                sourceSha256={r: P.sha(root / r) for r in FILES})
    classes = list((root / 'target/test-classes/com/example/recommend/chat/config').glob('ExternalTransportDiagnosticsTest*.class'))
    B.require(any(p.name == 'ExternalTransportDiagnosticsTest.class' for p in classes), 'COMPILED_OFFLINE_TEST_REQUIRED')
    data['bytecodeSha256'] = {p.relative_to(root).as_posix(): P.sha(p) for p in classes}
    return data


def check(root=ROOT): B.require(A.read(root / BASE / 'prepared-v1.json') == snapshot(root), 'DIAGNOSTIC_DRIFT_NO_REPIN')


def offline_bridge(folder, fail_web=False):
    base = ROOT / OFFLINE
    B.require(base.resolve() == base and folder.resolve().parent == base and len(folder.name) == 32
              and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_OFFLINE_FOLDER_REQUIRED')
    binding = snapshot()
    if (ROOT / BASE / 'prepared-v1.json').exists(): check()
    clock = [0.0]; lease = V.Lease(folder, V.scenarios(), lambda: clock[0])
    B.ledger.durable(folder / 'offline-binding.json', binding)
    transport = SyntheticTransport(fail_web)
    session = Session(lease, lease.scenarios, transport, advance=lambda n: clock.__setitem__(0, clock[0] + n))
    transport.session = session
    session.hello_hook = lambda: B.require(snapshot() == binding, 'DIAGNOSTIC_INPUTS_CHANGED')
    server = B.server(session)
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try: server.serve_forever()
    finally: server.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--prepare', action='store_true'); group.add_argument('--check', action='store_true')
    group.add_argument('--offline-bridge', type=Path); group.add_argument('--live', action='store_true')
    group.add_argument('--approved-entry', type=Path)
    parser.add_argument('--synthetic-a3-web-failure', action='store_true')
    args = parser.parse_args(argv)
    try:
        B.require(not args.live and args.approved_entry is None, 'OFFLINE_ONLY_NO_CLAIM_NO_KEYS')
        B.require(not args.synthetic_a3_web_failure or args.offline_bridge is not None, 'SYNTHETIC_SWITCH_OFFLINE_ONLY')
        if args.offline_bridge: offline_bridge(args.offline_bridge, args.synthetic_a3_web_failure); return 0
        if args.prepare:
            data = snapshot(); path = ROOT / BASE / 'prepared-v1.json'
            if path.exists(): B.require(A.read(path) == data, 'DIAGNOSTIC_DRIFT_NO_REPIN')
            else: A.write(path, data)
        elif args.check: check()
        print(json.dumps(dict(status='OFFLINE_ONLY_NO_PAID_ENTRY', actualProviderCalls=0, newPaidClaims=0)))
        return 0
    except (P.PreparationError, OSError, ValueError, KeyError, TypeError):
        print('{"status":"OFFLINE_DIAGNOSTIC_BLOCKED_DETAILS_WITHHELD","actualProviderCalls":0,"newPaidClaims":0}')
        return 2


if __name__ == '__main__': raise SystemExit(main())
