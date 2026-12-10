// Independent JSON Schema checks using an explicitly supplied, existing Ajv installation.
// No package installation, HTTP, provider SDK or natural-language judgment.
'use strict';
const fs = require('fs');
const Ajv = require(process.argv[2]);
const cases = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
const ajv = new Ajv({allErrors: true, coerceTypes: false, useDefaults: false, removeAdditional: false});
let valid = 0, rejected = 0;
for (const c of cases) {
  if (!ajv.validateSchema(c.schema)) throw new Error('Invalid schema: ' + c.batchId);
  const validate = ajv.compile(c.schema);
  if (!validate(c.valid)) throw new Error('Valid fixture rejected: ' + c.batchId + JSON.stringify(validate.errors));
  valid++;
  for (const mutation of ['extra', 'booleanId', 'missingFacet', 'wrongFingerprint']) {
    const bad = JSON.parse(JSON.stringify(c.valid));
    if (mutation === 'extra') bad.extra = true;
    if (mutation === 'booleanId') bad.judgments[0].id = true;
    if (mutation === 'missingFacet') delete bad.judgments[0].assessment.groups[0].facets.relationship;
    if (mutation === 'wrongFingerprint') bad.fingerprint = '0'.repeat(64);
    if (validate(bad)) throw new Error('Invalid fixture accepted: ' + c.batchId + '/' + mutation);
    rejected++;
  }
}
process.stdout.write(JSON.stringify({state: 'INDEPENDENT_LOCAL_JSON_SCHEMA_CHECK_ONLY',
  schemas: cases.length, validFixtures: valid, invalidFixturesRejected: rejected,
  providerSchemaAcceptanceVerified: false, semanticEntailmentVerified: false}) + '\n');
