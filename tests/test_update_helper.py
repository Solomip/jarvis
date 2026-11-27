"""The standalone legacy helper refuses even a previously prepared package."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from jcc import update_helper


class DisabledHelperTests(unittest.TestCase):
    def test_helper_neither_reads_packages_nor_runs_programs(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            marker = root / "VERSION"
            marker.write_text("0.1.0")
            with mock.patch("subprocess.run", side_effect=AssertionError("process")), \
                    mock.patch("subprocess.Popen", side_effect=AssertionError("process")), \
                    mock.patch("builtins.open", side_effect=AssertionError("file access")), \
                    mock.patch.object(Path, "open", side_effect=AssertionError("file access")):
                result = update_helper.run_update(root / "missing.zip", "bad", "99.0.0", root, root, "background")
                self.assertFalse(result["ok"])
                self.assertFalse(result["rolled_back"])
                with contextlib.redirect_stderr(io.StringIO()):
                    self.assertEqual(update_helper.main(["--package", "missing.zip"]), 1)
            self.assertEqual(marker.read_text(), "0.1.0")
            self.assertEqual(list(root.iterdir()), [marker])
