#!/usr/bin/python3 -I
"""Install only a newer Frostline package approved on the project's stable channel."""
import contextlib
import fcntl
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.request import Request, urlopen

REPO = "asherpereira/BoxOS_Frostline"
INDEX = f"https://raw.githubusercontent.com/{REPO}/main/updates/stable.json"
PACKAGE = "boxos-frostline"
MAX_PACKAGE = 600 * 1024 * 1024
ENV = {"PATH": "/usr/sbin:/usr/bin:/sbin:/bin", "LANG": "C", "DEBIAN_FRONTEND": "noninteractive"}


def fetch(url, timeout=25):
    return urlopen(Request(url, headers={"User-Agent": "Frostline-updater/0.2"}), timeout=timeout)


def read_json(url):
    with fetch(url) as response:
        data = response.read(1024 * 1024 + 1)
    if len(data) > 1024 * 1024:
        raise ValueError("Release metadata is too large.")
    return json.loads(data)


def installed():
    return subprocess.check_output(["dpkg-query", "-W", "-f=${Version}", PACKAGE], env=ENV, text=True).strip()


def candidate():
    item = read_json(INDEX)
    version = item["version"]
    if item.get("schema") != 1 or not re.fullmatch(r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}", version):
        raise ValueError("Unsupported release version.")
    if not re.fullmatch("[a-f0-9]{64}", item["sha256"]):
        raise ValueError("Invalid release checksum.")
    current = installed()
    newer = subprocess.run(["dpkg", "--compare-versions", version, "gt", current], env=ENV).returncode == 0
    return {"current": current, "version": version, "available": newer, "sha256": item["sha256"]}


def install(expected):
    if os.geteuid():
        raise PermissionError("Active-session authorization is required.")
    with open("/run/lock/frostline-update.lock", "w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("An update is already running.") from None
        item = candidate()
        if not item["available"] or expected != item["version"]:
            raise ValueError("The available version changed. Check again.")
        name = f"{PACKAGE}_{expected}_amd64.deb"
        tag = f"v{expected}"
        release = read_json(f"https://api.github.com/repos/{REPO}/releases/tags/{tag}")
        asset = next((a for a in release["assets"] if a["name"] == name), {})
        url = f"https://github.com/{REPO}/releases/download/{tag}/{name}"
        if (release["tag_name"] != tag or release["draft"] or release["prerelease"]
                or asset.get("browser_download_url") != url or asset.get("digest") != "sha256:" + item["sha256"]
                or not 0 < asset.get("size", 0) <= MAX_PACKAGE):
            raise ValueError("GitHub release and stable channel do not match.")
        with tempfile.TemporaryDirectory(prefix="frostline-update-", dir="/var/tmp") as folder:
            path = Path(folder) / name
            digest = hashlib.sha256()
            written = 0
            with fetch(url, timeout=90) as response, path.open("xb") as output:
                while chunk := response.read(1024 * 1024):
                    written += len(chunk)
                    if written > asset["size"]:
                        raise ValueError("Unexpected download size.")
                    output.write(chunk)
                    digest.update(chunk)
            if written != asset["size"] or digest.hexdigest() != item["sha256"]:
                raise ValueError("The downloaded package did not pass verification.")
            for field, wanted in (("Package", PACKAGE), ("Version", expected), ("Architecture", "amd64")):
                actual = subprocess.check_output(["dpkg-deb", "-f", str(path), field], text=True, env=ENV).strip()
                if actual != wanted:
                    raise ValueError("Package identity does not match the release.")
            os.chmod(folder, 0o755)
            subprocess.run(["apt-get", "-y", "--no-remove", "--no-install-recommends",
                            "-o", "DPkg::Lock::Timeout=90", "install", str(path)], env=ENV,
                           stdout=sys.stderr, check=True)
        return {"installed": installed()}


def main(args):
    if args == ["check"]:
        return candidate()
    if len(args) == 2 and args[0] == "install" and re.fullmatch(r"\d+\.\d+\.\d+", args[1]):
        return install(args[1])
    raise ValueError("Choose check or install with a release version.")


if __name__ == "__main__":
    try:
        print(json.dumps(main(sys.argv[1:])))
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.SubprocessError) as exc:
        print(json.dumps({"error": str(exc)}))
        sys.exit(1)
