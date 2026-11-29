"""Isolated streaming profiles and X11 window activation."""
import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

CATALOG = Path(__file__).with_name("catalog.json")


def read_catalog():
    apps = json.loads(CATALOG.read_text())
    ids = [app["id"] for app in apps]
    if len(ids) != len(set(ids)) or any(not name.isalnum() for name in ids):
        raise ValueError("Each application needs a unique alphanumeric ID.")
    if any(urlparse(app["url"]).scheme != "https" for app in apps):
        raise ValueError("Streaming launch URLs must use HTTPS.")
    return apps


def find_browser():
    for name in ("google-chrome-stable", "google-chrome", "chromium", "/snap/bin/chromium", "chromium-browser", "firefox"):
        if path := shutil.which(name):
            return path
    raise RuntimeError("The streaming browser is being installed. Check your network and try again.")


def browser_args(binary, app, home):
    if Path(binary).name == "firefox":
        profile = Path(home) / ".config/frostline/firefox" / app["id"]
        return [binary, "--kiosk", "--no-remote", "--profile", str(profile),
                "--class", f"Frostline-{app['id']}", app["url"]]
    # Chromium's strictly confined Ubuntu snap can write its common directory.
    root = Path(home) / "snap/chromium/common" if "chromium" in Path(binary).name else Path(home) / ".config"
    profile = root / "frostline" / app["id"]
    return [binary, "--kiosk", "--no-first-run", "--no-default-browser-check",
            f"--user-data-dir={profile}", f"--class=Frostline-{app['id']}", app["url"]]


class AppWindows:
    def __init__(self):
        self.processes = {}

    def windows(self):
        result = subprocess.run(["wmctrl", "-lxp"], capture_output=True, text=True,
                                check=True, timeout=3)
        # wmctrl -lxp: window, desktop, pid, instance.class, host, title.
        entries = []
        for line in result.stdout.splitlines():
            fields = line.split(None, 5)
            if len(fields) >= 5:
                entries.append((fields[0], fields[2], fields[3].lower().split(".")))
        return entries

    def activate(self, app):
        app_id = app["id"]
        proc = self.processes.get(app_id)
        for wid, pid, classes in self.windows():
            if f"frostline-{app_id}" in classes or (proc and proc.poll() is None and pid == str(proc.pid)):
                subprocess.run(["wmctrl", "-ia", wid], check=True, timeout=3)
                return
        if proc and proc.poll() is None:
            raise RuntimeError(f"{app['name']} is opening. Please wait a moment.")
        binary = find_browser()
        args = browser_args(binary, app, Path.home())
        if Path(binary).name == "firefox":
            Path(args[args.index("--profile") + 1]).mkdir(parents=True, exist_ok=True, mode=0o700)
        self.processes[app_id] = subprocess.Popen(args,
                                                   start_new_session=True)

    def close_all(self):
        pids = {str(proc.pid) for proc in self.processes.values() if proc.poll() is None}
        try:
            for wid, pid, classes in self.windows():
                if pid in pids or any(c.startswith("frostline-") for c in classes):
                    subprocess.run(["wmctrl", "-ic", wid], timeout=2, check=False)
        except (OSError, subprocess.SubprocessError):
            pass
        for proc in self.processes.values():
            if proc.poll() is None:
                proc.terminate()
