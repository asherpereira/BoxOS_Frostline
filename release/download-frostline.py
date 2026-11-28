"""Download and verify the Frostline 0.1.0 preview ISO. Requires Python 3."""
import hashlib
import os
from pathlib import Path
import sys
import tempfile
from urllib.request import Request, urlopen

ISO = "BoxOS-Frostline-0.1.0-amd64.iso"
BASE = "https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.1/"
EXPECTED = "@ISO_SHA256@"


def main():
    destination = Path.cwd() / ISO
    if destination.exists():
        sys.exit(f"{destination} already exists. Run this in an empty download folder.")
    digest = hashlib.sha256()
    with tempfile.NamedTemporaryFile(dir=destination.parent, prefix=".frostline-", delete=False) as temp:
        partial = Path(temp.name)
    try:
        with partial.open("wb") as out:
            for number in (1, 2):
                print(f"Downloading part {number} of 2 ...", flush=True)
                req = Request(f"{BASE}{ISO}.{number:03}", headers={"User-Agent": "Frostline-ISO-downloader"})
                with urlopen(req, timeout=120) as src:
                    while True:
                        block = src.read(1024 * 1024)
                        if not block:
                            break
                        out.write(block)
                        digest.update(block)
        if digest.hexdigest() != EXPECTED:
            sys.exit("Checksum mismatch. Run the downloader again to get a verified image.")
        if destination.exists():
            sys.exit(f"{destination} was created during the download. Move it before retrying.")
        os.replace(partial, destination)
        print(f"Verified ISO ready for your VM: {destination}")
    finally:
        if partial.exists():
            partial.unlink()


if __name__ == "__main__":
    main()
