# boxOS Frostline

Frostline turns a 64-bit Intel or AMD PC into a living-room TV box. It installs Ubuntu Server 24.04 LTS and starts a custom, full-screen GTK home screen. Openbox manages the windows. A streaming browser starts when someone selects a service.

![Frostline Home with an alpine featured scene, five streaming apps and category shortcuts](docs/home.webp)

**Frostline 0.1.0 is an x86-64 development preview.** Choose one bootable ISO. Both install Ubuntu 24.04 LTS, the lightweight GTK/Openbox TV desktop and Firefox.

## Download and install

| Installer | Where to use it |
| --- | --- |
| **[Full ISO · 1.55 GB](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.2/BoxOS-Frostline-0.1.0-amd64-Full.iso)** | Offline PCs and reusable USB sticks. Installation and first login work with the network adapter disconnected. Use at least 4 GiB of RAM. |
| **[Net ISO · 3 MiB](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.2/BoxOS-Frostline-0.1.0-amd64-Net.iso)** | Wired Internet or VM NAT. The network loader downloads the kernel, initial RAM disk and Full payload from the versioned GitHub release. Use at least 6 GiB of RAM and disable Secure Boot for this unsigned loader. |

**To make an offline USB**, download Full once and flash it as a disk image to a spare USB stick (4 GB or larger). Flashing erases the contents of that stick. Boot the target PC from the USB, choose your language and keyboard, and select the internal drive and administrator account. Review the disk selection before confirming. Eject the USB at the restart prompt and keep it for the next install. In the [offline USB test](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46332277462), a VM set to January 2035 installed this image from a read-only USB with no network adapter, rebooted from disk and opened Frostline Home. Streaming and downloading updates require Internet access.

**To test in a VM**, use x86-64, two CPUs and an empty 24 GiB disk. Attach the chosen ISO as the virtual DVD. On Apple Silicon, choose x86_64 emulation in UTM. The Net ISO automatically downloads its supporting files. The guest still needs to transfer approximately 1.66 GB during setup.

The [Releases tab](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.1.0-preview.2) has direct downloads and optional SHA-256 files. To check the Full download on macOS, put the ISO and its checksum in the same directory and run `shasum -a 256 -c BoxOS-Frostline-0.1.0-amd64-Full.iso.sha256`. On Linux use `sha256sum -c` with the same checksum filename.

## What is in the first build

| Area | Current behavior |
| --- | --- |
| Home | A full-width featured app with offline artwork, a scrollable app row and shortcuts for Film & TV, Video and Music. The arrow beside the featured action cycles through three services |
| Discover | Browse the installed catalog by Film & TV, Video and Music |
| Apps | Five built-in destinations and fifteen additional HTTPS web-app slots. Custom tiles persist per TV account |
| Search | Find an app by name or category |
| Settings | Open the system tools for Wi-Fi, Ethernet, Bluetooth, display layout and audio routing, or choose restart and shutdown |
| Quick settings | Two-column panel and a shortcut to full settings |
| Streaming | Stremio Web, Netflix, YouTube TV, Spotify Web and Disney+. A separate browser profile per tile keeps sign-ins independent. Selecting an already-open app brings its window forward |
| Boot | Branded GRUB install entries, Plymouth theme and a dedicated LightDM session |

Discover and Search currently operate on the **app catalog**. Cross-provider film recommendations, title search, viewing history and provider playback certification are future work. The [design and handoff](docs/DESIGN.md) tracks the full scope.

## Controls

| Input | Action |
| --- | --- |
| Arrows, Enter | Move focus and activate controls in the home screen |
| Escape / remote Back | Return to Home from a shell page. External applications handle their own Back input |
| F1, Super+Home, XF86HomePage | Bring Frostline Home forward from a browser or settings window |
| F2 / Menu | Open quick settings while in the shell |
| Volume or mute media keys | Adjust the default PipeWire output |
| Alt+F4 | Close the active external application |

A USB keyboard works as a reference controller. Bluetooth devices that emit keyboard events can use the same mappings. Pairing and physical button codes for the Apple TV 4K remote still need measurement.

## Build the single-file release

Use the [release source](https://github.com/asherpereira/BoxOS_Frostline/tree/release/0.1.0-preview.2) on an Ubuntu 24.04 amd64 build host. The [release workflow](https://github.com/asherpereira/BoxOS_Frostline/blob/release/0.1.0-preview.2/.github/workflows/single-file-release.yml) lists the dependencies for ISO remastering, iPXE and VM verification.

```bash
git switch release/0.1.0-preview.2
curl -fL --retry 3 -o ubuntu.iso https://releases.ubuntu.com/24.04.5/ubuntu-24.04.5-live-server-amd64.iso
sudo scripts/build-single-isos full ubuntu.iso dist
sudo scripts/prepare-net-payload dist/BoxOS-Frostline-0.1.0-amd64-Full.iso dist
scripts/build-micro-net dist/BoxOS-Frostline-0.1.0-amd64-Net.iso
```

When preparing a new release, update the versioned GitHub URLs, upload the matching kernel and initrd alongside Full, then run the network acceptance tests before publishing Net. The initrd pins the exact Full checksum. An older Net stick continues to depend on its original release assets.

## Build the original preview from source

Use a Linux machine with about 12 GiB of free space for the base image, build output and temporary files. The reference build host is Ubuntu 24.04 amd64.

```bash
sudo apt-get update
sudo apt-get install -y curl xorriso dpkg-dev python3-yaml
./scripts/build-iso
./scripts/verify-iso dist/BoxOS-Frostline-0.1.0-amd64.iso
```

The builder pins the SHA-256 of Canonical's **24.04.5 live-server amd64** ISO. It downloads and caches that image, embeds the session package and installer profile, and preserves the upstream BIOS/EFI boot chain. To reuse an existing upstream image, pass its path as the first argument. A second argument sets the output ISO path. The final ISO is about 3.8 GiB. The project sources and shell package are small because Ubuntu supplies the kernel, base system and device drivers.

```bash
./scripts/build-iso /path/to/ubuntu-24.04.5-live-server-amd64.iso
./scripts/package
```

To try the session on an **existing Ubuntu 24.04 X11-capable machine**, build the package, install it with `sudo apt install ./dist/boxos-frostline.deb`, then select **boxOS Frostline** in the login screen's session selector. Install Chromium with `sudo snap install chromium` if Chrome or Chromium is unavailable. The ISO installer additionally runs `configure-appliance` to set the display manager, automatic login, network renderer and boot theme. Run that step only when converting a system into a TV appliance.

## Develop and test the shell

On Ubuntu, install the dependencies below. Use the distribution Python for GTK bindings. Launch windowed mode in a graphical X11 session where Openbox or another EWMH-compatible window manager is running. Running a second copy under the same session bus brings the existing Frostline window to Home.

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 wmctrl xvfb xauth dbus-x11
FROSTLINE_WINDOWED=1 /usr/bin/python3 shell/home.py
/usr/bin/python3 -m unittest discover -s tests -v
xvfb-run -a -s '-screen 0 1280x720x24' dbus-run-session -- /usr/bin/python3 tests/shell_smoke.py
```

| Path | Edit here for |
| --- | --- |
| [installer/autoinstall.yaml](installer/autoinstall.yaml) | Interactive setup and target install steps |
| [session/](session/) | Provisioning, X session, window-manager shortcuts, browser setup, boot theme |
| [shell/](shell/) | GTK interface, artwork, streaming catalog and browser launcher |
| [packaging/control](packaging/control) | Debian dependencies and package metadata |
| [scripts/](scripts/) | Package assembly, ISO remastering and media verification |
| [tests/](tests/) | Unit and GTK integration checks |
| [docs/DESIGN.md](docs/DESIGN.md) | Architecture, product decisions, data contracts, validation and next milestones |
| [AGENTS.md](AGENTS.md) | A short entry point for contributors and coding agents |

## Recovery

Use **Ctrl+Alt+F3** to open a text console and sign in with the administrator account created during installation. `journalctl -b -u lightdm` reports login issues. `journalctl -b -u boxos-browser.service` reports browser installation failures. The TV account's session output is usually in its home directory under `.xsession-errors`. The setup helper records its account name in `/var/lib/boxos-frostline/tv-account`.

On the original preview, if Chromium setup failed, restore Internet access and run `sudo systemctl restart boxos-browser.service`. To inspect the output and available screens in the graphical session, use `wpctl status` and `xrandr --query`. Installation logs are under `/var/log/installer/` on the installed system or on the live system if installation stopped.
