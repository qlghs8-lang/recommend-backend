"""Default-disabled V6 synthetic successor and local preparation. Actual entry is denied."""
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
import external_research_usage_v6_completion as C

B, X = V.B, V.X
ROOT, SCOPE, OFFLINE = C.ROOT, C.SCOPE, C.OFFLINE
SCENARIOS, FAULTS = O.SCENARIOS, O.FAULTS
EVENT = 'USAGE_CONTRACT_DIAGNOSTIC_V1'


class Lease(V.Lease):
    """Frozen permits/dispatch/totals; a distinct V6 synthetic identity and directory."""
    def __init__(self, folder, clock=time.monotonic):
        C.synthetic_folder(folder)
        self.directory = folder; self.scenarios = V.V.scenarios(ROOT); self.clock = clock; self.started = clock()
        self.owner = uuid.uuid4().hex; self.mutex = threading.RLock(); self.sequence = 0; self.head = '0' * 64
        self.index = 0; self.current = None; self.turn_kinds = []; self.output = 0; self.pending = None; self.sent = set()
        self.stopped = False; self.reserved = Decimal('0'); self.window = []; self.calls = {'CLASSIFY': 0, 'WEB': 0}
        self.synthetic = True
        try:
            folder.mkdir(parents=True, exist_ok=False)
            B.ledger.durable(folder / 'run.lock', dict(owner=self.owner, scope=SCOPE,
                syntheticOnly=True, state='SYNTHETIC_NO_PAID_CLAIM'))
            self.event('CLAIMED', {})
        except (OSError, ValueError):
            self.stopped = True
            raise B.P.PreparationError('V6_RUN_CONSUMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        B.ledger.CanonicalLease.event(self, stage, dict(values, protocolScope=SCOPE, syntheticOnly=True))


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
    B.require(type(lease) is Lease and lease.synthetic and type(transport) is SyntheticTransport,
              'V6_SYNTHETIC_BOUND_TRANSPORT_REQUIRED')
    B.require(type(raw) is bytes and B.decode(raw) == request, 'V6_VALIDATED_WIRE_IDENTITY')
    call = _JournalCall(lease)
    try: observation = D.Observation(enabled=True)
    except Exception: observation = None
    try: return _receive(transport, raw, wait, request, kind, call, observation, clock)
    except Exception:
        call.reject(observation); raise
    finally: call.sealed = True


class Session(V.Session):
    def __init__(self, lease, transport, *, enabled=False, mode='OFFLINE', advance=None, turn_clock=time.monotonic):
        B.require(enabled is True and type(lease) is Lease and lease.synthetic
                  and type(transport) is SyntheticTransport and mode in {'OFFLINE', 'APPROVED'}, 'V6_SYNTHETIC_DISABLED')
        # Own initialization; fake APPROVED uses the same SDK body but cannot receive real credentials/factory.
        self.lease = lease; self.scenarios = lease.scenarios; self.transport = transport; self.mode = mode
        self.account_ids = [1, 2]; self.advance = advance; self.turn_clock = turn_clock
        self.secret = B.secrets.token_hex(32); self.mutex = threading.RLock(); self.rooms = {}; self.saved = False
        self.evaluation_date = datetime.now(B.timezone(B.timedelta(hours=9))).date()
        self.tmdb = self.official = self.turn_tmdb = self.turn_official = 0
        self.candidates = set(); self.urls = set(); self.source_urls = set(); self.latest = {}; self.attested = None
        transport.source.session = self
        lease.event('BOUND_V6_PROTOCOL', dict(scope=SCOPE, mode=mode))

    def control(self, path, data):
        result = super().control(path, data)
        if path == '/hello': result.update(scope=SCOPE, syntheticOnly=True)
        return result

    def sdk(self, raw):
        with self.mutex:
            B.require(not self.lease.stopped, 'V5_STOPPED_NO_APPEND')
            self.allowance(); s = self.lease.current
            request, kind = B.wire_request(raw, s, self.lease.output)
            B.require(datetime.now(B.timezone(B.timedelta(hours=9))).date() == self.evaluation_date, 'EVALUATION_DATE_CHANGED')
            B.require((kind == 'WEB') == (len(self.lease.turn_kinds) == 1 and s['purpose'] is not None), 'SDK_KIND_DRIFT')
            if hasattr(self, 'dispatch_hook'): self.dispatch_hook()
            reserve = 5 if kind == 'WEB' else 0
            self.allowance(reserve); permit = self.lease.reserve(kind); box = {}
            def send():
                # Recompute after reserve and DISPATCHED fsync in the original shared turn.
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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument('--offline-bridge', type=Path)
    action.add_argument('--prepare', action='store_true')
    action.add_argument('--check', action='store_true')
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
        else: print('{"status":"V6_DISABLED","providerCalls":0,"newActualClaims":0}')
        return 0
    except Exception:
        print('{"status":"V6_BLOCKED_DETAILS_WITHHELD"}'); return 2


if __name__ == '__main__': raise SystemExit(main())
