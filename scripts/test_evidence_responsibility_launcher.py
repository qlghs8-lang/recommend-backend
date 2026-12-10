"""Exercise only a synthetic Maven stub in Windows PowerShell/pwsh; never inherit evaluation credentials."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class EvidenceLauncherTest(unittest.TestCase):
    def invoke(self, shell, *, run=False, state='READY_FOR_EXPLICIT_RUN', fail_live=False):
        folder = Path(tempfile.mkdtemp(prefix='evidence-launcher-', dir=ROOT/'target')) / 'fixture & project'
        (folder/'scripts').mkdir(parents=True)
        shutil.copy2(ROOT/'scripts/run_evidence_responsibility.ps1', folder/'scripts')
        (folder/'maven_stub.py').write_text('''import json,os,sys
from pathlib import Path
p=Path('invocations.json');rows=json.loads(p.read_text()) if p.exists() else []
live=any('evidenceResponsibilityV1=true' in arg for arg in sys.argv)
rows.append(dict(live=live));p.write_text(json.dumps(rows))
out=Path('target/evidence-responsibility-live-20261129');out.mkdir(parents=True,exist_ok=True)
(out/'readiness.json').write_text(json.dumps(dict(protocol='EVIDENCE_RESPONSIBILITY_LIVE_V1',status=os.environ['STUB_STATE'],keyRead=False,providerCalls=0,qualityAccepted=False)))
print('synthetic JVM warning',file=sys.stderr)
if live and os.environ.get('CHAT_EVAL_OPENAI_API_KEY')!='synthetic-evaluation-secret':sys.exit(8)
if live and os.environ.get('EVIDENCE_EVAL_LIVE_LAUNCH')!='EVIDENCE_RESPONSIBILITY_V1_EXPLICIT':sys.exit(9)
sys.exit(5 if live and os.environ.get('STUB_FAIL_LIVE')=='1' else 0)
''', encoding='utf-8')
        (folder/'mvnw.cmd').write_text('@echo off\n"'+sys.executable+'" "%~dp0maven_stub.py" %*\nexit /b %ERRORLEVEL%\n', encoding='ascii')
        driver='''$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
$original = (Get-Location).Path
function Read-Host {
    param([string]$Prompt,[switch]$AsSecureString)
    if ($env:STUB_ALLOW_PROMPT -ne '1') { throw 'Unexpected key prompt' }
    return ConvertTo-SecureString 'synthetic-evaluation-secret' -AsPlainText -Force
}
$failed = $false
try { & (Join-Path $PSScriptRoot 'scripts/run_evidence_responsibility.ps1') MODE }
catch { $failed = $true; 'controlled failure: ' + $_.Exception.Message }
if (Test-Path Env:CHAT_EVAL_OPENAI_API_KEY) { throw 'Temporary key was not removed' }
if (Test-Path Env:EVIDENCE_EVAL_LIVE_LAUNCH) { throw 'Launch marker was not removed' }
if ((Get-Location).Path -ne $original) { throw 'Working directory not restored' }
if ($ErrorActionPreference -ne 'Stop' -or $PSNativeCommandUseErrorActionPreference -ne $true) { throw 'Caller preference changed' }
'cleanup-verified'
if ($failed) { exit 1 }
'''.replace('MODE', '-Run' if run else '')
        (folder/'driver.ps1').write_text(driver, encoding='utf-8-sig')
        # Explicit allowlist: no real key/model/ceiling is read or copied into the stub child.
        env={name:os.environ[name] for name in ('SYSTEMROOT','WINDIR','COMSPEC','TEMP','TMP','PATH','PATHEXT','USERPROFILE') if name in os.environ}
        env.update(STUB_STATE=state, STUB_ALLOW_PROMPT='1' if run and state=='READY_FOR_EXPLICIT_RUN' else '0', STUB_FAIL_LIVE='1' if fail_live else '0')
        result=subprocess.run([shell,'-NoProfile','-NonInteractive','-ExecutionPolicy','Bypass','-File',str(folder/'driver.ps1')],
                              env=env,capture_output=True,text=True,timeout=30)
        output=result.stdout+result.stderr
        self.assertIn('cleanup-verified',output)
        self.assertNotIn('synthetic-evaluation-secret',output)
        self.assertTrue((folder/'invocations.json').is_file(),output)
        return result.returncode,json.loads((folder/'invocations.json').read_text())

    def shells(self):
        hosts=[p for name in ('powershell.exe','pwsh.exe') if (p:=shutil.which(name))]
        self.assertTrue(hosts,'Windows PowerShell host required')
        return hosts

    def test_default_preflight_never_prompts_or_enables_live(self):
        for host in self.shells():
            with self.subTest(host=host):
                code,rows=self.invoke(host)
                self.assertEqual(0,code);self.assertEqual([{'live':False}],rows)

    def test_explicit_run_uses_and_cleans_only_a_synthetic_temporary_key(self):
        for host in self.shells():
            with self.subTest(host=host):
                code,rows=self.invoke(host,run=True)
                self.assertEqual(0,code);self.assertEqual([{'live':False},{'live':True}],rows)

    def test_stale_readiness_blocks_before_prompt_or_second_invocation(self):
        for host in self.shells():
            with self.subTest(host=host):
                code,rows=self.invoke(host,run=True,state='PRICE_REVIEW_REQUIRED')
                self.assertEqual(1,code);self.assertEqual([{'live':False}],rows)

    def test_failed_live_stub_is_reported_without_automatic_retry(self):
        for host in self.shells():
            with self.subTest(host=host):
                code,rows=self.invoke(host,run=True,fail_live=True)
                self.assertEqual(1,code);self.assertEqual([{'live':False},{'live':True}],rows)


if __name__=='__main__':
    unittest.main()
