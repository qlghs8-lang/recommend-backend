// Validate the schema actually emitted by the Java SDK, with an existing local Ajv installation.
// No dependencies are installed and no remote references are loaded.
const fs = require('fs');
const Ajv = require(process.argv[3]);
const audit = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const ajv = new Ajv({allErrors: true, schemaId: 'auto'});
const rows = audit.rows.map(row => {
  const validate = ajv.compile(row.schema);
  const plan = JSON.parse(row.response.output[0].content[0].text);
  return {id: row.id, schemaAccepted: !!validate(plan)};
});
process.stdout.write(JSON.stringify({rows}));
