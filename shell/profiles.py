"""Household TV profiles. Browser profiles are separate from Linux logins."""
import json
import os
import tempfile
import uuid
from pathlib import Path


def save_json(path, value):
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd, name = tempfile.mkstemp(dir=path.parent)
    try:
        with os.fdopen(fd, "w") as out:
            json.dump(value, out, ensure_ascii=False)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


class Profiles:
    def __init__(self, root):
        self.root = Path(root)
        self.path = self.root / "profiles.json"
        try:
            data = json.loads(self.path.read_text())
        except FileNotFoundError:
            data = {"active": "default", "names": {"default": "Home"}}
        names, active = data["names"], data["active"]
        if (not isinstance(names, dict) or "default" not in names or active not in names
                or any(k != "default" and not (len(k) == 32 and all(c in "0123456789abcdef" for c in k)) for k in names)):
            raise ValueError("Invalid saved household profiles.")
        self.names, self.active = names, active

    def select(self, key):
        if key not in self.names:
            raise ValueError("Unknown household profile.")
        save_json(self.path, {"names": self.names, "active": key})
        self.active = key

    def add(self, name):
        name = name.strip()
        if not name or len(name) > 24 or any(ord(c) < 32 for c in name):
            raise ValueError("Choose a name between 1 and 24 characters.")
        if name.casefold() in (n.casefold() for n in self.names.values()):
            raise ValueError("That name is already in use.")
        if len(self.names) >= 12:
            raise ValueError("This device already has 12 profiles.")
        key = uuid.uuid4().hex
        names = dict(self.names, **{key: name})
        save_json(self.path, {"names": names, "active": self.active})
        self.names = names
        return key

    @property
    def apps_path(self):
        if self.active == "default":
            return self.root / "apps.json"
        return self.root / "profiles" / self.active / "apps.json"
