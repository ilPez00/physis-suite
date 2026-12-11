#!/usr/bin/env python3
"""Tests for physis-suite. Run: python3 -m unittest discover -s tests -v"""

import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HELPER = ROOT / "bin" / "physis-suite"


class HelperTestCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.env = os.environ.copy()
        self.env["PHYSIS_SUITE_CONFIG_DIR"] = str(Path(self.tmp.name) / "config")
        self.env["PHYSIS_SUITE_DATA_DIR"] = str(Path(self.tmp.name) / "data")
        self.env["PHYSIS_SUITE_CACHE_DIR"] = str(Path(self.tmp.name) / "cache")
        self.env["PHYSIS_SUITE_PLUGIN_DIR"] = str(ROOT)

    def run_helper(self, *args, timeout=60):
        return subprocess.run(
            [sys.executable, str(HELPER), *args],
            capture_output=True,
            text=True,
            timeout=timeout,
            env=self.env,
        )

    def make_repo(self):
        repo = Path(self.tmp.name) / "repo"
        (repo / "src").mkdir(parents=True)
        (repo / "src" / "a.rs").write_text("pub fn alpha(x: i32) -> i32 { x + 1 }\n\npub fn beta(x: i32) -> i32 { alpha(x) * 2 }\n")
        (repo / "src" / "b.py").write_text("def gamma(x):\n    return x + 1\n\ndef delta(x):\n    return gamma(x) * 2\n")
        (repo / "README.md").write_text("# fixture\n")
        return repo


class TestHelper(HelperTestCase):
    def test_status_json(self):
        r = self.run_helper("status", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(set(data), {"ok", "data", "error", "generated_at"})
        self.assertTrue(data["ok"])
        self.assertTrue(data["data"]["ok"])
        names = {c["name"]: c for c in data["data"]["components"]}
        self.assertIn("physis", names)
        self.assertIn("vendor", names)
        self.assertIn("coherence", names)

    def test_world_counts(self):
        repo = self.make_repo()
        r = self.run_helper("world", str(repo), "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertTrue(data["ok"])
        self.assertTrue(data["data"]["ok"])
        self.assertGreaterEqual(data["data"]["world"]["files"], 3)
        self.assertGreater(data["data"]["world"]["entities"], 0)

    def test_gate_missing_claims(self):
        repo = self.make_repo()
        r = self.run_helper("gate", str(Path(self.tmp.name) / "nope.txt"), "--path", str(repo), "--json")
        self.assertEqual(r.returncode, 1)
        data = json.loads(r.stdout)
        self.assertFalse(data["ok"])
        self.assertEqual(data["data"]["verdict"], "invalid")

    def test_evidence_after_world(self):
        repo = self.make_repo()
        w = self.run_helper("world", str(repo), "--json")
        self.assertEqual(w.returncode, 0, w.stderr)
        e = self.run_helper("evidence", "--path", str(repo), "--json")
        self.assertEqual(e.returncode, 0, e.stderr)
        data = json.loads(e.stdout)
        self.assertTrue(data["ok"])
        self.assertTrue(data["data"]["ok"])
        self.assertGreaterEqual(data["data"]["count"], 1)

    def test_bundle_plan(self):
        r = self.run_helper("bundle")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("vendorable", r.stdout)

    def test_bundle_check_missing_is_failure(self):
        r = self.run_helper("bundle", "--check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("missing", r.stderr + r.stdout)

    def test_install_widgets(self):
        r = self.run_helper("install-widgets", "--dest", str(Path(self.tmp.name) / "widgets"))
        self.assertEqual(r.returncode, 0, r.stderr)
        files = list((Path(self.tmp.name) / "widgets").glob("*.owl"))
        self.assertEqual(len(files), 7)
        r2 = self.run_helper("install-widgets", "--dest", str(Path(self.tmp.name) / "widgets"))
        self.assertIn("installed 0", r2.stdout)


class TestBridge(HelperTestCase):
    def free_port(self):
        s = socket.socket()
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
        s.close()
        return port

    def test_bridge_auth_and_routes(self):
        repo = self.make_repo()
        port = self.free_port()
        cfg = Path(self.env["PHYSIS_SUITE_CONFIG_DIR"])
        cfg.mkdir(parents=True, exist_ok=True)
        token_file = cfg / "token"
        token_file.write_text("test-token\n")
        token_file.chmod(0o600)
        (cfg / "config.json").write_text(json.dumps({"world": str(repo)}))
        p = subprocess.Popen(
            [sys.executable, str(HELPER), "serve", "--host", "127.0.0.1", "--port", str(port), "--token-file", str(token_file)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=self.env,
        )
        def stop_bridge(proc):
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()

        self.addCleanup(stop_bridge, p)

        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/status", timeout=1
                ) as r:
                    if r.status == 200:
                        break
            except urllib.error.HTTPError as exc:
                if exc.code == 401:
                    break
            except Exception:
                time.sleep(0.1)
        else:
            p.kill()
            self.fail("bridge did not start")

        def get(path, token=None):
            req = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
            if token:
                req.add_header("Authorization", "Bearer " + token)
            return urllib.request.urlopen(req, timeout=10)

        with self.assertRaises(urllib.error.HTTPError) as ctx:
            get("/status")
        self.assertEqual(ctx.exception.code, 401)
        denied = json.loads(ctx.exception.read())
        self.assertEqual(set(denied), {"ok", "data", "error", "generated_at"})
        self.assertFalse(denied["ok"])

        with self.assertRaises(urllib.error.HTTPError) as ctx:
            get(f"/status?token=test-token")
        self.assertEqual(ctx.exception.code, 401)

        with get("/status", "test-token") as r:
            status = json.loads(r.read())
        self.assertTrue(status["ok"])

        with get(f"/world?path={repo}", "test-token") as r:
            world = json.loads(r.read())
        self.assertTrue(world["ok"])
        self.assertTrue(world["data"]["ok"])
        self.assertGreaterEqual(world["data"]["world"]["files"], 3)

        leak = Path(self.tmp.name) / "leak.html"
        with get(f"/world?path=/etc&export={leak}", "test-token") as r:
            hardened = json.loads(r.read())
        self.assertEqual(hardened["data"]["path"], str(repo))
        self.assertFalse(leak.exists())

        with get(f"/evidence?path={repo}", "test-token") as r:
            ev = json.loads(r.read())
        self.assertTrue(ev["ok"])
        self.assertTrue(ev["data"]["ok"])

    def test_lan_requires_tls(self):
        cfg = Path(self.env["PHYSIS_SUITE_CONFIG_DIR"])
        cfg.mkdir(parents=True, exist_ok=True)
        token_file = cfg / "token"
        token_file.write_text("test-token\n")
        token_file.chmod(0o600)
        r = subprocess.run(
            [
                sys.executable,
                str(HELPER),
                "serve",
                "--lan",
                "--port",
                str(self.free_port()),
                "--token-file",
                str(token_file),
            ],
            capture_output=True,
            text=True,
            timeout=5,
            env=self.env,
        )
        self.assertEqual(r.returncode, 2)
        self.assertIn("refusing plain HTTP", r.stderr)

    def test_token_file_private_and_logs_redact_query(self):
        cfg = Path(self.env["PHYSIS_SUITE_CONFIG_DIR"])
        cfg.mkdir(parents=True, exist_ok=True)
        port = self.free_port()
        token_file = cfg / "token"
        token_file.write_text("test-token\n")
        token_file.chmod(0o600)
        p = subprocess.Popen(
            [
                sys.executable,
                str(HELPER),
                "serve",
                "--host",
                "127.0.0.1",
                "--port",
                str(port),
                "--token-file",
                str(token_file),
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=self.env,
        )
        self.addCleanup(p.terminate)
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/status?token=leak-check",
                    headers={"Authorization": "Bearer test-token"},
                )
                with urllib.request.urlopen(req, timeout=1) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.1)
        else:
            p.kill()
            self.fail("bridge did not start")
        self.assertEqual(stat.S_IMODE(token_file.stat().st_mode), 0o600)
        p.terminate()
        out, err = p.communicate(timeout=3)
        self.assertNotIn("test-token", err)
        self.assertNotIn("leak-check", err)

    def test_phone_prefers_bridge_and_fails_when_bridge_down(self):
        repo = self.make_repo()
        cfg = Path(self.env["PHYSIS_SUITE_CONFIG_DIR"])
        cfg.mkdir(parents=True, exist_ok=True)
        p = None
        port = None
        for _ in range(20):
            port = self.free_port()
            (cfg / "config.json").write_text(
                json.dumps(
                    {
                        "world": str(repo),
                        "bridge": {"url": f"http://127.0.0.1:{port}", "token": "test-token"},
                        "prefer_bridge": True,
                    }
                )
            )
            (cfg / "token").write_text("test-token\n")
            (cfg / "token").chmod(0o600)
            p = subprocess.Popen(
                [
                    sys.executable,
                    str(HELPER),
                    "serve",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    str(port),
                    "--token-file",
                    str(cfg / "token"),
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                env=self.env,
            )
            time.sleep(0.2)
            if p.poll() is None:
                break
            p.kill()
            p.wait()
        else:
            self.fail("could not start bridge on a free port")
        self.addCleanup(p.terminate)
        deadline = time.time() + 10
        while time.time() < deadline:
            try:
                req = urllib.request.Request(
                    f"http://127.0.0.1:{port}/status",
                    headers={"Authorization": "Bearer test-token"},
                )
                with urllib.request.urlopen(req, timeout=1) as r:
                    if r.status == 200:
                        break
            except Exception:
                time.sleep(0.1)
        else:
            p.kill()
            self.fail("bridge did not start")

        r = self.run_helper("status", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        status = json.loads(r.stdout)["data"]
        self.assertTrue(status["ok"])
        self.assertIsInstance(status["components"], list)

        r = self.run_helper("world", repo, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        world = json.loads(r.stdout)["data"]
        self.assertTrue(world["ok"])
        self.assertTrue(world["path"].endswith("repo"))

        r = self.run_helper("evidence", "--path", repo, "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        evidence = json.loads(r.stdout)["data"]
        self.assertTrue(evidence["ok"])
        self.assertIsInstance(evidence["count"], int)
        self.assertTrue(evidence["path"].endswith("repo"))

        r = self.run_helper("components", "--json")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(json.loads(r.stdout)["data"]["ok"])

        p.terminate()
        p.wait(timeout=3)
        r2 = self.run_helper("status", "--json")
        self.assertEqual(r2.returncode, 1)
        self.assertIn("bridge:", r2.stdout + r2.stderr)


    def test_status_plain_fails_cleanly_when_bridge_is_down(self):
        cfg = Path(self.env["PHYSIS_SUITE_CONFIG_DIR"])
        cfg.mkdir(parents=True, exist_ok=True)
        port = self.free_port()
        (cfg / "config.json").write_text(
            json.dumps(
                {
                    "world": str(self.make_repo()),
                    "bridge": {"url": f"http://127.0.0.1:{port}", "token": "t"},
                    "prefer_bridge": True,
                }
            )
        )
        (cfg / "token").write_text("t\n")
        r = self.run_helper("status")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stderr + r.stdout)
        self.assertIn("bridge", r.stdout)


class TestInstall(HelperTestCase):
    def test_install_bridge_token_private_and_loopback_unit(self):
        home = Path(self.tmp.name) / "bridge-home"
        home.mkdir()
        fake_bin = Path(self.tmp.name) / "bin"
        fake_bin.mkdir()
        (fake_bin / "systemctl").write_text("#!/bin/sh\nexit 0\n")
        (fake_bin / "systemctl").chmod(0o755)
        env = self.env.copy()
        env.update(
            {
                "HOME": str(home),
                "BIN_DIR": str(home / ".local/bin"),
                "CONFIG_DIR": str(home / ".config/physis-suite"),
                "WIDGETS_DIR": str(home / ".config/omarchy-widgets"),
                "PATH": f"{fake_bin}:{env['PATH']}",
            }
        )
        r = subprocess.run(
            ["bash", str(ROOT / "bin/install.sh"), "--bridge"],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        token_file = home / ".config/physis-suite/token"
        self.assertTrue(token_file.is_file())
        self.assertEqual(stat.S_IMODE(token_file.stat().st_mode), 0o600)
        unit = (home / ".config/systemd/user/physis-suite-bridge.service").read_text()
        self.assertIn("serve --port 8777 --token-file", unit)
        self.assertNotIn("--lan", unit)

    def test_rotate_token_updates_config_private(self):
        self.run_helper("bridge-set", "http://127.0.0.1:8777", "old-token")
        r = self.run_helper("rotate-token")
        self.assertEqual(r.returncode, 0, r.stderr)
        token_file = Path(self.env["PHYSIS_SUITE_CONFIG_DIR"]) / "token"
        self.assertTrue(token_file.is_file())
        self.assertEqual(stat.S_IMODE(token_file.stat().st_mode), 0o600)
        new_token = token_file.read_text().strip()
        self.assertNotEqual(new_token, "old-token")
        cfg = json.loads((Path(self.env["PHYSIS_SUITE_CONFIG_DIR"]) / "config.json").read_text())
        self.assertEqual(cfg["bridge"]["token"], new_token)

    def test_bridge_set_phone_sets_prefer(self):
        r = self.run_helper("bridge-set", "--phone", "http://127.0.0.1:8777", "test-token")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("prefer bridge", r.stdout)
        cfg = json.loads((Path(self.env["PHYSIS_SUITE_CONFIG_DIR"]) / "config.json").read_text())
        self.assertEqual(cfg["bridge"], {"url": "http://127.0.0.1:8777", "token": "test-token"})
        self.assertTrue(cfg["prefer_bridge"])

    def test_install_desktop_idempotent(self):
        home = Path(self.tmp.name) / "home"
        home.mkdir()
        env = self.env.copy()
        env.update(
            {
                "HOME": str(home),
                "BIN_DIR": str(home / ".local/bin"),
                "CONFIG_DIR": str(home / ".config/physis-suite"),
                "WIDGETS_DIR": str(home / ".config/omarchy-widgets"),
            }
        )
        r = subprocess.run(
            ["bash", str(ROOT / "bin/install.sh")],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.access(home / ".local/bin/physis-suite", os.X_OK))
        self.assertEqual(len(list((home / ".config/omarchy-widgets").glob("*.owl"))), 7)
        cfg = json.loads((home / ".config/physis-suite/config.json").read_text())
        self.assertEqual(cfg["plugin_dir"], str(ROOT))
        self.assertEqual(stat.S_IMODE((home / ".config/physis-suite/config.json").stat().st_mode), 0o600)

        r2 = subprocess.run(
            ["bash", str(ROOT / "bin/install.sh")],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        self.assertEqual(r2.returncode, 0, r2.stderr)
        self.assertIn("helper: unchanged", r2.stdout)
        self.assertIn("installed 0", r2.stdout)

    def test_install_phone_bridge_config(self):
        home = Path(self.tmp.name) / "phone-home"
        home.mkdir()
        env = self.env.copy()
        env.update(
            {
                "HOME": str(home),
                "BIN_DIR": str(home / ".local/bin"),
                "CONFIG_DIR": str(home / ".config/physis-suite"),
                "WIDGETS_DIR": str(home / ".config/omarchy-widgets"),
                "PLUGIN_DIR": str(ROOT),
            }
        )
        r = subprocess.run(
            [
                "bash",
                str(ROOT / "bin/install-phone.sh"),
                "--url",
                "http://127.0.0.1:8777",
                "--token",
                "test-token",
            ],
            capture_output=True,
            text=True,
            env=env,
            timeout=60,
        )
        self.assertEqual(r.returncode, 0, r.stderr)
        cfg = json.loads((home / ".config/physis-suite/config.json").read_text())
        self.assertEqual(cfg["bridge"], {"url": "http://127.0.0.1:8777", "token": "test-token"})
        self.assertTrue(cfg["prefer_bridge"])
        self.assertEqual(stat.S_IMODE((home / ".config/physis-suite/config.json").stat().st_mode), 0o600)
        self.assertEqual(len(list((home / ".config/omarchy-widgets").glob("*.owl"))), 7)


class TestFiles(unittest.TestCase):
    def test_manifest(self):
        manifest = json.loads((ROOT / "manifest.json").read_text())
        self.assertEqual(manifest["schemaVersion"], 1)
        self.assertTrue(manifest["id"].startswith("io.github.ilpez00."))
        self.assertIn("bar-widget", manifest["kinds"])
        entry = manifest["entryPoints"]["barWidget"]
        self.assertTrue((ROOT / entry).is_file())
        bw = manifest["barWidget"]
        for key in ("displayName", "description", "category"):
            self.assertTrue(bw.get(key))

    def test_widgets_basic(self):
        widgets = sorted((ROOT / "widgets").glob("*.owl"))
        self.assertEqual(len(widgets), 7)
        for path in widgets:
            text = path.read_text()
            self.assertIn('widget "', text)
            self.assertIn("meta {", text)
            self.assertIn("version:", text)
            self.assertIn('license: "Apache-2.0"', text)
            self.assertIn("requires { pacman: [\"python3\"] }", text)
            self.assertIn("physis-suite", text)
            for bad in ("eval(", "base64 -d", "curl | sh"):
                self.assertNotIn(bad, text)
            self.assertIn(".data", text)
        status = (ROOT / "widgets" / "physis-status.owl").read_text()
        world = (ROOT / "widgets" / "physis-world.owl").read_text()
        self.assertIn("st.data", status)
        self.assertIn("w.data.world", world)

    def test_qml_basics(self):
        qml = (ROOT / "BarWidget.qml").read_text()
        self.assertIn("import QtQuick", qml)
        self.assertIn("BarWidget {", qml)
        self.assertIn('moduleName: "io.github.ilpez00.physis"', qml)
        self.assertIn("physis-suite open-tui", qml)
        self.assertIn("physis-suite notify", qml)
        self.assertIn("bash -lc 'physis-suite open-tui'", qml)

    def test_python_syntax(self):
        subprocess.run([sys.executable, "-m", "py_compile", str(HELPER)], check=True)
        src = HELPER.read_text()
        self.assertNotIn("--filter=blob:none", src)
        self.assertNotIn("sparse-checkout set", src)

    def test_open_tui_keeps_dashboard_open(self):
        with tempfile.TemporaryDirectory() as td:
            fake = Path(td) / "fake-terminal"
            args = Path(td) / "args"
            fake.write_text(f"#!/bin/sh\nprintf '%s\\n' \"$@\" > {args}\n")
            fake.chmod(0o755)
            env = os.environ.copy()
            env["PHYSIS_SUITE_TERMINAL"] = str(fake)
            r = subprocess.run(
                [sys.executable, str(HELPER), "open-tui"],
                capture_output=True,
                text=True,
                env=env,
                timeout=30,
            )
            self.assertEqual(r.returncode, 0, r.stderr)
            passed = args.read_text().splitlines()
            self.assertIn("tui", passed)
            self.assertIn("--watch", passed)

    def test_bash_syntax(self):
        for script in ("bin/install.sh", "bin/install-phone.sh"):
            r = subprocess.run(["bash", "-n", str(ROOT / script)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()