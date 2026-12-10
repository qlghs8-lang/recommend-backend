"""Offline Java/SDK/schema/frozen-guard contract comparison; never dispatches paid traffic."""
import hashlib
import json
from pathlib import Path
import subprocess
import unittest

import external_integration_v2_classifier_diagnostics as diagnostics
import external_integration_v2_driver as driver

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'target/external-review-contract-audit-20261202'


class ExternalReviewContractAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.matrix = json.loads((OUT / 'java-matrix.json').read_text(encoding='utf-8'))
        cls.instructions = json.loads((OUT / 'instruction-observations.json').read_text(encoding='utf-8'))
        cls.scenarios = {s['id']: s for s in driver.P.read_json(ROOT / driver.preflight.prepared.review.FIXTURE)['scenarios']}

    def test_emitted_schema_and_frozen_guard_against_product_results(self):
        ajv = driver.bridge.ledger.CANONICAL.parent / 'recommend-front/node_modules/ajv'
        result = subprocess.run(['node', str(ROOT / 'scripts/external_review_contract_schema_check.cjs'),
                                 str(OUT / 'java-matrix.json'), str(ajv)],
                                check=True, capture_output=True, text=True, timeout=30)
        schemas = {r['id']: r['schemaAccepted'] for r in json.loads(result.stdout)['rows']}
        self.assertEqual(14, len(schemas))
        rows = []
        for row in self.matrix['rows']:
            with self.subTest(case=row['id']):
                self.assertEqual(row['expectedSchemaAccepted'], schemas[row['id']])
                report = diagnostics.diagnose(row['response'], self.scenarios[row['scenario']])
                self.assertEqual(row['expectedGuardReason'], report['reason'])
                rows.append({k: row[k] for k in ('id', 'scenario', 'syntheticContext', 'productParsed', 'externalDetailDispatched')}
                            | {'schemaAccepted': schemas[row['id']], 'frozenGuardReason': report['reason']})
        domains = self.instructions['rows']
        findings = {
            'catalogScopeWordingWithReviewEnabled': any(r['catalogWordRestrictionPresent'] and r['reviewDomainsAvailable'] for r in domains),
            'reviewDomainActivationGap': any(r['reviewDomainsAvailable'] and not r['researchExceptionPresent'] for r in domains),
            'trendDomainActivationGap': any(r['trendDomainsAvailable'] and not r['researchExceptionPresent'] for r in domains),
            'schemaAcceptedParserRejected': [r['id'] for r in rows if r['schemaAccepted'] and not r['productParsed']],
            'productDispatchesFrozenGuardRejects': [r['id'] for r in rows if r['externalDetailDispatched'] and r['frozenGuardReason'] != 'PASS'],
            'guardPassProductSafelyStops': [r['id'] for r in rows if r['frozenGuardReason'] == 'PASS' and not r['externalDetailDispatched']],
        }
        output = {'status': 'PASS_CONTRACT_AUDIT_WITH_GAPS', 'syntheticOnly': True,
                  'actualProviderCalls': 0, 'serviceDatabaseCalls': 0, 'actualA3Cause': 'UNKNOWN',
                  'findings': findings, 'instructionObservations': domains, 'rows': rows}
        (OUT / 'contract-comparison.json').write_text(json.dumps(output, ensure_ascii=False, sort_keys=True, indent=2) + '\n', encoding='utf-8')

    def test_instruction_capabilities_are_reported_as_observations_not_model_results(self):
        rows = {tuple(r['domains']): r for r in self.instructions['rows']}
        self.assertEqual(4, len(rows))
        self.assertTrue(rows[('namu.wiki',)]['reviewDomainsAvailable'])
        self.assertTrue(rows[('pedia.watcha.com',)]['reviewDomainsAvailable'])
        self.assertTrue(rows[('kobis.or.kr',)]['trendDomainsAvailable'])
        self.assertFalse(rows[('example.invalid',)]['reviewDomainsAvailable'])
        self.assertFalse(rows[('example.invalid',)]['trendDomainsAvailable'])
        # No assertion fixes current prompt wording in place: findings must be reviewed again after a prompt change.
        self.assertTrue(all(type(r['researchExceptionPresent']) is bool for r in rows.values()))
        self.assertTrue(self.instructions['syntheticOnly'])

    def test_stopped_paid_evidence_remains_byte_identical(self):
        canonical = driver.bridge.ledger.CANONICAL
        manifest = json.loads((canonical / 'target/external-v2-approved-execution-20261202/stopped-run-sha256.json').read_text(encoding='utf-8'))
        # Frozen manifest shape is inspected locally; neither paid bodies nor approval/keys are parsed.
        for rel, expected in manifest.items():
            path = canonical / 'target/external-integration-authorized-v1' / rel
            self.assertEqual(expected, hashlib.sha256(path.read_bytes()).hexdigest(), rel)


if __name__ == '__main__':
    unittest.main()
