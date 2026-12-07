"""Offline tests of the actual Dockerfile download/install RUN commands."""

import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
DOCKERFILE = (ROOT / "Dockerfile").read_text()
RUNS = [line[4:] for line in DOCKERFILE.replace("\\\n", "").splitlines()
        if line.startswith("RUN ")]
CLI_RUN = next(command for command in RUNS if "--strict cf-cli.sha256" in command)
PLUGIN_RUN = next(command for command in RUNS if "--strict sha256sums" in command)

STUB = """#!/usr/bin/env python3
import os
from pathlib import Path
import sys

command = Path(sys.argv[0]).name
if command == 'curl':
    args = sys.argv[1:]
    for flag in ['--fail', '--show-error', '--silent', '--location']:
        assert flag in args, flag
    for flag in ['--proto', '--proto-redir']:
        assert args[args.index(flag) + 1] == '=https', flag
    target = Path(args[args.index('-o') + 1])
    if target.name == os.environ.get('FAIL_DOWNLOAD'):
        sys.exit(22)
    data = b'verified ' + target.name.encode()
    if target.name == os.environ.get('TAMPER_DOWNLOAD'):
        data += b' tampered'
    target.write_bytes(data)
else:
    with open(os.environ['EXECUTION_LOG'], 'a') as output:
        output.write(command + ' ' + ' '.join(sys.argv[1:]) + '\\n')
"""


class DownloadIntegrityTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.bin = self.directory / "bin"
        self.bin.mkdir()
        self.plugins = self.directory / "cf-plugins"
        self.plugins.mkdir()
        self.log = self.directory / "executions.log"
        self.env = dict(os.environ, PATH=f"{self.bin}:{os.environ['PATH']}",
                        EXECUTION_LOG=str(self.log))
        for command in ["curl", "tar", "cf"]:
            stub = self.bin / command
            stub.write_text(STUB)
            stub.chmod(0o755)
        self.write_manifest("cf-cli.sha256", self.directory / "cf-cli.sha256")
        self.write_manifest("plugins.sha256", self.plugins / "sha256sums")

    def write_manifest(self, name, destination):
        lines = []
        for line in (ROOT / "checksums" / name).read_text().splitlines():
            digest, filename = line.split()
            self.assertRegex(digest, r"^[0-9a-f]{64}$")
            self.assertEqual(Path(filename).name, filename)
            fixture_digest = hashlib.sha256(b"verified " + filename.encode()).hexdigest()
            lines.append(f"{fixture_digest}  {filename}\n")
        destination.write_text("".join(lines))

    def run_install(self, command, **env):
        is_plugin_install = command == PLUGIN_RUN
        command = command.replace("/tmp/cf-plugins", str(self.plugins))
        command = command.replace("/tmp/cf-cli", str(self.directory / "cf-cli"))
        # Evaluate the real ARG defaults, including URLs using preceding versions.
        defaults = "\n".join("export " + line[4:] for line in DOCKERFILE.splitlines()
                             if line.startswith("ARG "))
        return subprocess.run(["bash", "-o", "pipefail", "-c", defaults + "\n" + command],
                              cwd=self.plugins if is_plugin_install else self.directory,
                              env=dict(self.env, **env), capture_output=True, text=True)

    def executions(self):
        return self.log.read_text().splitlines() if self.log.exists() else []

    def test_cli_matching_checksum_allows_extraction(self):
        result = self.run_install(CLI_RUN)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual([line.split()[0] for line in self.executions()], ["tar", "cf"])

    def test_cli_mismatch_prevents_extraction_and_execution(self):
        result = self.run_install(CLI_RUN, TAMPER_DOWNLOAD="cf-cli.tgz")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.executions(), [])

    def test_cli_http_failure_prevents_extraction(self):
        result = self.run_install(CLI_RUN, FAIL_DOWNLOAD="cf-cli.tgz")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.executions(), [])

    def test_matching_plugin_checksums_allow_local_installations(self):
        result = self.run_install(PLUGIN_RUN)
        self.assertEqual(result.returncode, 0, result.stderr)
        commands = self.executions()
        self.assertEqual(len(commands), 4)
        for command in commands[:3]:
            self.assertTrue(command.startswith(f"cf install-plugin {self.plugins}/"), command)
        self.assertEqual(commands[-1], "cf plugins")

    def test_any_plugin_mismatch_prevents_all_plugin_execution(self):
        for filename in ["multiapps-plugin", "CreateServicePushPlugin", "html5-plugin"]:
            with self.subTest(filename=filename):
                result = self.run_install(PLUGIN_RUN, TAMPER_DOWNLOAD=filename)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.executions(), [])

    def test_any_plugin_http_failure_prevents_all_plugin_execution(self):
        for filename in ["multiapps-plugin", "CreateServicePushPlugin", "html5-plugin"]:
            with self.subTest(filename=filename):
                result = self.run_install(PLUGIN_RUN, FAIL_DOWNLOAD=filename)
                self.assertNotEqual(result.returncode, 0)
                self.assertEqual(self.executions(), [])

    def test_malformed_manifest_prevents_plugin_execution(self):
        (self.plugins / "sha256sums").write_text("not a checksum\n")
        result = self.run_install(PLUGIN_RUN)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.executions(), [])

    def test_all_expected_artifacts_are_pinned(self):
        cli_names = [line.split()[1] for line in (ROOT / "checksums/cf-cli.sha256").read_text().splitlines()]
        plugin_names = [line.split()[1] for line in (ROOT / "checksums/plugins.sha256").read_text().splitlines()]
        self.assertEqual(cli_names, ["cf-cli.tgz"])
        self.assertEqual(plugin_names, ["multiapps-plugin", "CreateServicePushPlugin", "html5-plugin"])
        self.assertNotIn("packages.cloudfoundry.org/stable", DOCKERFILE)
        self.assertNotIn("cf add-plugin-repo", DOCKERFILE)
        self.assertNotIn("cf install-plugin -r", DOCKERFILE)
        self.assertNotRegex(DOCKERFILE, r"ARG .*SHA256")


if __name__ == "__main__":
    unittest.main()
