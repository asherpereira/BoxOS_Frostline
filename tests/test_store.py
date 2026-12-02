import hashlib
import io
import json
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.error import HTTPError
from unittest.mock import patch

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "shell"))
import store
from profiles import Profiles


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name)
        self.apps = json.loads((root / "store/catalog.json").read_text())["apps"]
        self.app = self.apps[0]
        self.data = (root / "store/packages" / (self.app["sha256"] + ".pyz")).read_bytes()
        self.store = store.AppStore(self.home / "first")

    def test_publish_install_offline_reopen_and_remove(self):
        self.assertEqual(hashlib.sha256(self.data).hexdigest(), self.app["sha256"])
        missing = HTTPError("https://github.com", 404, "missing", {}, None)
        with patch.object(store, "urlopen", side_effect=[missing, io.BytesIO(self.data)]) as get:
            self.store.install(self.app)
        self.assertEqual(get.call_count, 2)
        self.assertIn(self.app["sha256"], get.call_args.args[0].full_url)
        with patch.object(store, "urlopen", side_effect=AssertionError("Unexpected network access")):
            restarted = store.AppStore(self.home / "first")
            self.assertEqual(restarted.installed(), {self.app["id"]: self.app})
            self.assertEqual(restarted.binary(self.app).read_bytes(), self.data)
            self.assertEqual(store.AppStore(self.home / "second").installed(), {})
            restarted.remove(self.app)
            self.assertEqual(restarted.installed(), {})

    def test_damaged_update_preserves_installed_version(self):
        with patch.object(store, "urlopen", return_value=io.BytesIO(self.data)):
            self.store.install(self.app)
        changed = dict(self.app, version="2.0.0")
        with patch.object(store, "urlopen", return_value=io.BytesIO(bytes(len(self.data)))):
            with self.assertRaisesRegex(ValueError, "verification"):
                self.store.install(changed)
        self.assertEqual(self.store.installed()[self.app["id"]], self.app)

    def test_reject_external_ids_and_duplicate_feed(self):
        with self.assertRaises(ValueError):
            self.store.binary(dict(self.app, id="../other"))
        body = json.dumps({"schema": 1, "apps": [self.app, self.app]}).encode()
        with patch.object(store, "urlopen", return_value=io.BytesIO(body)):
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                store.catalog()

    def test_profile_switch_preserves_original_library(self):
        p = Profiles(self.home)
        original = p.apps_path
        original.write_text("[]")
        selected = p.add("Guest")
        p.select(selected)
        self.assertNotEqual(original, p.apps_path)
        self.assertEqual(Profiles(self.home).active, selected)
        p.select("default")
        self.assertEqual(p.apps_path, original)
