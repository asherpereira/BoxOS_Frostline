An Ubuntu 24.04 LTS installer for 64-bit Intel and AMD PCs and VMs. This preview uses the original Frostline TV home screen. The installer build and installed-session check used commit `2c65e609`. The VM check installed to an empty disk, removed the installation media, rebooted, and found the TV home screen under the automatic-login account.

## Download the bootable ISO

**With Python 3:** Download [download-frostline.py](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.1/download-frostline.py). Open a terminal in the folder where you saved it and run `python3 download-frostline.py` (Windows: `py -3 download-frostline.py`). It downloads both parts directly into one file and verifies the original SHA-256. Allow at least 4.1 GB of free space.

**Manual download:** Save both numbered assets and the `.iso.sha256` file in the same folder. Allow about 8.2 GB of free space for the parts and the assembled image.

On macOS or Linux:

```sh
cat BoxOS-Frostline-0.1.0-amd64.iso.001 BoxOS-Frostline-0.1.0-amd64.iso.002 > BoxOS-Frostline-0.1.0-amd64.iso
shasum -a 256 -c BoxOS-Frostline-0.1.0-amd64.iso.sha256
```

On Windows, open Command Prompt in that folder:

```bat
copy /b BoxOS-Frostline-0.1.0-amd64.iso.001+BoxOS-Frostline-0.1.0-amd64.iso.002 BoxOS-Frostline-0.1.0-amd64.iso
certutil -hashfile BoxOS-Frostline-0.1.0-amd64.iso SHA256
```

Expected SHA-256 of the complete ISO: `@ISO_SHA256@`.

## Boot a VM

Attach the assembled `.iso` as the virtual DVD. Start with an x86-64 VM, 2 CPUs, 4 GiB RAM, an empty 24 GiB virtual disk and networking. Choose **Install boxOS Frostline**. Eject the virtual DVD after installation and reboot. Apple Silicon Macs can use UTM's x86_64 emulation.

[Installer build](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46090762618) · [Installed-session check](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46090762656)
