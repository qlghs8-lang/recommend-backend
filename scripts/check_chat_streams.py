"""Compile and test chat SSE locally, using pinned cached jars, fake AI and temporary H2 only.

Run: python -B scripts/check_chat_streams.py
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


def run():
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
    inputs = [*main, *tests, *harness, Path(__file__).resolve(),
              ROOT / 'src/test/resources/chat/external-integration-v2.json']
    before = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}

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
    execute('regression', ['-javaagent:' + agent, '-cp', classpath, 'ChatStreamRegressionTests', str(output / 'junit.json')])
    execute('http', ['-cp', classpath, 'IsolatedStreamChatSmoke', str(output / 'http.json')])
    after = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in inputs}
    if before != after:
        raise RuntimeError('Test inputs changed during execution')
    result = dict(status='PASS', mainSources=len(main), inputHashes=before,
                  regression=json.loads((output / 'junit.json').read_text()),
                  http=json.loads((output / 'http.json').read_text()), externalCalls=0)
    (output / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in result.items() if k != 'inputHashes'}))
    print('Results:', output)
    return output


if __name__ == '__main__':
    run()
