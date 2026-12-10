"""Default-inert V6 common SDK. Operational entry requires new separate approvals; code-only work never invokes it."""
import argparse
from datetime import datetime
from decimal import Decimal
from pathlib import Path
import json
import sys
import threading
import time
import uuid

import external_research_followup_v5 as V
import external_usage_contract_diagnostics as D
import external_usage_offline_session as O
import external_research_usage_v6_gate as G
import external_research_usage_v6_operational as C
import external_research_usage_v6_activation as A

B, X = V.B, V.X
ROOT, SCOPE, OFFLINE = C.ROOT, C.SCOPE, C.OFFLINE
SCENARIOS, FAULTS = O.SCENARIOS, O.FAULTS
EVENT = 'USAGE_CONTRACT_DIAGNOSTIC_V1'


class Lease(V.Lease):
    """Frozen permits/dispatch/totals; a distinct V6 synthetic identity and directory."""
    def __init__(self, folder, clock=time.monotonic, *, grant=None):
        if grant is None: C.synthetic_folder(folder)
        else:
            B.require(type(grant) is A.Grant and folder == grant.engine.path('paid'), 'V6_BOUND_CLAIM_PATH')
            if not grant.synthetic: B.require(clock is time.monotonic, 'V6_REAL_CLOCK_REQUIRED')
            grant.validate(before_run=True)
        self.directory = folder; self.scenarios = V.V.scenarios(ROOT); self.clock = clock; self.started = clock()
        self.owner = uuid.uuid4().hex; self.mutex = threading.RLock(); self.sequence = 0; self.head = '0' * 64
        self.index = 0; self.current = None; self.turn_kinds = []; self.output = 0; self.pending = None; self.sent = set()
        self.stopped = False; self.reserved = Decimal('0'); self.window = []; self.calls = {'CLASSIFY': 0, 'WEB': 0}
        self.grant = grant; self.synthetic = True if grant is None else grant.synthetic
        try:
            folder.mkdir(parents=True, exist_ok=False)
            B.ledger.durable(folder / 'run.lock', dict(owner=self.owner, scope=SCOPE,
                syntheticOnly=self.synthetic, state='SYNTHETIC_NO_PAID_CLAIM' if grant is None else 'CLAIMED_NO_REQUESTS'))
            self.event('CLAIMED', {})
            if grant is not None: grant.bind_owner(self.owner)
        except (OSError, ValueError):
            self.stopped = True
            raise B.P.PreparationError('V6_RUN_CONSUMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        B.ledger.CanonicalLease.event(self, stage, dict(values, protocolScope=SCOPE, syntheticOnly=self.synthetic))


    def guard(self, driver=False):
        if self.grant is not None:
            self.grant.validate()
            if driver:
                G._exact(A.read(self.directory/'driver-start.lock'),self.grant.driver_binding())


class ApprovedTransport:
    """Only a fully claimed real Grant can access private values. No injected factory."""
    def __init__(self, grant):
        B.require(type(grant) is A.Grant and not grant.synthetic, 'V6_REAL_GRANT_REQUIRED')
        grant.validate()
        self.grant = grant
        self._values = V.load_private(C.ROOT)
        grant.validate()
        self._http = V.HttpTransport(V.tls_factory, self._values['OPENAI_API_KEY'],
            B.RemoteTransport('', self._values['APP_TMDB_READACCESSTOKEN']))
        self.session = None

    def request_observed(self, *args): return self._http.request_observed(*args)

    def request(self, kind, path, body, timeout):
        self.grant.validate()
        G._exact(A.read(self.grant.engine.path('paid')/'driver-start.lock'),self.grant.driver_binding())
        B.require(self.session is not None, 'V6_BOUND_PUBLIC_SESSION')
        # Pure remaining-time check in the worker; no worker journal writes or fresh budget.
        left = V.seconds_left(time.monotonic, self.session.turn_started, self.session.turn_started + 20) - 5
        B.require(left > 0, 'DRIVER_DEADLINE')
        return self._http.request(kind, path, body, min(timeout, left))


class SyntheticTransport:
    """Closed memory source; fake APPROVED is always explicitly synthetic."""
    def __init__(self, fault='NONE', scenario='A1'):
        B.require(fault in FAULTS and scenario in SCENARIOS, 'V6_SYNTHETIC_ENUM')
        self.source = O._Source(fault, scenario)
        self._http = V.HttpTransport(lambda *a, **k: V.SyntheticConnection(self.source, False),
                                     'synthetic-v5-only', self.source)
    def request(self, *args): return self._http.request(*args)
    def request_observed(self, *args): return self._http.request_observed(*args)
    @property
    def clock(self): return self._http.clock
    @clock.setter
    def clock(self, value): self._http.clock = value


def _receive(transport, raw, wait, request, kind, lease, observation, clock):
    """Frozen receive ordering, original validated bytes, one frozen usage invocation."""
    probe = X.Probe(wait, clock)
    try:
        body = B.bounded(X.ObservedTransport(transport, probe), 'SDK', '/v1/responses', raw, wait)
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
            # Metadata from this exact validated raw wire; raw bytes are never diagnostic fields.
            usage = D.validate(decoded, kind, request, observation=observation, request_origin='CAPTURED_WIRE')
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


class _JournalCall(O._JournalCall):
    def reject(self, observation):
        with self.mutex:
            if self.stopped: return
            self.sealed = True
            if not self.transport_confirmed: return
            try: report = observation.report if observation is not None else None
            except Exception: report = None
            if report is None or self.lease.stopped: return
            row = dict(report); row['contractStage'] = row.pop('stage', 'UNAVAILABLE')
            try: self.lease.event(EVENT, row)
            except Exception: self.lease.stopped = True


def receive(transport, raw, wait, request, kind, lease, clock):
    B.require(type(lease) is Lease and (lease.synthetic and type(transport) is SyntheticTransport or
              not lease.synthetic and type(transport) is ApprovedTransport and transport.grant is lease.grant),
              'V6_SYNTHETIC_BOUND_TRANSPORT_REQUIRED')
    B.require(type(raw) is bytes and B.decode(raw) == request, 'V6_VALIDATED_WIRE_IDENTITY')
    with lease.mutex:
        B.require(not lease.stopped and lease.pending is not None and lease.pending.owner == lease.owner
                  and lease.pending.sequence in lease.sent, 'V6_DISPATCHED_CALL_REQUIRED')
    call = _JournalCall(lease)
    try: observation = D.Observation(enabled=True)
    except Exception: observation = None
    try: return _receive(transport, raw, wait, request, kind, call, observation, clock)
    except Exception:
        call.reject(observation); raise
    finally: call.sealed = True


class Session(V.Session):
    def __init__(self, lease, transport, *, enabled=False, mode='OFFLINE', advance=None, turn_clock=time.monotonic):
        B.require(enabled is True and type(lease) is Lease and mode in {'OFFLINE', 'APPROVED'}, 'V6_SESSION_DISABLED')
        B.require(lease.synthetic and type(transport) is SyntheticTransport or
                  not lease.synthetic and mode == 'APPROVED' and type(transport) is ApprovedTransport
                  and transport.grant is lease.grant, 'V6_MODE_TRANSPORT_CLAIM')
        if not lease.synthetic:
            B.require(turn_clock is time.monotonic and advance is None, 'V6_REAL_DEADLINE_REQUIRED')
            lease.guard()
        # One shared body; exact transport type and claim provenance bind each mode.
        self.lease = lease; self.scenarios = lease.scenarios; self.transport = transport; self.mode = mode
        self.account_ids = [1, 2] if lease.synthetic else [16, 17]; self.advance = advance; self.turn_clock = turn_clock
        self.secret = B.secrets.token_hex(32); self.mutex = threading.RLock(); self.rooms = {}; self.saved = False
        self.evaluation_date = datetime.now(B.timezone(B.timedelta(hours=9))).date()
        self.tmdb = self.official = self.turn_tmdb = self.turn_official = 0
        self.candidates = set(); self.urls = set(); self.source_urls = set(); self.latest = {}; self.attested = None
        if lease.synthetic: transport.source.session = self
        else: transport.session = self
        lease.event('BOUND_V6_PROTOCOL', dict(scope=SCOPE, mode=mode))

    def control(self, path, data):
        self.lease.guard(driver=True)
        result = super().control(path, data)
        if path == '/hello':
            result.update(scope=SCOPE, syntheticOnly=self.lease.synthetic)
            if self.lease.grant is not None:
                result.update(launchId=self.lease.grant.binding['launchId'],
                    approvalSha256=self.lease.grant.binding['approvalSha256'], owner=self.lease.owner)
        return result

    def sdk(self, raw):
        with self.mutex:
            B.require(not self.lease.stopped, 'V5_STOPPED_NO_APPEND')
            self.allowance(); s = self.lease.current
            request, kind = B.wire_request(raw, s, self.lease.output)
            B.require(datetime.now(B.timezone(B.timedelta(hours=9))).date() == self.evaluation_date, 'EVALUATION_DATE_CHANGED')
            B.require((kind == 'WEB') == (len(self.lease.turn_kinds) == 1 and s['purpose'] is not None), 'SDK_KIND_DRIFT')
            self.lease.guard(driver=True)
            if hasattr(self, 'dispatch_hook'): self.dispatch_hook()
            reserve = 5 if kind == 'WEB' else 0
            self.allowance(reserve); permit = self.lease.reserve(kind); box = {}
            def send():
                # Recompute after reserve and DISPATCHED fsync in the original shared turn.
                self.lease.guard(driver=True)
                wait = self.allowance(reserve)
                body, decoded, usage = receive(self.transport, raw, wait, request, kind, self.lease, self.turn_clock)
                box.update(body=body, decoded=decoded); return usage
            self.lease.dispatch(permit, send)
            if kind == 'CLASSIFY':
                with self.lease.mutex:
                    B.require(not self.lease.stopped, 'V5_STOPPED_NO_APPEND')
                    room = self.rooms[s['room']]
                    report = V.F.diagnose(box['decoded'], s, self.attested, self.account_ids[0], room, self.latest.get(room))
                    if report['decision'] == 'REJECTED':
                        self.lease.event('FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2', report)
                        self.stop('CLASSIFICATION_MISMATCH')
            if self.advance: self.advance(11)
            return box['body']


def create_session(folder, *, enabled=False, fault='NONE', scenario='A1', mode='OFFLINE',
                   clock=time.monotonic, advance=None):
    B.require(enabled is True and mode in {'OFFLINE', 'APPROVED'} and fault in FAULTS
              and scenario in SCENARIOS, 'V6_SYNTHETIC_DISABLED')
    return Session(Lease(folder, clock), SyntheticTransport(fault, scenario), enabled=True, mode=mode, advance=advance)


def offline_bridge(folder, fault='NONE', scenario='A1', mode='OFFLINE'):
    def deny(event, args):
        if event.startswith('winreg.') or event in ('subprocess.Popen', 'os.system'):
            raise RuntimeError('V6_SYNTHETIC_EXTERNAL_ACCESS_FORBIDDEN')
        if event in ('socket.connect', 'socket.bind') and (not isinstance(args[1], tuple) or args[1][0] not in ('127.0.0.1', '::1')):
            raise RuntimeError('V6_SYNTHETIC_LOOPBACK_ONLY')
        if event == 'socket.getaddrinfo' and args[0] not in ('127.0.0.1', '::1', 'localhost'):
            raise RuntimeError('V6_SYNTHETIC_LOOPBACK_ONLY')
    sys.addaudithook(deny)
    clock = [0.0]
    session = create_session(folder, enabled=True, fault=fault, scenario=scenario, mode=mode,
        clock=lambda: clock[0], advance=lambda n: clock.__setitem__(0, clock[0] + n))
    B.ledger.durable(folder / 'offline-binding.json', dict(scope=SCOPE, mode=mode, syntheticOnly=True,
        paidExecutionApproved=False, liveReady=False, fault=fault, scenario=scenario))
    server = B.server(session)
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try: server.serve_forever()
    finally: server.server_close()


def approved_entry():
    """Future paid-approved operation. Never called during this code-only task."""
    grant = A.claim(); lease = server = worker = None
    try:
        lease = Lease(grant.engine.path('paid'), grant=grant)
        transport = ApprovedTransport(grant)
        session = Session(lease, transport, enabled=True, mode='APPROVED')
        server = B.server(session); session.port = server.server_port
        worker = threading.Thread(target=server.serve_forever, daemon=True); worker.start()
        A.run_driver('APPROVED_V1', lease.directory / 'driver.log', V.child_environment(session, transport._values))
        B.require(not lease.stopped and lease.index == 11 and lease.current is None and lease.pending is None
                  and lease.calls == {'CLASSIFY':11,'WEB':5} and str(lease.reserved)=='1.37', 'V6_DRIVER_INCOMPLETE')
        return dict(status='COMPLETED_PENDING_HUMAN_REVIEW',actualBilling='UNKNOWN')
    except Exception:
        if lease is not None:
            if not lease.stopped:
                lease.stopped=True; lease.event('DRIVER_STOPPED_REVIEW_REQUIRED',dict(reason='DETAILS_WITHHELD_NO_RESUME'))
            V.write(lease.directory/'stopped.json',dict(status='STOPPED_NO_RESUME',syntheticOnly=False,actualBilling='UNKNOWN'))
        raise B.P.PreparationError('V6_DRIVER_STOPPED_NO_RESUME_DETAILS_WITHHELD') from None
    finally:
        if server: server.shutdown(); server.server_close()
        if worker: worker.join(timeout=5)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--offline-bridge', type=Path)
    action.add_argument('--prepare', action='store_true')
    action.add_argument('--check', action='store_true')
    action.add_argument('--approved', action='store_true')
    action.add_argument('--collect-readonly', action='store_true')
    action.add_argument('--driver-gate', action='store_true')
    action.add_argument('--driver-start', action='store_true')
    action.add_argument('--account-phase', action='store_true')
    parser.add_argument('--synthetic-fault', choices=FAULTS, default='NONE')
    parser.add_argument('--scenario', choices=SCENARIOS, default='A1')
    parser.add_argument('--synthetic-mode', choices=('OFFLINE', 'APPROVED'), default='OFFLINE')
    args = parser.parse_args(argv)
    try:
        B.require(args.offline_bridge is not None or (args.synthetic_fault, args.scenario, args.synthetic_mode)
                  == ('NONE', 'A1', 'OFFLINE'), 'V6_EXPLICIT_SYNTHETIC_ENTRY')
        if args.offline_bridge: offline_bridge(args.offline_bridge, args.synthetic_fault, args.scenario, args.synthetic_mode)
        elif args.prepare: C.prepare(ROOT)
        elif args.check: C.check(ROOT)
        elif args.approved: approved_entry()
        elif args.collect_readonly: A.collect()
        elif args.driver_gate: A.driver_gate()
        elif args.driver_start: A.driver_start()
        elif args.account_phase: A.account_phase()
        else: print('{"status":"V6_DISABLED","providerCalls":0,"newActualClaims":0}')
        return 0
    except Exception:
        print('{"status":"V6_BLOCKED_DETAILS_WITHHELD"}'); return 2


if __name__ == '__main__': raise SystemExit(main())
