"""Default-inert synthetic SDK Session. No real transport, secret lookup or paid entry."""
import argparse
from datetime import datetime
from decimal import Decimal
import json
from pathlib import Path
import threading
import time
import uuid
import followup_classifier_diagnostics as F
import external_research_diagnostic_v4 as V4

ROOT = Path(__file__).resolve().parents[1]
SCOPE = 'FOLLOWUP_CLASSIFIER_SESSION_OFFLINE_V1'
WIRE_PROTOCOL = V4.SCOPE  # Reuse the existing OFFLINE Java broker protocol, not its paid activation.
OFFLINE = 'target/followup-classifier-session-offline-v1'
FAULTS = ('NONE', 'A4_UNSUPPORTED', 'A4_NULL', 'A4_MISSING_FIELD')
INPUTS = ('scripts/followup_classifier_session.py', 'scripts/test_followup_classifier_session.py',
          'src/test/java/com/example/recommend/chat/config/FollowupClassifierSessionTest.java',
          'scripts/followup_classifier_diagnostics.py', 'scripts/test_followup_classifier_diagnostics.py',
          'src/test/java/com/example/recommend/chat/config/FollowupClassifierContextTest.java',
          'src/test/resources/chat/a4-followup-public-context-v1.json')


def folder_check(folder):
    base = ROOT / OFFLINE
    V4.require(base == base.resolve() and folder == folder.resolve() and folder.parent == base
               and len(folder.name) == 32 and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_SYNTHETIC_FOLDER_REQUIRED')


def inputs():
    artifacts = V4.artifacts()
    classes = {}
    for prefix in ('FollowupClassifierSessionTest', 'FollowupClassifierContextTest'):
        found = list((ROOT / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        V4.require(any(p.name == prefix + '.class' for p in found), 'COMPILED_SYNTHETIC_DRIVER_REQUIRED')
        classes.update({p.relative_to(ROOT).as_posix(): V4.P.sha(p) for p in found})
    return dict(frozenArtifacts=artifacts, sourceSha256={rel: V4.P.sha(ROOT / rel) for rel in INPUTS}, bytecodeSha256=classes)


class Lease(V4.Lease):
    def __init__(self, folder, clock=time.monotonic):
        folder_check(folder)
        self.directory = folder; self.scenarios = V4.V.scenarios(ROOT); self.clock = clock; self.started = clock()
        self.owner = uuid.uuid4().hex; self.mutex = threading.RLock(); self.sequence = 0; self.head = '0' * 64
        self.index = 0; self.current = None; self.turn_kinds = []; self.output = 0; self.pending = None; self.sent = set()
        self.stopped = False; self.reserved = Decimal('0'); self.window = []; self.calls = {'CLASSIFY': 0, 'WEB': 0}
        try:
            folder.mkdir(parents=True, exist_ok=False)
            V4.B.ledger.durable(folder / 'run.lock', dict(owner=self.owner, scope=SCOPE, syntheticOnly=True, state='SYNTHETIC_NO_PAID_CLAIM'))
            self.event('CLAIMED', {})
        except (OSError, ValueError):
            self.stopped = True; raise V4.P.PreparationError('SYNTHETIC_FOLDER_CONSUMED_OR_UNWRITABLE') from None

    def event(self, stage, values):
        V4.B.ledger.CanonicalLease.event(self, stage, dict(values, protocolScope=SCOPE, syntheticOnly=True))


class _SyntheticSource(V4.V.SyntheticTransport):
    def __init__(self, fault): super().__init__(); self.fault = fault

    def request(self, kind, path, body, timeout):
        result = super().request(kind, path, body, timeout)
        if kind == 'SDK' and self.session.lease.current['id'] == 'A4' and 'tools' not in V4.B.decode(body) and self.fault != 'NONE':
            value = V4.B.decode(result)
            plan = V4.B.decode(value['output'][-1]['content'][0]['text'])
            if self.fault == 'A4_UNSUPPORTED': plan['composition']['requests'][0] = dict(route='UNSUPPORTED')
            elif self.fault == 'A4_NULL': plan['composition']['requests'][0] = None
            else: plan['composition']['requests'][0].pop('media')
            value['output'][-1]['content'][0]['text'] = json.dumps(plan)
            return json.dumps(value).encode()
        return result


class SyntheticTransport:
    """Closed in-memory connection factory; no host/auth/factory injection in this entry."""
    def __init__(self, fault='NONE'):
        V4.require(fault in FAULTS, 'SYNTHETIC_FAULT_ENUM_REQUIRED')
        self.source = _SyntheticSource(fault)
        self._http = V4.HttpTransport(lambda *args, **kwargs: V4.SyntheticConnection(self.source, False),
                                     'synthetic-v4-only', self.source)

    def request(self, *args): return self._http.request(*args)
    def request_observed(self, *args): return self._http.request_observed(*args)


class Session(V4.Session):
    def __init__(self, lease, transport, mode='OFFLINE', advance=None, turn_clock=time.monotonic):
        V4.require(mode == 'OFFLINE' and type(lease) is Lease and type(transport) is SyntheticTransport, 'SYNTHETIC_SESSION_ONLY')
        super().__init__(lease, lease.scenarios, transport, 'OFFLINE', advance=advance, turn_clock=turn_clock)
        transport.source.session = self
        lease.event('BOUND_FOLLOWUP_OFFLINE_SESSION', dict(scope=SCOPE, wireProtocol=WIRE_PROTOCOL, mode='OFFLINE'))

    def sdk(self, raw):
        with self.mutex:
            # Denied subsequent requests cannot append another stop row.
            V4.require(not self.lease.stopped, 'SYNTHETIC_STOPPED_NO_APPEND')
            self.allowance(); s = self.lease.current
            request, kind = V4.B.wire_request(raw, s, self.lease.output)
            V4.require(datetime.now(V4.B.timezone(V4.B.timedelta(hours=9))).date() == self.evaluation_date, 'EVALUATION_DATE_CHANGED')
            V4.require((kind == 'WEB') == (len(self.lease.turn_kinds) == 1 and s['purpose'] is not None), 'SDK_KIND_DRIFT')
            if hasattr(self, 'dispatch_hook'): self.dispatch_hook()
            reserve = 5 if kind == 'WEB' else 0
            self.allowance(reserve); permit = self.lease.reserve(kind); box = {}
            def send():
                body, decoded, usage = V4.X.receive(self.transport, raw, self.allowance(reserve), request, kind, self.lease, self.turn_clock)
                box.update(body=body, decoded=decoded); return usage
            self.lease.dispatch(permit, send)
            if kind == 'CLASSIFY':
                with self.lease.mutex:
                    V4.require(not self.lease.stopped, 'SYNTHETIC_STOPPED_NO_APPEND')
                    recorder = F.OfflineRecorder(enabled=True)
                    room = self.rooms[s['room']]
                    try: recorder.classify(box['decoded'], s, self.attested, self.account_ids[0], room, self.latest.get(room))
                    except F.frozen.ContractError:
                        # Same first rejection; caller emits only the bounded v2 report after RECEIVED.
                        V4.require(len(recorder.events) == 1, 'SYNTHETIC_DIAGNOSTIC_REQUIRED')
                        self.lease.event('FOLLOWUP_CLASSIFIER_DIAGNOSTIC_V2', recorder.events[0])
                        self.stop('CLASSIFICATION_MISMATCH')
            if self.advance: self.advance(11)
            return box['body']

    def public(self, *args):
        V4.require(not self.lease.stopped, 'SYNTHETIC_STOPPED_NO_APPEND')
        return super().public(*args)


def offline_bridge(folder, fault='NONE'):
    folder_check(folder); V4.require(fault in FAULTS, 'SYNTHETIC_FAULT_ENUM_REQUIRED')
    pinned = inputs()
    binding = dict(scope=SCOPE, wireProtocol=WIRE_PROTOCOL, mode='OFFLINE', syntheticOnly=True,
                   paidExecutionApproved=False, liveReady=False, fault=fault, inputs=pinned)
    clock = [0.0]; lease = Lease(folder, lambda: clock[0]); V4.write(folder / 'offline-binding.json', binding)
    session = Session(lease, SyntheticTransport(fault), advance=lambda n: clock.__setitem__(0, clock[0] + n))
    session.hello_hook = session.dispatch_hook = lambda: V4.require(inputs() == pinned, 'OFFLINE_INPUT_DRIFT')
    server = V4.B.server(session)
    # Ephemeral loopback capability is returned to the owning Java test process only, never saved.
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try: server.serve_forever()
    finally: server.server_close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--offline-bridge', type=Path); parser.add_argument('--synthetic-fault', choices=FAULTS, default='NONE')
    args = parser.parse_args(argv)
    try:
        V4.require(args.offline_bridge is not None or args.synthetic_fault == 'NONE', 'EXPLICIT_OFFLINE_ENTRY_REQUIRED')
        if args.offline_bridge: offline_bridge(args.offline_bridge, args.synthetic_fault)
        else: print(json.dumps(dict(status='OFFLINE_SESSION_DISABLED', actualProviderCalls=0, newPaidClaims=0)))
        return 0
    except (V4.P.PreparationError, OSError, ValueError, KeyError, TypeError):
        print('{"status":"OFFLINE_SESSION_BLOCKED_DETAILS_WITHHELD"}'); return 2


if __name__ == '__main__': raise SystemExit(main())
