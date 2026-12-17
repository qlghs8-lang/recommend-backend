"""Verify the checked-in nginx config against real JWT/SSE/H2/fake-AI HTTP.

Uses an explicitly supplied local nginx executable and the current successful
check_chat_streams.py run. Windows paths/temp files are adapted in a unique test
directory; routing, forwarding, buffering and timeouts are unchanged.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import socket
import subprocess
import time
import uuid
import isolated_evidence_build as B

ROOT = Path(__file__).resolve().parents[1]


def check(nginx, frontend, compiled):
    proof = json.loads((compiled / 'result.json').read_text(encoding='utf-8'))
    if proof['status'] != 'PASS':
        raise ValueError('Expected successful current Java regression')

    def verify_inputs():
        for name, digest in proof['inputHashes'].items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise ValueError('Compiled Java inputs changed')
    verify_inputs()
    config = (frontend / 'deploy/nginx.conf').read_text(encoding='utf-8')
    config_hash = hashlib.sha256(config.encode()).hexdigest()
    work = ROOT / 'target/chat-deploy-20261211/proxy-runs' / uuid.uuid4().hex
    work.mkdir(parents=True)
    (work / 'logs').mkdir()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0));port = sock.getsockname()[1]
    ready = work / 'upstream-port'
    plan = json.loads((ROOT / B.PLAN).read_text(encoding='utf-8'))
    cp = os.pathsep.join([str(compiled / 'classes'), str(ROOT / 'src/test/resources'),
                         *[str(B.M2 / item['name']) for item in plan['dependencies']]])
    jargs = ['-cp', cp, 'IsolatedStreamChatSmoke', str(work / 'http.json'),
             'http://127.0.0.1:' + str(port), str(ready)]
    (work / 'java.args').write_bytes(B.argfile([v.replace('\\', '/') for v in jargs]))
    hidden = subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0
    nginx_process = None
    with (work / 'java.log').open('w', encoding='utf-8') as java_log, (work / 'nginx.log').open('w', encoding='utf-8') as nginx_log:
        java = subprocess.Popen([str(B.JDK / 'bin/java.exe'), '@' + str(work / 'java.args')],
            cwd=work, env=B.environment(), stdout=java_log, stderr=java_log, creationflags=hidden)
        try:
            deadline = time.monotonic() + 30
            while not ready.exists():
                if java.poll() is not None or time.monotonic() > deadline:
                    raise RuntimeError('Java upstream failed to start')
                time.sleep(0.05)
            upstream = int(ready.read_text())
            if not 1 <= upstream <= 65535:
                raise ValueError('Invalid upstream port')
            adapted = config.replace('listen 8080;', f'listen 127.0.0.1:{port};')
            adapted = adapted.replace('worker_processes auto;', 'worker_processes 1;')
            adapted = adapted.replace('http://api:8080', 'http://127.0.0.1:' + str(upstream))
            adapted = adapted.replace('/etc/nginx/mime.types', (nginx.parent / 'conf/mime.types').as_posix())
            adapted = adapted.replace('/usr/share/nginx/html', (frontend / 'build').as_posix())
            adapted = adapted.replace('/dev/stderr', (work / 'nginx-error.log').as_posix())
            for name in ('nginx.pid', 'client_temp', 'proxy_temp', 'fastcgi_temp', 'uwsgi_temp', 'scgi_temp'):
                adapted = adapted.replace('/tmp/' + name, (work / name).as_posix())
            path = work / 'nginx.conf';path.write_text(adapted, encoding='utf-8')
            args = [str(nginx), '-p', work.as_posix() + '/', '-c', str(path)]
            subprocess.run([*args, '-t'], stdout=nginx_log, stderr=nginx_log, timeout=10, check=True, creationflags=hidden)
            nginx_process = subprocess.Popen(args, cwd=work, stdout=nginx_log, stderr=nginx_log, creationflags=hidden)
            deadline = time.monotonic() + 5
            while True:
                try:
                    with socket.create_connection(('127.0.0.1', port), timeout=0.2): break
                except OSError:
                    if time.monotonic() > deadline: raise RuntimeError('nginx failed to start')
                    time.sleep(0.05)
            Path(str(ready) + '.go').write_text('ready')
            if java.wait(timeout=90) != 0:
                raise RuntimeError('Proxy HTTP checks failed')
            result = json.loads((work / 'http.json').read_text())
            verify_inputs()
            if (frontend / 'deploy/nginx.conf').read_text(encoding='utf-8') != config:
                raise ValueError('Proxy input changed')
            result.update(nginxConfigSha256=config_hash, proxy='ACTUAL_NGINX_LOOPBACK', externalCalls=0)
            (work / 'result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
            print(json.dumps(result));print('Results:',work)
        finally:
            if nginx_process is not None:
                subprocess.run([str(nginx), '-p', work.as_posix()+'/', '-c', str(work/'nginx.conf'), '-s', 'quit'],
                    stdout=nginx_log, stderr=nginx_log, timeout=10, creationflags=hidden)
                try: nginx_process.wait(timeout=10)
                except subprocess.TimeoutExpired: nginx_process.terminate()
            if java.poll() is None:
                java.terminate();java.wait(timeout=10)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--nginx',type=Path,required=True)
    parser.add_argument('--frontend',type=Path,required=True)
    parser.add_argument('--compiled-run',type=Path,required=True)
    args=parser.parse_args()
    check(args.nginx.resolve(),args.frontend.resolve(),args.compiled_run.resolve())
