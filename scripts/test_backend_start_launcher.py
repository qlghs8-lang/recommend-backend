"""Private-environment launcher regression: fake Maven only, no real credentials/DB/API."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from xml.sax.saxutils import quoteattr

ROOT = Path(__file__).resolve().parents[1]
KEY = "synthetic-jwt-key-at-least-thirty-two-bytes-&-literal"


class BackendStartLauncherTest(unittest.TestCase):
    def setUp(self):
        base = ROOT / "target/backend-launcher-fixtures"
        base.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=base, prefix="private-launch-")
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.project = self.work / "workspace with spaces" / "recommend"
        (self.project / "scripts").mkdir(parents=True)
        self.launches = self.project.parent / ".metadata/.plugins/org.eclipse.debug.core/.launches"
        self.launches.mkdir(parents=True)
        text = (ROOT / "scripts/start_backend_with_user_env.ps1").read_text(encoding="utf-8-sig")
        # Replace just the Windows User registry lookup; no genuine user credentials enter this fixture.
        text = text.replace("[Environment]::GetEnvironmentVariable($name,'User')", "(Get-TestUserSetting $name)")
        (self.project / "scripts/start_backend_with_user_env.ps1").write_text(text, encoding="utf-8-sig")
        (self.project / "mvnw.cmd").write_text('@echo off\npython probe.py\nexit /b %STUB_EXIT%\n', encoding="ascii")
        (self.project / "probe.py").write_text(
            "import os,json\nfrom pathlib import Path\nPath('called.json').write_text(json.dumps({'jwtMatches':os.environ.get('JWT_SECRET')==os.environ.get('EXPECTED_JWT')}))\n", encoding="utf-8")
        self.shells = [s for s in [shutil.which("powershell.exe"), shutil.which("pwsh.exe")] if s]
        self.assertTrue(self.shells)

    def launch(self, name="good.launch", key=KEY, main="com.example.recommend.RecommendApplication", project="recommend"):
        p = self.launches / name
        p.write_text('<launchConfiguration type="org.springframework.ide.eclipse.boot.launch">'
            '<stringAttribute key="org.eclipse.jdt.launching.PROJECT_ATTR" value=' + quoteattr(project) + '/>'
            '<stringAttribute key="org.eclipse.jdt.launching.MAIN_TYPE" value=' + quoteattr(main) + '/>'
            '<mapAttribute key="org.eclipse.debug.core.environmentVariables"><mapEntry key="JWT_SECRET" value=' + quoteattr(key) + '/></mapAttribute></launchConfiguration>', encoding="utf-8")
        return p

    def run_case(self, *, process_key=None, check=False, failure=False, selected=None):
        for shell in self.shells:
            called = self.project / "called.json"
            if called.exists():
                called.unlink()
            env = os.environ.copy()
            for name in list(env):
                if any(t in name.upper() for t in ["KEY", "TOKEN", "PASSWORD", "SECRET"]) or name.upper() == "PSMODULEPATH":
                    env.pop(name, None)
            env.update(STUB_EXIT="7" if failure else "0", EXPECTED_JWT=process_key or KEY)
            if process_key:
                env["JWT_SECRET"] = process_key
            arguments = "-CheckOnly" if check else ""
            if selected:
                arguments += " -EclipseLaunchPath '" + str(selected).replace("'", "''") + "'"
            driver = self.work / "driver.ps1"
            driver.write_text("""$ErrorActionPreference='Stop'
function Get-TestUserSetting { param($Name) return $null }
$original=$env:JWT_SECRET;$location=(Get-Location).Path;$failed=$false
try { & (Join-Path $PSScriptRoot 'workspace with spaces/recommend/scripts/start_backend_with_user_env.ps1') ARGUMENTS }
catch {$failed=$true;Write-Output ('SAFE_ERROR: '+$_.Exception.Message)}
if($env:JWT_SECRET -cne $original){throw 'JWT environment was not restored'}
if((Get-Location).Path -ne $location){throw 'Location was not restored'}
Write-Output ('DRIVER_FAILED='+$failed)
""".replace("ARGUMENTS", arguments), encoding="utf-8-sig")
            result = subprocess.run([shell, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(driver)],
                cwd=self.work, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=30)
            output = result.stdout + result.stderr
            self.assertEqual(result.returncode, 0, output)
            self.assertNotIn(KEY, output)
            self.assertNotIn("other-synthetic-key", output)
            yield output, json.loads(called.read_text()) if called.exists() else None

    def test_matching_launch_reuses_key_in_child_without_exposing_or_retaining_it(self):
        self.launch()
        self.launch("wrong-main.launch", main="com.example.demo.RecommendApplication", key="wrong")
        for output, called in self.run_case():
            self.assertIn("DRIVER_FAILED=False", output)
            self.assertTrue(called["jwtMatches"])

    def test_wrong_main_and_wrong_project_are_not_accepted(self):
        self.launch(main="com.example.demo.RecommendApplication")
        self.launch("wrong-project.launch", project="other")
        for output, called in self.run_case():
            self.assertIn("JWT_SECRET is missing", output)
            self.assertIsNone(called)

    def test_conflicting_valid_launch_keys_fail_without_choosing_or_starting(self):
        self.launch()
        self.launch("second.launch", key="other-synthetic-key-at-least-thirty-two-bytes")
        for output, called in self.run_case():
            self.assertIn("different JWT settings", output)
            self.assertIsNone(called)

    def test_existing_process_key_does_not_require_launch_access(self):
        for output, called in self.run_case(process_key=KEY, selected=self.work / "nonexistent.launch"):
            self.assertIn("DRIVER_FAILED=False", output)
            self.assertTrue(called["jwtMatches"])

    def test_check_only_reports_missing_key_without_starting(self):
        for output, called in self.run_case(check=True):
            self.assertIn("JWT configured=False", output)
            self.assertIn("DRIVER_FAILED=False", output)
            self.assertIsNone(called)

    def test_invalid_length_stops_before_maven(self):
        self.launch(key="short")
        for output, called in self.run_case():
            self.assertIn("shorter than 32", output)
            self.assertIsNone(called)

    def test_child_failure_still_restores_secret_and_location(self):
        self.launch()
        for output, called in self.run_case(failure=True):
            self.assertIn("DRIVER_FAILED=True", output)
            self.assertTrue(called["jwtMatches"])

    def test_dtd_is_rejected_without_resolving_external_content(self):
        path = self.launch()
        path.write_text('<!DOCTYPE launchConfiguration [<!ENTITY x SYSTEM "file:///invalid">]><launchConfiguration>&x;</launchConfiguration>', encoding="utf-8")
        for output, called in self.run_case(selected=path):
            self.assertIn("Cannot read a valid matching Eclipse launch", output)
            self.assertIsNone(called)


if __name__ == "__main__":
    unittest.main()
