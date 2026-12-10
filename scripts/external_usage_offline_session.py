"""Default-inert synthetic Session/journal integration. No approval or paid entry."""
import argparse
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import threading
import time
import uuid
import sys

import external_research_followup_v5 as V
import external_usage_offline_boundary as M

B, D = M.B, M.D
ROOT = Path(__file__).resolve().parents[1]
SCOPE = 'EXTERNAL_USAGE_SESSION_OFFLINE_V1'
WIRE_PROTOCOL = V.SCOPE
OFFLINE = 'target/external-usage-session-offline-v1'
FAULTS = ('NONE', 'INCOMPLETE', 'NULL_USAGE', 'BAD_TOTAL', 'A4_UNSUPPORTED')
SCENARIOS = ('A1', 'A3', 'A4', 'A2', 'A5', 'B1', 'B3', 'B2', 'B4', 'C1', 'D1')
EVENT = 'USAGE_CONTRACT_DIAGNOSTIC_OFFLINE_V1'


def folder_check(folder):
    base = ROOT / OFFLINE
    B.require(type(folder) is Path or isinstance(folder, Path), 'SYNTHETIC_FOLDER_REQUIRED')
    B.require(base == base.resolve() and folder == folder.resolve() and folder.parent == base
              and len(folder.name) == 32 and all(c in '0123456789abcdef' for c in folder.name),
              'EXCLUSIVE_USAGE_SYNTHETIC_FOLDER_REQUIRED')


class Lease(V.Lease):
    """Frozen durable permit/dispatch/total checks, isolated synthetic directory and scope."""
    def __init__(self, folder, clock=time.monotonic):
        folder_check(folder)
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
            raise B.P.PreparationError('USAGE_SYNTHETIC_FOLDER_CONSUMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        B.ledger.CanonicalLease.event(self, stage, dict(values, protocolScope=SCOPE, syntheticOnly=True))


class _Source(V.Offline._SyntheticSource):
    def __init__(self, fault, scenario):
        super().__init__('A4_UNSUPPORTED' if fault == 'A4_UNSUPPORTED' else 'NONE')
        self.usage_fault = fault; self.scenario = scenario

    def request(self, kind, path, body, timeout):
        result = super().request(kind, path, body, timeout)
        if kind == 'SDK' and self.session.lease.current['id'] == self.scenario and 'tools' not in B.decode(body):
            value = B.decode(result)
            if self.usage_fault == 'INCOMPLETE':
                value.update(status='incomplete', incomplete_details={'reason': 'max_output_tokens'})
                value['usage']['output_tokens'] = B.decode(body)['max_output_tokens']
                value['usage']['total_tokens'] = value['usage']['input_tokens'] + value['usage']['output_tokens']
            elif self.usage_fault == 'NULL_USAGE': value['usage'] = None
            elif self.usage_fault == 'BAD_TOTAL': value['usage']['total_tokens'] += 1
            return json.dumps(value).encode()
        return result


class SyntheticTransport:
    """Closed factory: only existing synthetic HTTP connection and synthetic bearer."""
    def __init__(self, fault='NONE', scenario='A1'):
        B.require(fault in FAULTS and scenario in SCENARIOS, 'USAGE_SYNTHETIC_FAULT_ENUM')
        self.source = _Source(fault, scenario)
        self._http = V.HttpTransport(lambda *args, **kwargs: V.SyntheticConnection(self.source, False),
                                     'synthetic-v5-only', self.source)

    def request(self, *args): return self._http.request(*args)
    def request_observed(self, *args): return self._http.request_observed(*args)

    @property
    def clock(self): return self._http.clock

    @clock.setter
    def clock(self, value): self._http.clock = value


class _WireTransport:
    """Restores this validated synthetic SDK wire inside the memory receive worker."""
    def __init__(self, transport, raw): self.transport = transport; self.raw = raw

    def request_observed(self, kind, path, body, timeout, probe):
        B.require(body == b'{}', 'USAGE_MEMORY_SEAM_WIRE')
        return self.transport.request_observed(kind, path, self.raw, timeout, probe)


class _JournalCall:
    def __init__(self, lease):
        self.lease = lease; self.mutex = lease.mutex; self.owner_thread = threading.get_ident()
        self.transport_confirmed = False; self.sealed = False

    @property
    def stopped(self): return self.lease.stopped or self.sealed or threading.get_ident() != self.owner_thread

    def event(self, stage, values):
        B.require(not self.stopped, 'USAGE_SYNTHETIC_LATE_RESULT')
        self.lease.event(stage, values)
        if stage == 'SAFE_TRANSPORT_DIAGNOSTIC': self.transport_confirmed = True

    def reject(self, observation):
        with self.mutex:
            if self.stopped: return
            self.sealed = True
            if not self.transport_confirmed: return
            try: report = observation.report if observation is not None else None
            except Exception: report = None
            if report is None or self.lease.stopped: return
            row = dict(report)
            row['contractStage'] = row.pop('stage', 'UNAVAILABLE')
            try: self.lease.event(EVENT, row)
            except Exception:
                # Frozen durable writer closes the lease even if append occurred but confirmation failed.
                self.lease.stopped = True


def receive(transport, raw, wait, request, kind, lease, clock):
    B.require(type(transport) is SyntheticTransport and type(lease) is Lease and lease.synthetic,
              'USAGE_OFFLINE_RECEIVE_ONLY')
    call = _JournalCall(lease)
    try: observation = D.Observation(enabled=True)
    except Exception: observation = None
    try:
        return M._receive(_WireTransport(transport, raw), wait, request, kind, call, observation, clock)
    except Exception:
        call.reject(observation)
        raise
    finally: call.sealed = True


class Session(V.Session):
    def __init__(self, lease, transport, *, enabled=False, advance=None, turn_clock=time.monotonic):
        B.require(enabled is True and type(lease) is Lease and type(transport) is SyntheticTransport,
                  'USAGE_SYNTHETIC_SESSION_DISABLED')
        super().__init__(lease, lease.scenarios, transport, 'OFFLINE', advance=advance, turn_clock=turn_clock)
        transport.source.session = self
        lease.event('BOUND_USAGE_OFFLINE_SESSION', dict(scope=SCOPE, wireProtocol=WIRE_PROTOCOL, mode='OFFLINE'))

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


def create_session(folder, *, enabled=False, fault='NONE', scenario='A1', clock=time.monotonic, advance=None):
    B.require(enabled is True and fault in FAULTS and scenario in SCENARIOS, 'USAGE_SYNTHETIC_SESSION_DISABLED')
    lease = Lease(folder, clock)
    return Session(lease, SyntheticTransport(fault, scenario), enabled=True, advance=advance)


def offline_bridge(folder, fault='NONE', scenario='A1'):
    def deny_external(event, args):
        if event.startswith('winreg.') or event in ('subprocess.Popen', 'os.system'):
            raise RuntimeError('USAGE_OFFLINE_EXTERNAL_ACCESS_FORBIDDEN')
        if event in ('socket.connect', 'socket.bind'):
            address = args[1]
            if not isinstance(address, tuple) or address[0] not in ('127.0.0.1', '::1'):
                raise RuntimeError('USAGE_OFFLINE_LOOPBACK_ONLY')
        if event == 'socket.getaddrinfo' and args[0] not in ('127.0.0.1', '::1', 'localhost'):
            raise RuntimeError('USAGE_OFFLINE_LOOPBACK_ONLY')
    sys.addaudithook(deny_external)
    clock = [0.0]
    session = create_session(folder, enabled=True, fault=fault, scenario=scenario,
        clock=lambda: clock[0], advance=lambda n: clock.__setitem__(0, clock[0] + n))
    B.ledger.durable(folder / 'offline-binding.json', dict(scope=SCOPE, wireProtocol=WIRE_PROTOCOL,
        mode='OFFLINE', syntheticOnly=True, paidExecutionApproved=False, liveReady=False, fault=fault, scenario=scenario))
    server = B.server(session)
    # Ephemeral synthetic loopback capability goes only to the owning driver, never the journal.
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try: server.serve_forever()
    finally: server.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline-bridge', type=Path)
    parser.add_argument('--synthetic-fault', choices=FAULTS, default='NONE')
    parser.add_argument('--scenario', choices=SCENARIOS, default='A1')
    args = parser.parse_args(argv)
    try:
        B.require(args.offline_bridge is not None or args.synthetic_fault == 'NONE' and args.scenario == 'A1',
                  'EXPLICIT_USAGE_OFFLINE_ENTRY_REQUIRED')
        if args.offline_bridge: offline_bridge(args.offline_bridge, args.synthetic_fault, args.scenario)
        else: print('{"status":"USAGE_SYNTHETIC_SESSION_DISABLED","providerCalls":0,"newActualClaims":0}')
        return 0
    except (B.P.PreparationError, OSError, ValueError, KeyError, TypeError):
        print('{"status":"USAGE_SYNTHETIC_SESSION_BLOCKED_DETAILS_WITHHELD"}'); return 2


if __name__ == '__main__': raise SystemExit(main())
