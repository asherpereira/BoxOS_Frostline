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
    for name in ("/opt/frostline/chromium/chrome", "chromium", "/snap/bin/chromium", "google-chrome-stable", "google-chrome"):
        if path := shutil.which(name):
            return path
    raise RuntimeError("The streaming browser is being installed. Check your network and try again.")


def browser_args(binary, app, home, household="default"):
    legacy_snap = binary.startswith("/snap/") or Path(binary).name in ("chromium", "chromium-browser")
    base = Path(home) / ("snap/chromium/common" if legacy_snap else ".config") / "frostline"
    folder = base if household == "default" else base / "profiles" / household
    args = [binary, "--kiosk", "--no-first-run", "--no-default-browser-check",
            "--disable-background-mode", f"--user-data-dir={folder / app['id']}",
            f"--class=Frostline-{app['id']}"]
    if app["id"] == "youtube":
        args.append("--user-agent=Mozilla/5.0 (SMART-TV; Linux; Tizen 7.0) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Version/7.0 TV Safari/537.36")
    return args + [app["url"]]


class AppWindows:
    def __init__(self, household="default"):
        self.household = household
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

    def activate(self, app, navigate=False):
        app_id = app["id"]
        proc = self.processes.get(app_id)
        for wid, pid, classes in self.windows():
            if navigate:
                break
            if f"frostline-{app_id}" in classes or (proc and proc.poll() is None and pid == str(proc.pid)):
                subprocess.run(["wmctrl", "-ia", wid], check=True, timeout=3)
                return
        if not navigate and proc and proc.poll() is None:
            raise RuntimeError(f"{app['name']} is opening. Please wait a moment.")
        binary = find_browser()
        args = browser_args(binary, app, Path.home(), self.household)
        launched = subprocess.Popen(args, start_new_session=True)
        if not proc or proc.poll() is not None:
            self.processes[app_id] = launched

    def native(self, app_id, path):
        proc = self.processes.get(app_id)
        if proc and proc.poll() is None:
            for wid, pid, classes in self.windows():
                if pid == str(proc.pid):
                    subprocess.run(["wmctrl", "-ia", wid], check=True, timeout=3)
                    return
            return
        self.processes[app_id] = subprocess.Popen(["/usr/bin/python3", "-I", str(path)], start_new_session=True)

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

        for proc in self.processes.values():
            try:
                proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        self.processes.clear()
