import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shell"))

import launcher
from home import custom_apps, valid_url


class CatalogTest(unittest.TestCase):
    def test_builtin_destinations(self):
        apps = launcher.read_catalog()
        self.assertEqual([a["id"] for a in apps], ["stremio", "netflix", "youtube", "spotify", "disney"])
        self.assertEqual(apps[2]["url"], "https://www.youtube.com/tv")

    def test_profiles_and_argument_boundaries(self):
        app = dict(id="slot6", url="https://example.org/?q=a&b=c")
        for browser, prefix in [("/snap/bin/chromium", "snap/chromium/common"), ("/usr/bin/google-chrome", ".config")]:
            args = launcher.browser_args(browser, app, "/home/tv")
            self.assertIn(f"--user-data-dir=/home/tv/{prefix}/frostline/slot6", args)
            self.assertEqual(args[-1], app["url"])

    def test_custom_slots_are_bounded(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "apps.json"
            path.write_text(json.dumps([dict(name="Channel", url="https://example.org")] * 18))
            entries = custom_apps(path)
            self.assertEqual(len(entries), 15)
            self.assertEqual(entries[-1]["id"], "slot20")
            path.write_text("unfinished")
            self.assertEqual(custom_apps(path), [])

    def test_invalid_urls(self):
        for url in ("file:///etc/passwd", "--disable-sandbox", "https://", "https://a b",
                    None, "https://[bad", "https://user:password@example.org"):
            self.assertFalse(valid_url(url), url)

    def test_resume_keeps_browser_process(self):
        windows = launcher.AppWindows()
        with patch("launcher.subprocess.run") as run, patch("launcher.subprocess.Popen") as popen:
            run.return_value.stdout = "0x04  0  32 chromium.Frostline-netflix tv Player\n"
            windows.activate(launcher.read_catalog()[1])
            self.assertEqual(run.call_args.args[0], ["wmctrl", "-ia", "0x04"])
            popen.assert_not_called()

    def test_fresh_launch_and_double_click(self):
        windows = launcher.AppWindows()
        with patch.object(windows, "windows", return_value=[]), patch("launcher.find_browser", return_value="/snap/bin/chromium"), patch("launcher.subprocess.Popen") as popen:
            popen.return_value.poll.return_value = None
            app = launcher.read_catalog()[0]
            windows.activate(app)
            with self.assertRaisesRegex(RuntimeError, "opening"):
                windows.activate(app)
            self.assertEqual(popen.call_count, 1)
