"""Compile and test chat SSE locally, using pinned cached jars, fake AI and temporary H2 only.

Run: python -B scripts/check_chat_streams.py
Append --qa5 for the isolated contention and SDK cost probes before regression.
No application configuration, user database or provider credentials are loaded.
Outputs stay under a unique target/chat-sse-20261211/runs directory, outside IDE classes.
"""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid

import isolated_evidence_build as B

ROOT = Path(__file__).resolve().parents[1]


def summarize_qa5(output):
    raw = json.loads((output / 'qa5.json').read_text(encoding='utf-8'))
    summary = {}
    for group in ('distinct0', 'same0', 'distinct25', 'same25'):
        rows = [row for key, batch in raw.items() if key.startswith(group + '-') for row in batch]
        rejected = [row for row in rows if row['busy']]
        stats = dict(n=len(rows), busy=len(rejected), rejectedSelects=sum(r['selects'] for r in rejected))
        for field in ('waitUs', 'prepareUs', 'startUs'):
            values = sorted(row[field] for row in rows)
            stats[field] = {p: values[(len(rows) * p + 99) // 100 - 1] for p in (50, 95, 100)}
        summary[group] = stats
    return summary


def run(qa5=False, qa6=False, diversity=False, p4=False, p5=False):
    output = ROOT / 'target/chat-sse-20261211/runs' / uuid.uuid4().hex
    output.mkdir(parents=True)
    classes = output / 'classes'
    classes.mkdir()
    plan = json.loads((ROOT / B.PLAN).read_text(encoding='utf-8'))
    dependencies = []
    for item in plan['dependencies']:
        path = B.M2 / item['name']
        if hashlib.sha256(path.read_bytes()).hexdigest() != item['sha256']:
            raise ValueError('Cached test dependency changed')
        dependencies.append(str(path))
    classpath = os.pathsep.join([str(classes), str(ROOT / 'src/test/resources'), *dependencies])
    main = sorted((ROOT / 'src/main/java').rglob('*.java'))
    # Compile test sources without discovering/executing opt-in live or paid tests.
    tests = sorted((ROOT / 'src/test/java').rglob('*.java'))
    harness = [ROOT / 'scripts/java' / name for name in (
        'IsolatedChatSmoke.java', 'IsolatedHttpChatSmoke.java', 'IsolatedStreamChatSmoke.java',
        'ChatStreamRegressionTests.java')]
    if qa5:
        harness.extend(ROOT / 'scripts/java' / name for name in ('Qa5.java', 'Qa5Provider.java'))
    if qa6 or diversity:
        harness.append(ROOT / 'scripts/java/Qa6.java')
    if diversity:
        harness.append(ROOT / 'scripts/java/Qa6Diversity.java')
        if p4:
            harness.append(ROOT / 'scripts/java/Qa6P4.java')
    metadata = ROOT / 'src/main/resources/catalog/metadata-search-v1.json'
    inputs = [*main, *tests, *harness, Path(__file__).resolve(), metadata,
              ROOT / 'src/test/resources/chat/external-integration-v2.json']
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    # Only the reviewed catalog fixture, never the application configuration.
    (classes / 'catalog').mkdir()
    (classes / 'catalog' / metadata.name).write_bytes(metadata.read_bytes())

    def execute(name, args):
        argfile = output / (name + '.args')
        argfile.write_bytes(B.argfile([a.replace('\\', '/') for a in args]))
        with (output / (name + '.log')).open('w', encoding='utf-8') as log:
            result = subprocess.run([str(B.JDK / ('bin/javac.exe' if name == 'compile' else 'bin/java.exe')),
                                     '@' + str(argfile)], cwd=output, env=B.environment(),
                                    stdout=log, stderr=log, timeout=180, check=False)
        if result.returncode:
            raise RuntimeError(f'{name} failed; see {output / (name + ".log")}')

    execute('compile', ['--release', '17', '-parameters', '-encoding', 'UTF-8', '-processorpath',
        str(B.M2 / B.PROCESSOR), '-processor', 'lombok.launch.AnnotationProcessorHider$AnnotationProcessor',
        '-classpath', classpath, '-d', str(classes), *map(str, [*main, *tests, *harness])])
    # Premain avoids Windows restricted-process dynamic attach; this jar is hash-checked above.
    agent = next(path for path in dependencies if Path(path).name == 'mockito-core-5.20.0.jar')
    if diversity:
        execute('diversity', ['-Dqa6.p5=' + str(p5).lower(), '-javaagent:' + agent, '-cp', classpath,
                              'com.example.recommend.chat.service.' + ('Qa6P4' if p4 else 'Qa6Diversity')])
        if before != {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}:
            raise RuntimeError('Test inputs changed during execution')
        (output / 'inputs.json').write_text(json.dumps(before, indent=2), encoding='utf-8')
        print('Results:', output)
        return output
    if qa5:
        execute('qa5', ['-cp', classpath, 'Qa5', str(output / 'qa5.json')])
    if qa6:
        execute('qa6', ['-javaagent:' + agent, '-cp', classpath, 'com.example.recommend.chat.service.Qa6'])
    execute('regression', ['-javaagent:' + agent, '-cp', classpath, 'ChatStreamRegressionTests', str(output / 'junit.json')])
    execute('http', ['-cp', classpath, 'IsolatedStreamChatSmoke', str(output / 'http.json')])
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    if before != after:
        raise RuntimeError('Test inputs changed during execution')
    result = dict(status='PASS', mainSources=len(main), inputHashes=before,
                  regression=json.loads((output / 'junit.json').read_text()),
                  http=json.loads((output / 'http.json').read_text()), externalCalls=0)
    if qa5:
        result['qa5'] = summarize_qa5(output)
    if qa6:
        result['qa6'] = json.loads((output / 'qa6.json').read_text(encoding='utf-8'))
    (output / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'inputHashes'}))
    print('Results:', output)
    return output


if __name__ == '__main__':
    if sys.argv[1:] == ['--diversity']:
        run(diversity=True)
    elif sys.argv[1:] == ['--p5']:
        run(diversity=True, p4=True, p5=True)
    elif sys.argv[1:] == ['--p4']:
        run(diversity=True, p4=True)
    elif set(sys.argv[1:]) - {'--qa5', '--qa6'}:
        sys.exit('Expected --qa5 and/or --qa6')
    else:
        run(qa5='--qa5' in sys.argv, qa6='--qa6' in sys.argv)
