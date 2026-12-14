// Only deterministic contracts. No LLM judge, network, or semantic/spoiler certification.
module.exports = (output, context) => {
  if (typeof output === 'string') output = JSON.parse(output);
  const metric = context.config.metric;
  const expected = context.vars.expected;
  const turns = output.scenario.turns;
  const failures = [];
  for (let i=0;i<turns.length;i++) {
    const turn=turns[i], rule=expected[i], answer=turn.reply.messages[1];
    const cards=answer.contents, ids=cards.map(c=>c.id), facts=ids.map(id=>output.catalog.find(c=>c.id===id));
    if (metric==='grounding' && (new Set(ids).size!==ids.length || facts.some(f=>!f) || cards.some((c,k)=>facts[k] && (c.title!==facts[k].title || c.type!==facts[k].type)) ||
        (rule.kind==='cards' && (!cards.length || !turn.reply.catalogGrounded)) || (rule.kind==='text' && cards.length))) failures.push(i+1);
    if (metric==='conditions' && (cards.length>(rule.maxCards??3) || facts.some(f=>f && (
        rule.media && f.type!==rule.media || rule.genre && !f.genres.split(',').includes(rule.genre) ||
        rule.excludeGenre && f.genres.split(',').includes(rule.excludeGenre) || rule.maxMinutes && (!f.runtimeMinutes || f.runtimeMinutes>rule.maxMinutes) ||
        rule.maxEpisode && (!f.episodeRuntimeMinutes || f.episodeRuntimeMinutes>rule.maxEpisode))) ||
        rule.sameFirstPrevious && (i===0 || ids.length!==1 || ids[0]!==turns[i-1].reply.messages[1].contents[0]?.id))) failures.push(i+1);
    if (metric==='clarification' && (rule.noTitlePrompt && /제목.*(?:알려|지정)|카탈로그 ID.*(?:알려|지정)/u.test(answer.text) || rule.contains && !answer.text.includes(rule.contains))) failures.push(i+1);
    if (metric==='persistence' && (!turn.historyMatches || turn.reply.messages.length!==2 || turn.reply.messages[0].text!==turn.question)) failures.push(i+1);
  }
  if (!['grounding','conditions','clarification','persistence'].includes(metric)) throw Error('UNKNOWN_METRIC');
  return { pass: failures.length===0, score: failures.length===0?1:0,
    reason: failures.length ? `${metric}: turns ${failures.join(',')}` : `${metric}: contract passed; semantics UNJUDGED` };
};
