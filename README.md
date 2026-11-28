# boxOS Frostline

Frostline turns a 64-bit Intel or AMD PC into a living-room TV box. It installs Ubuntu Server 24.04 LTS and starts a custom, full-screen GTK home screen. Openbox manages the windows. A streaming browser starts when someone selects a service.

![Frostline Home with its aurora scene, navigation and five streaming apps](docs/home.webp)

**0.1.0 is a development installer.** It uses a wired or wireless Internet connection during installation. The first hardware target is an x86-64 PC connected to a 720p or 1080p display over HDMI. Apple Silicon and Apple TV hardware need a different boot target. The Apple TV remote is a planned input device.

## Get the installer

Download the [VM-tested Frostline 0.1.0 preview](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.1.0-preview.1) from **Releases**. Run the included Python downloader to assemble and verify the bootable ISO, or follow the manual instructions on the release page. The release download stays available after the build artifact expires.

For development snapshots, open the [installer builds](https://github.com/asherpereira/BoxOS_Frostline/actions/workflows/installer.yml) and download **BoxOS-Frostline-amd64** from a successful run while signed in. The ZIP includes the ISO, its SHA-256 file and the TV session Debian package. The build workflow retains these snapshots for 14 days.

On Linux, verify the downloaded image in its directory with `sha256sum -c BoxOS-Frostline-0.1.0-amd64.iso.sha256`. On macOS, use `shasum -a 256 -c BoxOS-Frostline-0.1.0-amd64.iso.sha256`. Each build emits its own checksum.

1. For the first test, create a VM with an empty virtual disk. A practical starting configuration is 2 vCPUs, 4 GiB RAM, 24 GiB disk and NAT Ethernet. Attach the ISO as its DVD. On an Apple Silicon Mac, choose **emulate x86_64** in UTM. Native ARM virtualization requires an arm64 build.
2. On a PC, write the ISO as a disk image to a spare USB drive, then boot it. Writing the image replaces the USB contents. Select **Install boxOS Frostline** at the GRUB menu. The second entry uses Ubuntu's hardware enablement kernel.
3. Choose your language, keyboard, network, install disk and **administrator** account in the Ubuntu installer. Review the selected disk and partition changes before confirming. Those changes can erase data. Keep Internet access available for package installation.
4. At the restart prompt, eject the ISO or USB. The installed system is configured to sign in to a separate TV account and start Frostline. The administrator account is available on a text console.
5. Chromium downloads from the Ubuntu Snap Store on first boot. The home screen can open while the download completes. If an app reports the browser is being installed, check the network and retry. Streaming services handle sign-in, subscriptions and playback on their own sites.

## What is in the first build

| Area | Current behavior |
| --- | --- |
| Home | Procedural aurora artwork, local clock, account initial, rotating featured service on demand, scrollable app dock |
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

## Build from source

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

If Chromium setup failed, restore Internet access and run `sudo systemctl restart boxos-browser.service`. To inspect the output and available screens in the graphical session, use `wpctl status` and `xrandr --query`. Installation logs are under `/var/log/installer/` on the installed system or on the live system if installation stopped.
