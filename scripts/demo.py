"""Local single-host demo: init, check, up, verify, down. Never prints credentials."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
SECRET_NAMES = ('JWT_SECRET', 'spring.datasource.password', 'mysql-root-password',
                'app.demo.password', 'app.ai.api-key')
ENV_NAMES = {'DEMO_PORT', 'FRONTEND_CONTEXT', 'DEMO_SECRETS_DIR', 'AI_ENABLED', 'AI_MODEL'}


def initialize(state, frontend, port):
    if not 1024 <= port <= 65535 or not (frontend / 'Dockerfile').is_file():
        raise ValueError('Expected a frontend Docker checkout and an unprivileged TCP port')
    state.mkdir(parents=True, exist_ok=True)
    envfile, private = state / '.env.demo', state / '.demo-secrets'
    if envfile.exists() or private.exists():
        raise ValueError('Demo state already exists; initialization never overwrites it')
    paths = [str(frontend.resolve()).replace('\\', '/'), str(private.resolve()).replace('\\', '/')]
    if any(any(c in p for c in "'$\r\n") for p in paths):
        raise ValueError('Unsupported path characters')
    private.mkdir(mode=0o700)
    for name in SECRET_NAMES:
        # All generated values are local demo credentials. No existing key is imported.
        value = '' if name == 'app.ai.api-key' else 'Demo' + secrets.token_hex(24)
        with (private / name).open('x', encoding='utf-8') as output:
            output.write(value)
        os.chmod(private / name, 0o600)
    with envfile.open('x', encoding='utf-8') as output:
        output.write(f"DEMO_PORT={port}\nFRONTEND_CONTEXT='{paths[0]}'\nDEMO_SECRETS_DIR='{paths[1]}'\nAI_ENABLED=false\nAI_MODEL=\n")


def settings(state):
    values = {}
    for line in (state / '.env.demo').read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if not line or line.startswith('#'):
            continue
        key, value = line.split('=', 1)
        if key not in ENV_NAMES or key in values:
            raise ValueError('Unexpected or duplicate demo setting')
        values[key] = value.strip().strip("'")
    if set(values) != ENV_NAMES or values['AI_ENABLED'] not in ('true', 'false'):
        raise ValueError('Invalid demo settings')
    port = int(values['DEMO_PORT'])
    if not 1024 <= port <= 65535:
        raise ValueError('Invalid demo port')
    if values['AI_MODEL'] and not re.fullmatch(r'[a-zA-Z0-9._:-]{1,100}', values['AI_MODEL']):
        raise ValueError('Invalid model name')
    private = Path(values['DEMO_SECRETS_DIR'])
    if not private.is_absolute():
        private = ROOT / 'deploy' / private
    for name in SECRET_NAMES:
        path = private / name
        if not path.is_file() or path.is_symlink():
            raise ValueError('Missing demo secret file')
        if name != 'app.ai.api-key' and path.stat().st_size < 32:
            raise ValueError('Incomplete demo credential')
    if values['AI_ENABLED'] == 'true' and (not values['AI_MODEL'] or (private / 'app.ai.api-key').stat().st_size == 0):
        raise ValueError('Enabled AI requires a server-side key file and explicit model')
    return values, private


def environment():
    # Do not inherit provider credentials, Spring overrides, Compose overrides or AI enablement.
    names = ('PATH', 'SystemRoot', 'WINDIR', 'TEMP', 'TMP', 'USERPROFILE', 'HOME', 'HOMEDRIVE',
             'HOMEPATH', 'APPDATA', 'LOCALAPPDATA', 'ProgramFiles', 'ProgramData')
    return {key: os.environ[key] for key in names if key in os.environ}


def compose(state, project, args, *, capture=False, timeout=120):
    if not re.fullmatch(r'recommend-demo(?:-[a-z0-9-]{1,40})?', project):
        raise ValueError('Expected a dedicated recommend-demo project name')
    command = ['docker', 'compose', '--project-name', project, '--env-file', str(state / '.env.demo'),
               '--file', str(ROOT / 'deploy/compose.yaml'), *args]
    return subprocess.run(command, cwd=ROOT, env=environment(), check=True,
                          capture_output=capture, text=True, encoding='utf-8', timeout=timeout)


def check(state, project):
    settings(state)
    model = json.loads(compose(state, project, ['config', '--format', 'json'], capture=True).stdout)
    services = model['services']
    if set(services) != {'db', 'api', 'web'} or any(services[n].get('ports') for n in ('db', 'api')):
        raise ValueError('Unexpected demo topology')
    ports = services['web']['ports']
    if len(ports) != 1 or ports[0]['host_ip'] != '127.0.0.1':
        raise ValueError('Demo must bind only to loopback')
    if services['api']['environment']['SPRING_PROFILES_ACTIVE'] != 'demo':
        raise ValueError('Expected explicit demo profile')
    if any(services[n]['build'].get('secrets') or services[n]['build'].get('args') for n in ('api', 'web')):
        raise ValueError('Demo builds must not receive runtime credentials')
    return dict(status='PASS', services=3, loopbackOnly=True, secretsInBuild=False)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def verify(state):
    values, private = settings(state)
    base = 'http://127.0.0.1:' + values['DEMO_PORT']
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())
    count = 0

    def request(method, path, expected, data=None, token=None):
        nonlocal count
        headers = {'Content-Type': 'application/json', 'Origin': base}
        if token:
            headers['Authorization'] = 'Bearer ' + token
        req = urllib.request.Request(base + path, method=method, headers=headers,
                                     data=None if data is None else json.dumps(data).encode())
        try:
            response = client.open(req, timeout=8)
        except urllib.error.HTTPError as error:
            response = error
        with response:
            body = response.read(131073)
            count += 1
            if response.status != expected or len(body) > 131072:
                raise ValueError('Demo HTTP check failed: ' + method + ' ' + path)
            return body

    index = request('GET', '/', 200)
    if b'<html' not in index or request('GET', '/chat', 200) != index or request('GET', '/login', 200) != index:
        raise ValueError('SPA route fallback failed')
    request('GET', '/static/missing-file.js', 404)
    if json.loads(request('GET', '/api/health/ready', 200)) != {'status': 'UP'}:
        raise ValueError('Application is not ready')
    request('GET', '/api/chat/rooms', 401)
    # Only this deliberately generated demo password is read. No provider key is accessed.
    password = (private / 'app.demo.password').read_text(encoding='utf-8')
    request('POST', '/login', 401, {'email': 'demo@example.invalid', 'password': 'wrong-demo-password'})
    tokens = [json.loads(request('POST', '/login', 200, {'email': name + '@example.invalid', 'password': password}))['token']
              for name in ('demo', 'other')]
    request('GET', '/contents/trending', 200, token=tokens[0])
    request('GET', '/user/me', 200, token=tokens[0])
    room = json.loads(request('POST', '/api/chat/rooms', 201, token=tokens[0]))['id']
    try:
        path = f'/api/chat/rooms/{room}/messages'
        request('GET', path, 200, token=tokens[0]);request('GET', path, 404, token=tokens[1])
        request('DELETE', f'/api/chat/rooms/{room}', 404, token=tokens[1])
        if values['AI_ENABLED'] == 'false':
            request('POST', path, 503, {'message': 'SF 영화 추천해줘'}, tokens[0])
            request('POST', f'/api/chat/rooms/{room}/streams/00000000-0000-4000-8000-000000000001',
                    503, {'message': 'SF 영화 추천해줘'}, tokens[0])
            if json.loads(request('GET', path, 200, token=tokens[0]))['messages']:
                raise ValueError('Disabled AI must not save a turn')
    finally:
        request('DELETE', f'/api/chat/rooms/{room}', 204, token=tokens[0])
    return dict(status='PASS', httpRequests=count, externalProviderCalls=0,
                actualGeneration='NOT_RUN', aiEnabled=values['AI_ENABLED'] == 'true')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('init', 'check', 'up', 'verify', 'down'))
    parser.add_argument('--state-dir', type=Path, default=ROOT / 'deploy')
    parser.add_argument('--frontend', type=Path, default=ROOT.parent / 'recommend-front')
    parser.add_argument('--port', type=int, default=8088)
    parser.add_argument('--project', default='recommend-demo')
    args = parser.parse_args();state=args.state_dir.resolve()
    try:
        if args.command == 'init':
            initialize(state, args.frontend.resolve(), args.port)
            print('Created local demo state; credentials were not printed.')
        elif args.command == 'check': print(json.dumps(check(state, args.project)))
        elif args.command == 'up':
            check(state, args.project)
            compose(state, args.project, ['up', '-d', '--build', '--wait', '--wait-timeout', '240'], timeout=1200)
        elif args.command == 'verify': print(json.dumps(verify(state)))
        else: compose(state, args.project, ['down'], timeout=90)
        return 0
    except (ValueError, OSError, subprocess.SubprocessError, KeyError):
        # Never print HTTP bodies, tokens, secret contents or a resolved environment.
        print('Demo command failed. Check local prerequisites/settings and service status; credentials are not shown.')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
