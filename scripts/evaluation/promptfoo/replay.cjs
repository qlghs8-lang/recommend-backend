const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
function load(packetPath, corpusPath) {
  const packet = JSON.parse(fs.readFileSync(packetPath, 'utf8'));
  if (packet.version !== 1 || packet.origin !== 'H2_FAKE_AI_HTTP' || packet.semanticQuality !== 'UNJUDGED' ||
      packet.externalCalls !== 0 || packet.corpusSha256 !== sha(fs.readFileSync(corpusPath)) ||
      packet.capture !== path.basename(packet.capture)) throw Error('CAPTURE_BINDING_REJECTED');
  const raw = fs.readFileSync(path.join(path.dirname(packetPath), packet.capture));
  if (sha(raw) !== packet.captureSha256) throw Error('CAPTURE_HASH_REJECTED');
  const capture = JSON.parse(raw);
  const corpus = JSON.parse(fs.readFileSync(corpusPath, 'utf8'));
  if (capture.origin !== packet.origin || capture.externalCalls !== 0 || capture.cases.length !== corpus.cases.length ||
      capture.semanticQuality !== 'UNJUDGED' || new Set(capture.cases.map(c => c.id)).size !== capture.cases.length)
    throw Error('CAPTURE_SHAPE_REJECTED');
  for (const expected of corpus.cases) {
    const actual = capture.cases.find(c => c.id === expected.id);
    if (!actual || actual.turns.length !== expected.turns.length || actual.turns.some((t,i) => t.question !== expected.turns[i].question))
      throw Error('CAPTURE_COVERAGE_REJECTED');
  }
  return { capture, corpus, packet };
}
class ReplayProvider {
  constructor(options) { this.config = options.config; this.data = load(this.config.packet, this.config.corpus); }
  id() { return this.config.label; }
  async callApi(prompt, context) {
    const scenario = this.data.capture.cases.find(c => c.id === context.vars.caseId);
    if (!scenario) throw Error('UNKNOWN_CASE');
    return { output: { origin: this.data.capture.origin, scenario, catalog: this.data.capture.catalog,
      semanticQuality: 'UNJUDGED' }, cost: 0, metadata: { mode: 'REPLAY_ONLY', humanReview: 'PENDING_USER' } };
  }
}
module.exports = ReplayProvider;
module.exports.load = load;
