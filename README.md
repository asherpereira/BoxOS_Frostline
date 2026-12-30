# BoxOS Frostline

Frostline turns an x86-64 PC into a living-room TV box. Ubuntu 24.04 LTS supplies the base system. A custom native GTK shell, Openbox and LightDM provide the TV session. Home opens directly after the installer finishes and the device restarts.

![Frostline Home featuring Spring and five streaming apps](docs/home.webp)

## Get Frostline

[Download the installers and upgrades on GitHub Releases](https://github.com/asherpereira/BoxOS_Frostline/releases). Choose an asset attached to a published release. Each ISO is a complete, single-file download. The matching `.sha256` file is an optional integrity check.

| Download | When to choose it |
| --- | --- |
| **Full.iso** | A reusable offline installer. It carries the target system, desktop and browser on the stick. Once downloaded it can install and start up without an Internet connection. |
| **Net.iso** | A tiny network bootstrap for wired Ethernet or VM NAT. It retrieves its boot components and the **entire matching Full payload** from GitHub. The initial download is small, and total network traffic is larger than the Full ISO. |
| **boxos-frostline_…_amd64.deb** | The TV software upgrade for a machine that already runs Frostline. Keeps the existing installation and account data. |

For a VM, select **x86-64**, two virtual CPUs and an empty 24 GiB disk. Allocate 4 GiB RAM for Full or 6 GiB for Net. Attach the ISO as the virtual DVD. On Apple Silicon, use x86-64 emulation. The unsigned Net loader requires Secure Boot to be disabled. For a physical PC, flash Full as a disk image to a spare USB stick of 4 GB or larger. Flashing erases that stick. At setup, choose the language, keyboard, target disk and administrator. Review the target disk before confirming. Remove the installer when prompted and reboot.

Published release assets stay accessible while their maintainers keep the release and its files. GitHub Actions artifacts are temporary build records. Use the Releases link above when sharing a download. The [archived 0.1 release](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.1.0-preview.2) retains its original single-file installers.

## The 0.2 TV interface

| Location | What it does |
| --- | --- |
| Home | Browse real film artwork and launch a featured film on YouTube TV. The five streaming tiles use service marks. The Home screen and its artwork load offline. |
| Quick settings | Press Menu or F2 to open the drawer on the right. D-pad focus stays inside it. Back dismisses the drawer and restores focus. |
| Apps → App Store | Install **Gallery** to view local photos, or **Timer** for a full-screen countdown. Open, update or remove a store app from the same page. Installed apps also appear on Home and in Apps and open offline. Each household profile has a separate library. |
| Apps → Web app | Add up to 15 HTTPS destinations alongside the built-in services. All app tiles use the same dimensions. |
| Settings → Household profiles | Create or switch among up to 12 profiles. Each has its own streaming sign-ins, web shortcuts and downloaded apps. These are living-room profiles within one Linux account. Shared local files, including Pictures, remain accessible to that account. |
| Settings → Software updates | Check the project's stable channel, install a newer Frostline package and restart. Ubuntu's kernel and distribution packages continue to use APT. |
| Streaming | Chromium starts in kiosk mode. YouTube requests its TV interface. Stremio Web connects to the local streaming service, which starts at boot. Other built-ins include Netflix, Spotify and Disney+. Account, DRM and playback availability depend on the provider and device. |

The Settings shortcut is under the quick-settings button at the top right. Home, Discover, Apps and Search support arrows and Enter. Escape or remote Back returns to the parent page. F1, Super+Home and XF86HomePage bring Home forward from another app. F2 or Menu opens the drawer. Hardware media keys control the default audio output.

### Upgrade an existing 0.1 installation

For the one-time upgrade from 0.1 to [0.2.0](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.2.0), open a text console with **Ctrl+Alt+F3**, sign in as the administrator created during setup, and run the following. The package carries Chromium and Stremio. APT may download additional Ubuntu dependencies. Existing web shortcuts carry over into the Home profile. Streaming services will ask you to sign in again in Chromium.

```bash
tag=https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.2.0
pkg=boxos-frostline_0.2.0_amd64.deb
curl -fLO "$tag/$pkg" && curl -fLO "$tag/$pkg.sha256" &&
  sha256sum -c "$pkg.sha256" && sudo apt install "./$pkg"
```

Restart after APT finishes. Subsequent published Frostline updates use **Settings → Software updates**.

## Build and verify

The reference host is Ubuntu 24.04 amd64. The [release workflow](.github/workflows/release-tv.yml) lists the exact build dependencies and test entry points. Allow space for the Ubuntu ISO, extracted layers, offline package pool, two compressed images and a disposable test disk. The first build downloads a pinned Ubuntu ISO and pinned streaming runtimes.

```bash
scripts/package-store dist --check
scripts/package dist/boxos-frostline_0.2.0_amd64.deb
sudo env FROSTLINE_PACKAGE="$PWD/dist/boxos-frostline_0.2.0_amd64.deb" scripts/build-iso
scripts/verify-iso dist/BoxOS-Frostline-0.2.0-amd64-Full.iso
```

To work on the shell without installing the OS, use Ubuntu's distribution Python. Launch windowed mode in an X11 session. The screenshot and widget test can also run without a physical monitor.

```bash
sudo apt install python3-gi python3-gi-cairo gir1.2-gtk-3.0 fonts-roboto wmctrl xvfb xauth dbus-x11
FROSTLINE_WINDOWED=1 /usr/bin/python3 shell/home.py
/usr/bin/python3 -m unittest discover -s tests -v
xvfb-run -a -s '-screen 0 1280x720x24' dbus-run-session -- /usr/bin/python3 tests/shell_smoke.py
```

The [engineering handoff](docs/DESIGN.md) covers publication, app packaging, data ownership, installation and recovery. [Artwork credits](docs/ARTWORK.md) identify the images and owners. The [Actions history](https://github.com/asherpereira/BoxOS_Frostline/actions) records the exact commits and installation checks run for each build.
