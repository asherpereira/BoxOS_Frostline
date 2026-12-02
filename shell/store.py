"""Install project-curated native zipapps in the selected household profile."""
import hashlib
import json
import os
import re
import tempfile
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from zipfile import ZipFile

from profiles import save_json

REPO = "asherpereira/BoxOS_Frostline"
FEED = f"https://raw.githubusercontent.com/{REPO}/main/store/catalog.json"
VERSION = r"[0-9]{1,4}\.[0-9]{1,4}\.[0-9]{1,4}"


def validate(entry):
    key, version = entry["id"], entry["version"]
    if not re.fullmatch(r"fl-[a-z0-9-]{1,35}", key) or not re.fullmatch(VERSION, version):
        raise ValueError("Invalid store app identifier.")
    if not re.fullmatch("[a-f0-9]{64}", entry["sha256"]) or not 0 < entry["size"] <= 32 * 1024 * 1024:
        raise ValueError("Invalid app download metadata.")
    if not re.fullmatch("v" + VERSION, entry["release"]):
        raise ValueError("Invalid app release.")
    if any(not isinstance(entry[k], str) or not 0 < len(entry[k]) <= limit
           for k, limit in (("name", 32), ("description", 150), ("icon", 55))):
        raise ValueError("Invalid app description.")
    return entry


def catalog():
    with urlopen(Request(FEED, headers={"User-Agent": "Frostline-store"}), timeout=20) as response:
        raw = response.read(131073)
    if len(raw) > 131072:
        raise ValueError("Catalog is too large.")
    data = json.loads(raw)
    if data["schema"] != 1 or len(data["apps"]) > 100:
        raise ValueError("Unsupported catalog format.")
    entries = [validate(e) for e in data["apps"]]
    if len({e["id"] for e in entries}) != len(entries):
        raise ValueError("Duplicate catalog app.")
    return entries


class AppStore:
    def __init__(self, folder):
        self.folder = Path(folder)

    def installed(self):
        result = {}
        for receipt in sorted(self.folder.glob("fl-*/installed.json")):
            try:
                app = validate(json.loads(receipt.read_text()))
                if receipt.parent.name == app["id"] and self.binary(app).is_file():
                    result[app["id"]] = app
            except (OSError, ValueError, KeyError, TypeError):
                continue
        return result

    def binary(self, app):
        app = validate(app)
        return self.folder / app["id"] / (app["version"] + "-" + app["sha256"] + ".pyz")

    def install(self, app):
        target = self.binary(app)
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        url = f"https://github.com/{REPO}/releases/download/{app['release']}/{app['id']}-{app['version']}.pyz"
        request = lambda address: Request(address, headers={"User-Agent": "Frostline-store"})
        try:
            stream = urlopen(request(url), timeout=40)
        except (HTTPError, URLError) as exc:
            if isinstance(exc, HTTPError) and exc.code not in (404, 429, 500, 502, 503, 504):
                raise
            mirror = f"https://raw.githubusercontent.com/{REPO}/main/store/packages/{app['sha256']}.pyz"
            stream = urlopen(request(mirror), timeout=40)
        with stream as response:
            data = response.read(app["size"] + 1)
        if len(data) != app["size"] or hashlib.sha256(data).hexdigest() != app["sha256"]:
            raise ValueError("The app download failed verification.")
        fd, tmp = tempfile.mkstemp(dir=target.parent)
        try:
            with os.fdopen(fd, "wb") as out:
                out.write(data)
            with ZipFile(tmp) as bundle:
                if "__main__.py" not in bundle.namelist():
                    raise ValueError("The package has no application.")
            os.replace(tmp, target)
            save_json(target.parent / "installed.json", app)
        finally:
            Path(tmp).unlink(missing_ok=True)
        for previous in target.parent.glob("*.pyz"):
            if previous != target:
                previous.unlink(missing_ok=True)

    def remove(self, app):
        folder = self.binary(app).parent
        (folder / "installed.json").unlink(missing_ok=True)
        for file in folder.glob("*.pyz"):
            file.unlink(missing_ok=True)
