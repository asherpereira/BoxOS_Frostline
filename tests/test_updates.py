import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "shell"))
import updates


class UpdatesTests(unittest.TestCase):
    def test_version_comparison_and_stable_channel(self):
        feed = {"schema": 1, "version": "0.2.0", "sha256": "a" * 64}
        with patch.object(updates, "read_json", return_value=feed):
            for local, available in (("0.1.0", True), ("0.2.0", False), ("0.10.0", False)):
                with self.subTest(local=local), patch.object(updates, "installed", return_value=local):
                    self.assertEqual(updates.candidate()["available"], available)
            feed["version"] = "0.2.0/../elsewhere"
            with self.assertRaises(ValueError):
                updates.candidate()

    def test_asset_origin_draft_and_digest(self):
        item = {"available": True, "version": "0.2.0", "sha256": "a" * 64}
        name = "boxos-frostline_0.2.0_amd64.deb"
        asset = {"name": name, "size": 4, "digest": "sha256:" + item["sha256"],
                 "browser_download_url": f"https://github.com/{updates.REPO}/releases/download/v0.2.0/{name}"}
        release = {"tag_name": "v0.2.0", "draft": False, "prerelease": False, "assets": [asset]}
        with tempfile.TemporaryFile() as lock:
            for change in ({"tag_name": "v0.3.0"}, {"draft": True}, {"prerelease": True},
                           {"assets": [dict(asset, browser_download_url="https://example.org/wrong")]},
                           {"assets": [dict(asset, digest="sha256:" + "b" * 64)]}):
                with self.subTest(change=change), patch.object(updates.os, "geteuid", return_value=0), \
                        patch.object(updates, "open", return_value=open(lock.fileno(), "wb", closefd=False), create=True), \
                        patch.object(updates, "candidate", return_value=item), \
                        patch.object(updates, "read_json", return_value=dict(release, **change)), \
                        patch.object(updates, "fetch", side_effect=AssertionError("Unexpected download")):
                    with self.assertRaisesRegex(ValueError, "do not match"):
                        updates.install("0.2.0")

    def test_corrupt_package_stops_before_apt(self):
        digest = "b" * 64
        item = {"available": True, "version": "0.2.0", "sha256": digest}
        name = "boxos-frostline_0.2.0_amd64.deb"
        url = f"https://github.com/{updates.REPO}/releases/download/v0.2.0/{name}"
        release = dict(tag_name="v0.2.0", draft=False, prerelease=False,
                       assets=[dict(name=name, digest="sha256:" + digest, size=4, browser_download_url=url)])
        with tempfile.TemporaryFile() as lock, patch.object(updates.os, "geteuid", return_value=0), \
                patch.object(updates, "open", return_value=lock, create=True), \
                patch.object(updates, "candidate", return_value=item), \
                patch.object(updates, "read_json", return_value=release), \
                patch.object(updates, "fetch", return_value=io.BytesIO(b"oops")), \
                patch.object(updates.subprocess, "run", side_effect=AssertionError("APT must not run")):
            with self.assertRaisesRegex(ValueError, "did not pass verification"):
                updates.install("0.2.0")
