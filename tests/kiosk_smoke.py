"""Exercise the packaged browser and launcher on a disposable X display."""
import subprocess
import time
from pathlib import Path

from launcher import AppWindows, find_browser


def wait_for_window_manager():
    for _ in range(100):
        if subprocess.run(["wmctrl", "-m"], capture_output=True).returncode == 0:
            return
        time.sleep(.1)
    raise RuntimeError("Openbox did not take over the display")


def check_kiosk():
    assert find_browser() == "/opt/frostline/chromium/chrome"
    app = {
        "id": "smoke",
        "name": "Kiosk check",
        "url": "data:text/html,<script>document.title='Frostline-'+'kiosk-ready'</script>",
    }
    windows = AppWindows()
    try:
        windows.activate(app)
        browser = windows.processes[app["id"]]
        for _ in range(180):
            if browser.poll() is not None:
                raise RuntimeError(f"Chromium exited with status {browser.returncode}")
            listing = subprocess.check_output(["wmctrl", "-lp"], text=True)
            if "Frostline-kiosk-ready" in listing:
                break
            time.sleep(.25)
        else:
            raise RuntimeError(f"Page title missing from the X11 window list: {listing}")
        assert (Path.home() / ".config/frostline/smoke").is_dir()
        windows.activate(app)
        assert windows.processes[app["id"]] is browser
        assert browser.poll() is None
        print("Packaged Chromium rendered JavaScript and resumed its kiosk window")
    finally:
        windows.close_all()


with subprocess.Popen(["openbox"]) as wm:
    try:
        wait_for_window_manager()
        check_kiosk()
    finally:
        wm.terminate()
