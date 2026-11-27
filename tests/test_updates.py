"""Self-updates stay disabled despite old settings, staged packages and API calls."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from jcc import desktop, ed25519, updates
from tests.test_gui import GuiTestCase


class DisabledUpdatesTests(unittest.TestCase):
    def test_old_settings_and_staged_package_have_no_effect_or_side_effects(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            package = root / "updates" / "99.0.0" / "JARVIS-windows.zip"
            package.parent.mkdir(parents=True)
            package.write_bytes(b"previously downloaded package")
            (root / "update-settings.json").write_text('{"mode":"auto"}')
            (root / "local.toml").write_text('[updates]\nmode = "auto"\n')
            (root / "update-status.json").write_text(json.dumps({
                "available": True, "signed": True, "downloading": True,
                "installing": {"version": "99.0.0"},
                "ready": {"version": "99.0.0", "path": str(package)},
            }))
            cfg = SimpleNamespace(state_dir=root, raw={"updates": {"mode": "auto"}})
            before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network")), \
                    mock.patch("subprocess.Popen", side_effect=AssertionError("process")):
                get, popen, stop = mock.Mock(), mock.Mock(), mock.Mock()
                self.assertEqual(updates.settings(cfg)["mode"], "off")
                self.assertFalse(updates.due(cfg))
                self.assertIsNone(updates.ready(cfg))
                self.assertFalse(updates.install_at_start(cfg))
                found = updates.check(cfg, get=get)
                self.assertTrue(found["disabled"])
                for key in ("available", "ready", "downloading", "installing"):
                    self.assertFalse(found[key])
                updates.background(cfg, stop, first=0, pause=0)
                self.assertEqual(updates.set_mode(cfg, "off")["mode"], "off")
                for mode in ("auto", "ask", None):
                    with self.assertRaises(updates.UpdateError):
                        updates.set_mode(cfg, mode)
                with self.assertRaises(updates.UpdateError):
                    updates.download(cfg)
                with self.assertRaises(updates.UpdateError):
                    updates.start_install(cfg, popen=popen)
                get.assert_not_called()
                popen.assert_not_called()
                self.assertEqual(stop.mock_calls, [])
            after = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
            self.assertEqual(before, after)

    def test_desktop_start_does_not_consult_or_launch_the_updater(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = SimpleNamespace(state_dir=Path(folder))
            with mock.patch.object(desktop, "load", return_value=cfg), \
                    mock.patch.object(desktop, "ready", side_effect=[False, True]), \
                    mock.patch.object(desktop, "_helper"), \
                    mock.patch.object(desktop.subprocess, "Popen"), \
                    mock.patch.object(updates, "install_at_start", side_effect=AssertionError("update check")), \
                    mock.patch.object(updates, "start_install", side_effect=AssertionError("update install")):
                self.assertEqual(desktop.main(background=True), 0)


class DisabledUpdatesApiTests(GuiTestCase):
    def test_legacy_buttons_cannot_enable_check_download_or_install(self):
        with mock.patch("urllib.request.urlopen", side_effect=AssertionError("network")), \
                mock.patch("subprocess.Popen", side_effect=AssertionError("process")):
            code, data = self.req("GET", "/api/updates")
            self.assertEqual(code, 200)
            self.assertTrue(data["disabled"])
            self.assertEqual(data["mode"], "off")
            for body in ({"action": "mode", "mode": "auto"}, {"action": "mode", "mode": "ask"},
                         {"action": "check"}, {"action": "install"}):
                code, _ = self.req("POST", "/api/updates", body)
                self.assertEqual(code, 400)


class TestSigningARelease(unittest.TestCase):
    """The separate release-signing tool remains usable."""

    def tool(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "sign_release", Path(__file__).resolve().parents[1] / "scripts" / "sign_release.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module

    def test_signed_list_lists_every_package(self):
        import hashlib
        seed = bytes(range(32))
        tool = self.tool()
        files = {"JARVIS-windows.zip": b"PK win", "JARVIS-mac.zip": b"PK mac"}
        body = tool.manifest_for("0.1.4", files)
        with mock.patch.object(updates, "PUBLIC_KEY", ed25519.public_key(seed)):
            signature = tool.sign(seed, body)
            self.assertTrue(ed25519.verify(updates.PUBLIC_KEY, body, bytes.fromhex(signature.decode().strip())))
        manifest = json.loads(body)
        self.assertEqual(sorted(manifest["files"]), sorted(files))
        self.assertEqual(manifest["files"]["JARVIS-mac.zip"]["sha256"], hashlib.sha256(b"PK mac").hexdigest())

    def test_refuses_to_sign_with_another_key(self):
        tool = self.tool()
        with mock.patch.object(updates, "PUBLIC_KEY", ed25519.public_key(bytes(range(32)))):
            with self.assertRaises(SystemExit):
                tool.sign(bytes(32), tool.manifest_for("0.1.4", {"JARVIS-mac.zip": b"PK"}))
