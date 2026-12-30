"""No network, browser installation, or changes to the host environment."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import setup_render as setup


class RenderSetup(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)

    def test_reuse(self):
        with patch.object(setup, "ROOT", self.root), patch.object(setup, "probe") as probe, \
                patch("subprocess.run") as run, patch("builtins.print"):
            probe.return_value.returncode = 0
            self.assertEqual(setup.setup(), Path(sys.executable))
            run.assert_not_called()
            self.assertFalse((self.root/".venv").exists())

    def test_check_never_installs(self):
        with patch("subprocess.run") as run:
            with self.assertRaises(RuntimeError):
                setup.setup(self.root, check=True)
            run.assert_not_called()

    def test_invalid_browser(self):
        with patch("subprocess.run") as run:
            with self.assertRaises(ValueError):
                setup.setup(browser=str(self.root/"missing.exe"))
            run.assert_not_called()

    def test_mirror(self):
        host = "https://example.invalid/test"
        os.environ["PLAYWRIGHT_CHROMIUM_DOWNLOAD_HOST"] = "prior"
        self.assertEqual(setup.installation_env()["PLAYWRIGHT_CHROMIUM_DOWNLOAD_HOST"], "prior")
        with patch.object(setup, "probe") as probe, patch("subprocess.run") as run, patch("builtins.print"):
            (self.root/"pyvenv.cfg").touch()
            probe.side_effect = [subprocess.CompletedProcess([], 1), subprocess.CompletedProcess([], 0)]
            run.return_value.returncode = 0
            setup.setup(self.root, mirror=host+"/")
            cmd = run.call_args
            self.assertEqual(cmd.args[0][-3:], ["install", "chromium", "--only-shell"])
            self.assertEqual(cmd.kwargs["env"]["PLAYWRIGHT_DOWNLOAD_HOST"], host)
            self.assertEqual(cmd.kwargs["env"]["PLAYWRIGHT_CHROMIUM_DOWNLOAD_HOST"], host)
        self.assertEqual(os.environ["PLAYWRIGHT_CHROMIUM_DOWNLOAD_HOST"], "prior")
        for bad in ["http://plain.invalid", "https://user:pass@example.invalid", "https://example.invalid?arg"]:
            with self.assertRaises(ValueError):
                setup.installation_env(mirror=bad)

    def test_explicit_path_no_download(self):
        with patch.object(setup, "probe") as probe, patch("subprocess.run") as run:
            (self.root/"pyvenv.cfg").touch()
            probe.return_value = subprocess.CompletedProcess([], 1, stderr="failed")
            run.return_value.returncode = 0
            with self.assertRaises(RuntimeError):
                setup.setup(self.root, browser=sys.executable)
            self.assertEqual(probe.call_args.args[1][setup.BROWSER_VAR], sys.executable)
            self.assertFalse(any("install" in c.args[0] for c in run.call_args_list))


if __name__ == "__main__":
    unittest.main()
