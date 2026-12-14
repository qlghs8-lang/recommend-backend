const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');
const Replay = require('./replay.cjs');
const grade = require('./assertion.js');
const corpusPath = path.join(__dirname,'cases.json');
const corpus = JSON.parse(fs.readFileSync(corpusPath,'utf8'));
const sha = data => crypto.createHash('sha256').update(data).digest('hex');

test('public corpus covers 30 singles and ten three-turn conversations',()=>{
  assert.equal(corpus.origin,'PUBLIC_SYNTHETIC_DEVELOPMENT');
  assert.equal(corpus.semanticQuality,'UNJUDGED');
  assert.equal(corpus.cases.filter(c=>c.turns.length===1).length,30);
  assert.equal(corpus.cases.filter(c=>c.turns.length===3).length,10);
  assert.equal(new Set(corpus.cases.map(c=>c.id)).size,40);
  assert.equal(new Set(corpus.cases.map(c=>JSON.stringify(c.turns.map(t=>t.question)))).size,40);
});

function fixture(fn) {
  const dir=fs.mkdtempSync(path.join(os.tmpdir(),'recommend-f06-'));
  const capture={origin:'H2_FAKE_AI_HTTP',semanticQuality:'UNJUDGED',externalCalls:0,
    cases:corpus.cases.map(c=>({id:c.id,turns:c.turns.map(t=>({question:t.question}))}))};
  const packet={version:1,origin:capture.origin,semanticQuality:'UNJUDGED',externalCalls:0,
    corpusSha256:sha(fs.readFileSync(corpusPath)),capture:'capture.json'};
  const packetPath=path.join(dir,'packet.json');
  const save=()=>{ const raw=JSON.stringify(capture);fs.writeFileSync(path.join(dir,'capture.json'),raw);
    packet.captureSha256=sha(raw);fs.writeFileSync(packetPath,JSON.stringify(packet)); };
  try {save();fn({dir,capture,packet,packetPath,save,load:()=>Replay.load(packetPath,corpusPath)});}
  finally {fs.rmSync(dir,{recursive:true,force:true});}
}
test('complete bound public capture is readable',()=>fixture(f=>assert.equal(f.load().capture.cases.length,40)));
test('changed bytes without updated hash are rejected',()=>fixture(f=>{
  fs.appendFileSync(path.join(f.dir,'capture.json'),' ');assert.throws(f.load,/HASH_REJECTED/);
}));
test('missing conversation, duplicate case and changed question are rejected',()=>{
  for(const mutate of [c=>c.cases.pop(),c=>c.cases[1].id=c.cases[0].id,c=>c.cases[0].turns[0].question='different'])
    fixture(f=>{mutate(f.capture);f.save();assert.throws(f.load,/SHAPE_REJECTED|COVERAGE_REJECTED/);});
});
test('live origin, changed corpus, external calls, promoted quality and traversal are rejected',()=>{
  for(const mutate of [p=>p.origin='LIVE',p=>p.corpusSha256='0',p=>p.externalCalls=1,
    p=>p.semanticQuality='PASS',p=>p.capture='../capture.json'])
    fixture(f=>{mutate(f.packet);f.save();assert.throws(f.load,/BINDING_REJECTED/);});
});

function response() {return {catalog:[{id:1,title:'공개 합성 영화',type:'MOVIE',genres:'Comedy',runtimeMinutes:85}],
  scenario:{turns:[{question:'아무거나 추천해줘',historyMatches:true,reply:{catalogGrounded:true,
    messages:[{text:'아무거나 추천해줘'},{text:'공개 합성 추천',contents:[{id:1,title:'공개 합성 영화',type:'MOVIE'}]}]}}]}};}
function check(out,metric,rule={kind:'cards',noTitlePrompt:true}) {
  return grade(out,{config:{metric},vars:{expected:[rule]}}).pass;
}
test('valid recorded contracts pass all four independent metrics',()=>{
  for(const metric of ['grounding','conditions','clarification','persistence']) assert.equal(check(response(),metric),true);
});
test('forged ID/title, duplicate cards and empty recommendation fail grounding',()=>{
  for(const mutate of [a=>a.contents[0].id=999,a=>a.contents[0].title='invented',
    a=>a.contents.push({...a.contents[0]}),a=>a.contents=[]]){
    const out=response();mutate(out.scenario.turns[0].reply.messages[1]);assert.equal(check(out,'grounding'),false);
  }
});
test('violated media, duration, count and excluded genre fail conditions',()=>{
  for(const rule of [{media:'TV'},{maxMinutes:60},{maxCards:0},{excludeGenre:'Comedy'}])
    assert.equal(check(response(),'conditions',rule),false);
});
test('lost previous-card reference fails conditions',()=>{
  const out=response();out.scenario.turns.push(structuredClone(out.scenario.turns[0]));
  out.scenario.turns[1].reply.messages[1].contents[0].id=2;
  assert.equal(grade(out,{config:{metric:'conditions'},vars:{expected:[{}, {sameFirstPrevious:true}]}}).pass,false);
});
test('unnecessary title request and missing recovery clue fail clarification',()=>{
  const out=response();out.scenario.turns[0].reply.messages[1].text='제목을 알려주세요';
  assert.equal(check(out,'clarification'),false);
  assert.equal(check(response(),'clarification',{contains:'필수 복구 안내'}),false);
});
test('lost persisted reply and changed user question fail persistence',()=>{
  for(const mutate of [t=>t.historyMatches=false,t=>t.reply.messages[0].text='changed']) {
    const out=response();mutate(out.scenario.turns[0]);assert.equal(check(out,'persistence'),false);
  }
});
test('unknown metric is an error',()=>assert.throws(()=>check(response(),'semantic-quality'),/UNKNOWN_METRIC/));
test('network guard rejects HTTP, HTTPS, fetch, TCP and TLS without connecting',()=>{
  const script=`for(const fn of [()=>require('http').get('http://127.0.0.1'),
    ()=>require('https').request('https://example.invalid'),()=>fetch('https://example.invalid'),
    ()=>require('net').connect(80,'127.0.0.1'),()=>require('tls').connect(443,'127.0.0.1')]) {
      require('assert').throws(fn,/EVALUATION_NETWORK_DISABLED/);
    }`;
  const result=spawnSync(process.execPath,['--require',path.join(__dirname,'network-off.cjs'),'-e',script],{timeout:10000,encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
});
