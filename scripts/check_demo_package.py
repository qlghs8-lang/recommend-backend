"""Test a sanitized executable JAR with temporary H2, demo secrets and real nginx.

No user database or provider key is used. Requires a JAR built with
deploy/application.properties, a same-origin frontend build, and local nginx.
"""
import argparse
import hashlib
import json
from pathlib import Path
import socket
import subprocess
import time
import urllib.request
import uuid
import zipfile
import os
import demo
import isolated_evidence_build as B

ROOT = Path(__file__).resolve().parents[1]


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0));return sock.getsockname()[1]


def check(jar, nginx, frontend):
    with zipfile.ZipFile(jar) as archive:
        if archive.read('BOOT-INF/classes/application.properties') != (ROOT/'deploy/application.properties').read_bytes():
            raise ValueError('Expected sanitized deployment configuration in the JAR')
    config = (frontend/'deploy/nginx.conf').read_text(encoding='utf-8')
    work=ROOT/'target/chat-deploy-20261211/package-runs'/uuid.uuid4().hex
    work.mkdir(parents=True);(work/'logs').mkdir()
    port,upstream=free_port(),free_port()
    demo.initialize(work,frontend,port)
    _,private=demo.settings(work)
    adapted=config.replace('listen 8080;',f'listen 127.0.0.1:{port};').replace('worker_processes auto;','worker_processes 1;')
    adapted=adapted.replace('http://api:8080',f'http://127.0.0.1:{upstream}')
    adapted=adapted.replace('/etc/nginx/mime.types',(nginx.parent/'conf/mime.types').as_posix())
    adapted=adapted.replace('/usr/share/nginx/html',(frontend/'build').as_posix())
    adapted=adapted.replace('/dev/stderr',(work/'nginx-error.log').as_posix())
    for name in ('nginx.pid','client_temp','proxy_temp','fastcgi_temp','uwsgi_temp','scgi_temp'):
        adapted=adapted.replace('/tmp/'+name,(work/name).as_posix())
    conf=work/'nginx.conf';conf.write_text(adapted,encoding='utf-8')
    plan=json.loads((ROOT/B.PLAN).read_text())
    h2=[B.M2/item['name'] for item in plan['dependencies'] if item['name'].startswith('com/h2database/h2/')]
    if len(h2)!=1:raise ValueError('Expected one cached H2 test driver')
    env=demo.environment();env.update(SPRING_PROFILES_ACTIVE='demo',
        DEMO_SECRETS_LOCATION='configtree:'+private.as_posix()+'/',
        SPRING_DATASOURCE_URL='jdbc:h2:mem:deployment;MODE=MySQL;DB_CLOSE_DELAY=-1',
        SPRING_DATASOURCE_USERNAME='sa',SPRING_DATASOURCE_DRIVER_CLASS_NAME='org.h2.Driver',
        SERVER_ADDRESS='127.0.0.1',SERVER_PORT=str(upstream),APP_UPLOAD_DIR=(work/'uploads').as_posix(),
        AI_ENABLED='false',AI_MODEL='')
    command=[str(B.JDK/'bin/java.exe'),'-Dloader.path='+str(h2[0]),'-cp',str(jar),
             'org.springframework.boot.loader.launch.PropertiesLauncher']
    hidden=subprocess.CREATE_NO_WINDOW if os.name=='nt' else 0
    proxy=None
    with (work/'app.log').open('w') as log,(work/'nginx.log').open('w') as nlog:
        app=subprocess.Popen(command,cwd=work,env=env,stdout=log,stderr=log,creationflags=hidden)
        try:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            deadline=time.monotonic()+70
            while True:
                try:
                    with opener.open(f'http://127.0.0.1:{upstream}/api/health/ready',timeout=2) as response:
                        if response.status==200:break
                except Exception:pass
                if app.poll() is not None or time.monotonic()>deadline:
                    raise RuntimeError('Packaged application startup failed; see '+str(work/'app.log'))
                time.sleep(0.1)
            args=[str(nginx),'-p',work.as_posix()+'/', '-c',str(conf)]
            subprocess.run([*args,'-t'],stdout=nlog,stderr=nlog,timeout=10,check=True,creationflags=hidden)
            proxy=subprocess.Popen(args,cwd=work,stdout=nlog,stderr=nlog,creationflags=hidden)
            deadline=time.monotonic()+5
            while True:
                try:
                    with socket.create_connection(('127.0.0.1',port),timeout=0.2):break
                except OSError:
                    if time.monotonic()>deadline:raise RuntimeError('nginx startup failed')
                    time.sleep(0.05)
            result=demo.verify(work)
            result.update(runtime='EXECUTABLE_JAR_H2_ACTUAL_NGINX',jarSha256=hashlib.sha256(jar.read_bytes()).hexdigest(),
                          nginxConfigSha256=hashlib.sha256(config.encode()).hexdigest())
            (work/'result.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
            print(json.dumps(result));print('Results:',work)
        finally:
            if proxy is not None:
                subprocess.run([str(nginx),'-p',work.as_posix()+'/', '-c',str(conf),'-s','quit'],
                    stdout=nlog,stderr=nlog,timeout=10,creationflags=hidden)
                try:proxy.wait(timeout=10)
                except subprocess.TimeoutExpired:proxy.terminate()
            if app.poll() is None:app.terminate();app.wait(timeout=15)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--jar',type=Path,required=True)
    parser.add_argument('--nginx',type=Path,required=True)
    parser.add_argument('--frontend',type=Path,required=True)
    args=parser.parse_args()
    check(args.jar.resolve(),args.nginx.resolve(),args.frontend.resolve())
