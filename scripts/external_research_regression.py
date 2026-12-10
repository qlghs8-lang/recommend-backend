"""Current-product offline regression only. No paid execution or remote transport factory."""
import argparse
import json
from pathlib import Path
import external_integration_v2_driver as D
import external_integration_v2_classifier_diagnostics as diagnostics

B = D.bridge
P = D.P
require = B.require
ROOT = Path(__file__).resolve().parents[1]
CANONICAL = B.ledger.CANONICAL
ECLIPSE = Path('C:/Users/jaehyeon/eclipse-workspace/recommend')
SCOPE = 'EXTERNAL_RESEARCH_OFFLINE_REGRESSION_V2'
BASE = 'target/external-research-regression-preparation-20261202'
MANIFEST = 'prepared-v2.json'
OFFLINE = 'target/external-research-regression-offline-v1'
MAIN = 'src/main/java/com/example/recommend/chat/client/OpenAiClient.java'
FIX = 'target/research-classifier-scope-fix-20261202/final-verification.json'
FIX_SHA = 'e58adc36aa7705eba43d282bb5dc16a077f314d85a2cf59fd8d3ed8791dbfcd3'
ECLIPSE_BASELINE = 'target/external-research-regression-work-20261202/eclipse-baseline-v1.json'
PRESERVED_OFFLINE = {
    ECLIPSE_BASELINE: 'ae4d6859d6050360a806c9e6fe028c3c0fcb5c41b15ebf81068f3d543360ca83',
    BASE + '/prepared-v1.json': '8cbf5443d7d5cc992abcb527f36c1017be12de6bdf7f39ca21a881f69bebaf14',
}
HISTORY = {
    'target/external-integration-preparation-20261201/prepared-v2.json': '74409848e61d53c60c70379a50a5b2c4708ff0387672cabeccd8fa7494ff18a8',
    'target/external-integration-v2-driver-20261201/prepared-v1.json': '9935d9762cc8660dde50d9d54c7f24971b55e139641552382fc50ef164b56b89',
    'target/external-v2-diagnostic-driver-preparation-20261202/prepared-v1.json': '0b668f2d2e232485ed6d03cb6cf974c4387544d4976302252002a8e1bab98cc7',
    'target/external-integration-v2-evidence-adapter-20261202/prepared-v2.json': '4d49f0d82ffc6c1c8082abaaec4614dd14776b1ba3f071d0b0b48aab39eca8da',
    'target/external-v2-approved-execution-20261202/execution-source-v1.json': '88c628ce64bab4b994fb518356fb919a58d8e9814742ed8038d646255da5a126',
}
FILES = ('scripts/external_research_regression.py', 'scripts/test_external_research_regression.py',
         'src/test/java/com/example/recommend/chat/config/ExternalResearchRegressionTest.java',
         'docs/AI_EXTERNAL_RESEARCH_REGRESSION_2026-12-02.md',
         'scripts/external_integration_v2_classifier_diagnostics.py',
         'scripts/test_external_integration_v2_classifier_diagnostics.py',
         'src/test/java/com/example/recommend/chat/config/ResearchClassifierInstructionsTest.java',
         'src/test/java/com/example/recommend/chat/config/ExternalReviewContractAuditTest.java',
         'docs/AI_RESEARCH_CLASSIFIER_SCOPE_FIX_2026-12-02.md')


def checked_root(root):
    root = root.resolve()
    require(root in {CANONICAL.resolve(), ECLIPSE.resolve()}, 'OFFLINE_CHECKOUT_REQUIRED')
    return root


def verify_hashes(root, bindings, code):
    for rel, expected in bindings.items():
        require(P.sha(P.inside(root, rel)) == expected, code)


def historical_inputs():
    verify_hashes(CANONICAL, HISTORY | PRESERVED_OFFLINE | {FIX: FIX_SHA}, 'HISTORICAL_MANIFEST_DRIFT')
    manifests = {rel: P.read_json(CANONICAL / rel) for rel in HISTORY}
    driver = manifests[D.BASE + '/prepared-v1.json']
    chains = {
        D.preflight.BASE + '/source-v1.json': driver['previousPreflightSourceSha256'],
        D.preflight.prepared.PREPARED: driver['previousV2PreparationSha256'],
    }
    verify_hashes(CANONICAL, chains, 'HISTORICAL_PARENT_MANIFEST_DRIFT')
    manifests.update({r: P.read_json(CANONICAL / r) for r in chains})
    parent = manifests[D.preflight.prepared.PREPARED]
    receipt = {D.preflight.prepared.review.RECEIPT: parent['reviewReceiptSha256']}
    verify_hashes(CANONICAL, receipt, 'HISTORICAL_REVIEW_MANIFEST_DRIFT')
    manifests.update({r: P.read_json(CANONICAL / r) for r in receipt})
    baseline = manifests[next(iter(HISTORY))]
    for manifest in manifests.values():
        for field in ('sourceSha256', 'priorEvidenceSha256'):
            bindings = manifest.get(field, {})
            if manifest is baseline and field == 'sourceSha256':
                bindings = {r: h for r, h in bindings.items() if r != MAIN}
            verify_hashes(CANONICAL, bindings, 'HISTORICAL_SOURCE_OR_EVIDENCE_DRIFT')
    fix = P.read_json(CANONICAL / FIX)
    require(fix['status'] == 'PASS_OFFLINE_PRODUCT_FIX', 'VERIFIED_PRODUCT_FIX_REQUIRED')
    current = {}
    for manifest in manifests.values():
        current.update({r: h for r, h in manifest.get('sourceSha256', {}).items() if not r.startswith('target/')})
    current.update({r: data['sha256'] for r, data in fix['sync']['files'].items() if r != 'docs/AI_PROGRESS.md'})
    current[MAIN] = fix['sync']['files'][MAIN]['sha256']
    # Both checkouts use the same reviewed product change, never an arbitrary baseline replacement.
    verify_hashes(CANONICAL, current, 'UNREVIEWED_PRODUCT_SOURCE_DRIFT')
    paid = CANONICAL / B.ledger.LEASE_PATH
    expected = P.read_json(CANONICAL / 'target/external-v2-approved-execution-20261202/stopped-run-sha256.json')
    actual = {p.relative_to(paid).as_posix(): P.sha(p) for p in sorted(paid.rglob('*')) if p.is_file()}
    require(len(expected) == 13 and actual == expected and 'run.lock' in actual, 'STOPPED_PAID_EVIDENCE_DRIFT')
    return current, driver, actual, HISTORY | chains | receipt | PRESERVED_OFFLINE | {FIX: FIX_SHA}


def checkout_inputs(root, current):
    if root != ECLIPSE.resolve():
        return current, None
    baseline = P.read_json(CANONICAL / ECLIPSE_BASELINE)
    overrides = baseline['sourceOverrides']
    require(len(overrides) == 20 and set(overrides) <= set(current)
            and MAIN not in overrides
            and all(not r.startswith('src/main/java/com/example/recommend/chat/') for r in overrides),
            'UNREVIEWED_ECLIPSE_OVERRIDE')
    return current | overrides, baseline['bytecodeSha256']


def snapshot(root):
    root = checked_root(root)
    current, driver, paid, history = historical_inputs()
    current, local_bytecode = checkout_inputs(root, current)
    verify_hashes(root, current, 'CURRENT_PRODUCT_SOURCE_DRIFT')
    # Current helpers must still match their frozen sources. Only the reviewed product MAIN differs.
    verify_hashes(root, driver['sourceSha256'], 'FROZEN_DRIVER_SOURCE_DRIFT')
    bytecode = D.compiled(root)
    allowed = {'target/classes/com/example/recommend/chat/client/OpenAiClient.class',
               'target/classes/com/example/recommend/chat/client/OpenAiClient$1.class'}
    if local_bytecode is None:
        changed = {r for r, h in driver['bytecodeSha256'].items() if bytecode.get(r) != h}
        require(set(bytecode) == set(driver['bytecodeSha256']) and changed == allowed, 'UNEXPECTED_PRODUCT_BYTECODE_DRIFT')
    else:
        require(bytecode == local_bytecode, 'PREEXISTING_ECLIPSE_BYTECODE_DRIFT')
    for prefix in ('ExternalResearchRegressionTest', 'ResearchClassifierInstructionsTest', 'ExternalReviewContractAuditTest'):
        classes = list((root / 'target/test-classes/com/example/recommend/chat/config').glob(prefix + '*.class'))
        require(any(p.name == prefix + '.class' for p in classes), 'COMPILED_REGRESSION_REQUIRED')
        bytecode.update({p.relative_to(root).as_posix(): P.sha(p) for p in classes})
    sources = sorted(set(current) | set(D.FILES) | set(FILES))
    verify_hashes(root, {r: P.sha(CANONICAL / r) for r in FILES}, 'CHECKOUT_REGRESSION_SOURCE_MISMATCH')
    return dict(scope=SCOPE, status='OFFLINE_PREPARED_NO_PAID_ENTRY',
                checkoutVariant='ECLIPSE_PRESERVED_LOCAL_BASELINE' if local_bytecode is not None else 'WORKING_REVIEWED_FIX',
                sourceSha256={r: P.sha(P.inside(root, r)) for r in sources}, bytecodeSha256=bytecode,
                historicalManifestSha256=history, priorPaidSha256=paid,
                reviewedSourceChange=MAIN, syntheticMaximumSdkRequests=16,
                syntheticMaximumReservationUsd='1.37', priorUnresolvedReservationUsd='0.29',
                actualBilling='UNKNOWN', paidExecutionImplemented=False, paidExecutionApproved=False, liveReady=False)


def prepare(root=ROOT):
    data = snapshot(root)
    path = checked_root(root) / BASE / MANIFEST
    if path.exists():
        require(P.read_json(path) == data, 'OFFLINE_PREPARATION_DRIFT_NO_REPIN')
    else:
        path.parent.mkdir(parents=True, exist_ok=True)
        B.ledger.durable(path, data)
    return data


def check(root=ROOT):
    require(P.read_json(checked_root(root) / BASE / MANIFEST) == snapshot(root),
            'OFFLINE_PREPARATION_DRIFT_NO_REPIN')


def offline_folder(root, folder):
    base = checked_root(root) / OFFLINE
    require(base.resolve() == base, 'OFFLINE_BASE_REDIRECT_FORBIDDEN')
    folder = folder.resolve()
    require(folder.parent == base.resolve() and len(folder.name) == 32
            and all(c in '0123456789abcdef' for c in folder.name), 'EXCLUSIVE_OFFLINE_FOLDER_REQUIRED')
    # Resolving first also rejects symlinks/junctions leading out of the dedicated offline base.
    return folder


class SyntheticTransport(D.SyntheticTransport):
    def __init__(self, reject_a3=False):
        self.reject_a3 = reject_a3

    def request(self, kind, path, body, timeout):
        if kind == 'SDK' and 'tools' not in B.decode(body):
            text = B.decode(body).get('instructions', '')
            require(all(marker in text for marker in (
                'Enabled Korean OTT/where-to-watch exception:', 'Enabled Korean review-keyword exception:',
                'Enabled Korean box-office/attention exception:', 'whether a catalog work or a TMDB_EXTERNAL work')),
                'CURRENT_RESEARCH_PROMPT_REQUIRED')
            if self.reject_a3 and self.session.lease.current['id'] == 'A3':
                plan = json.loads(D.fake_classification(self.session.lease.current))
                plan['composition']['requests'][0]['referenceTurn'] = 2
                return D.envelope(json.dumps(plan))
        return super().request(kind, path, body, timeout)


def create_session(lease, transport, **kwargs):
    require(type(transport) is SyntheticTransport, 'SYNTHETIC_TRANSPORT_ONLY')
    return diagnostics.DiagnosticSession(lease, lease.scenarios, transport, 'OFFLINE', **kwargs)


def offline_bridge(folder, reject_a3=False):
    folder = offline_folder(ROOT, folder)
    binding = snapshot(ROOT)
    if (ROOT / BASE / MANIFEST).exists():
        check(ROOT)
    scenarios = P.read_json(ROOT / D.preflight.prepared.review.FIXTURE)['scenarios']
    clock = [0.0]
    lease = B.ledger.CanonicalLease(folder, scenarios, lambda: clock[0])
    B.ledger.durable(folder / 'offline-binding.json', binding)
    transport = SyntheticTransport(reject_a3)
    session = create_session(lease, transport, advance=lambda n: clock.__setitem__(0, clock[0] + n))
    transport.session = session
    session.hello_hook = lambda: require(snapshot(ROOT) == binding, 'OFFLINE_INPUTS_CHANGED_BEFORE_HELLO')
    server = B.server(session)
    # Ephemeral synthetic credential is consumed privately by Java; never inherit stdout into Maven logs.
    print(json.dumps(dict(uri='http://127.0.0.1:' + str(server.server_port), credential=session.secret)), flush=True)
    try:
        server.serve_forever()
    finally:
        server.server_close()


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    g = p.add_mutually_exclusive_group()
    g.add_argument('--prepare', action='store_true'); g.add_argument('--check', action='store_true')
    g.add_argument('--offline-bridge', type=Path)
    g.add_argument('--live', action='store_true'); g.add_argument('--approved-entry', type=Path)
    p.add_argument('--synthetic-a3-rejection', action='store_true'); a = p.parse_args(argv)
    try:
        require(not a.live and a.approved_entry is None, 'NO_PAID_ENTRY_IMPLEMENTED')
        require(not a.synthetic_a3_rejection or a.offline_bridge is not None, 'SYNTHETIC_SWITCH_OFFLINE_ONLY')
        if a.offline_bridge:
            offline_bridge(a.offline_bridge, a.synthetic_a3_rejection); return 0
        if a.prepare:
            prepare(); result = dict(status='OFFLINE_PREPARED_NO_PAID_ENTRY')
        elif a.check:
            check(); result = dict(status='OFFLINE_CURRENT_PRODUCT_PINS_UNCHANGED')
        else:
            result = dict(status='DISABLED_NO_KEY_READ_NO_REQUESTS', actualProviderCalls=0, newReservations=0)
        print(json.dumps(result)); return 0
    except (P.PreparationError, OSError, ValueError, KeyError, TypeError):
        print('{"status":"OFFLINE_REGRESSION_BLOCKED_DETAILS_WITHHELD"}'); return 2


if __name__ == '__main__':
    raise SystemExit(main())
