# BoxOS Frostline engineering handoff

This is the contributor entry point for the 0.2 TV session. Use [README](../README.md) for the user journey, [Releases](https://github.com/asherpereira/BoxOS_Frostline/releases) for available binaries and [Actions](https://github.com/asherpereira/BoxOS_Frostline/actions/workflows/release-tv.yml) for the verification record. The [0.1 design record](https://github.com/asherpereira/BoxOS_Frostline/blob/f38d9bbd715802051a31419f085104cfce0d6f0d/docs/DESIGN.md) includes the original media design, test history and device assumptions.

## System boundaries

| Component | Owner and entry point | Contract |
| --- | --- | --- |
| Installer | Ubuntu Subiquity, [Full configuration](../installer/media/full.yaml) | Interactive locale, keyboard, network, disk and administrator selection. Automated destructive disk selection belongs only to the disposable VM fixture. |
| Offline media | [image assembly](../scripts/build-single-isos), [APT pool](../installer/media/make-pool), [target installation](../installer/media/install-offline) | A hybrid BIOS/UEFI ISO contains Ubuntu layers, target kernel, extra device modules, bootloaders and the complete desktop package. The signed on-disc APT repository has no online dependency. Its trust key is removed after provisioning. |
| Network media | [iPXE](../installer/media/network.ipxe), [payload preparation](../scripts/prepare-net-payload) | The tiny loader obtains its release-specific kernel and initrd. The initrd checks the Full image digest. Both media lead to the same interactive installer. Retain the original boot assets for old sticks. |
| First login | [provisioner](../session/configure-appliance), [session](../session/session), [Openbox shortcuts](../session/openbox.xml) | LightDM starts the TV account. The administrator created during setup is separate. Provisioning configures the appliance once. Package upgrades leave local identities and user files in place. |
| TV shell | [home.py](../shell/home.py), [style.css](../shell/style.css), [landscape.py](../shell/landscape.py) | One native GTK application owns Home and the quick settings overlay. Home remains a stable globally activatable entry point while external apps own their windows. |
| Streaming | [launcher](../shell/launcher.py), [destinations](../shell/catalog.json), [media inputs](../scripts/media-runtime) | Bundle pinned Chromium and Stremio binaries with the release. Re-selecting a running app focuses it. YouTube alone uses the TV user agent. Stremio starts under a dedicated dynamic systemd identity and serves its control API on loopback. |
| Software update | [updater](../shell/updates.py), [Polkit policy](../packaging/org.boxos.frostline.update.policy) | The ordinary TV session can check versions. Only the installed fixed helper may request elevated installation of the project's newer stable package. |
| Store | [catalog](../store/catalog.json), [client](../shell/store.py), [builder](../scripts/package-store) | Native Python zipapps run as the TV account. The curated repository controls accepted packages and checksums. Apps install into the selected profile and require no administrator privileges. |

### Visual design and input

Home gives most of the screen to a photographed or rendered film still. The scrim behind the text, rounded picture surface, tonal app containers, pill actions and visible focus treatment share the same palette across the shell. Artwork is local, with source credits in [ARTWORK.md](ARTWORK.md). The visible tile size is computed once per layout width and shared by all built-in, custom, downloaded and add-app tiles. The keyboard screen test compares the **allocated widget dimensions**. At 1280×720 it also records the following views.

![Apps grid with equal tiles](apps.webp)

![Quick settings inside Home](drawer.webp)

Arrows and remote select move through actual GTK controls. Modal surfaces take focus, and Back restores the previous control. Shortcuts in Openbox also work when a web app has focus. Settings opens the appropriate Ubuntu system tools for Wi-Fi, Bluetooth, display and audio. Pairing flows and manufacturer-specific remote keys require testing on physical hardware.

## People, storage and continuity

| Data | Location under the TV account |
| --- | --- |
| Profile map and active person | `~/.config/boxos-frostline/profiles.json` |
| Existing Home web shortcuts | `~/.config/boxos-frostline/apps.json` |
| Other people's shortcuts | `~/.config/boxos-frostline/profiles/<id>/apps.json` |
| Browser sign-ins | `~/.config/frostline/<app>` for Home and `~/.config/frostline/profiles/<id>/<app>` for other people |
| Installed store apps and receipts | `~/.local/share/boxos-frostline/<id>/apps/<app-id>/` |
| Shared Stremio service state | `/var/lib/frostline-stremio` |

Profile names are display labels. Their random IDs remain stable. Switching closes the previous person's windows and rebuilds the catalog. User files belong to the same Linux account. Provider and parental-account restrictions remain with the provider. The system administrator can recover a session from Ctrl+Alt+F3.

## Publishing a store app

![The live App Store with Gallery and Timer](store.webp)

1. Put its GTK entry point under `store/apps/<id>/__main__.py`. The entry point must work through `/usr/bin/python3 -I <file>.pyz`, handle remote Back and use dependencies available on the supported installation.
2. Add the app to `scripts/package-store`. Give each changed binary a new semantic version. The build uses a fixed zip timestamp and computes the actual byte length and SHA-256. The catalog supplies its app ID, version, release, display name, description and icon.
3. Run `scripts/package-store dist` to regenerate the catalog and content-addressed package mirrors. Inspect both, then run `scripts/package-store dist --check`. The default branch serves the catalog and mirror. Versioned release assets use `<id>-<version>.pyz`.
4. The client constructs download URLs from the official repository and validated IDs, verifies size and digest, checks for an executable zip entry and atomically installs the package and receipt. A failed download preserves the existing installation. Installed apps launch from local storage even if GitHub is unreachable.
5. Test install, launch, offline relaunch, switch profile, update and removal. The native app runs with the TV account's file permissions. Review code going into the catalog with the same care as code going into the shell.

Gallery and Timer are the reference apps. Gallery reads the Linux Pictures directory and supports Left and Right to change photos. Timer uses a monotonic clock and supports start, pause, resume and time adjustment.

## Publishing an OS update

The version in `packaging/control` must match the official release tag and the `boxos-frostline_X.Y.Z_amd64.deb` asset. Update the release workflow asset names and network boot URLs together. Re-evaluate upstream Chromium and Stremio versions, SHA-256 pins, application confinement and dependencies in `scripts/media-runtime` with each release. Hardware playback, Google account pairing and commercial DRM need service-specific testing.

The release workflow runs GTK tests, assembles the package, builds Full, checks BIOS/UEFI boot and performs an offline installation on a disposable disk. It verifies the Home window, a page rendered by Chromium and the local Stremio JSON endpoint. The publication steps expose the Full download and the package, then build and verify the matching Net loader. Keep tags and assets immutable once other devices depend on them.

Promote the checked package by committing `updates/stable.json` on the default branch with schema 1, the semantic version and the 64-character lowercase SHA-256 of the published Debian asset. Promotion is a separate step so a candidate build cannot become a device update just by starting CI. The helper checks the project's HTTPS index, GitHub's release asset digest and size, the downloaded bytes and the embedded Debian name, version and architecture before invoking APT. The same release must be newer than the installed package. An interrupted download can be retried. Errors appear on the Settings page and package and system errors remain available in the system logs.

0.1 users bootstrap the package once using the administrator instructions in the README. APT handles the Ubuntu base system separately. The app-store feed and OS update feed have independent schemas, versions and privilege levels.

## 0.2.0 release verification

The [published 0.2.0 release](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.2.0) was built from [5c5d464](https://github.com/asherpereira/BoxOS_Frostline/commit/5c5d464d972c9c9bce6cfc1b5ee58a037953e996) on 30 December 2026. Use the assets on that release for an installation. The [stable feed](../updates/stable.json) identifies the Debian package by version and SHA-256.

* The [release job](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/52731835815) passed the offline USB boot checks under BIOS and UEFI. QEMU installed Full with networking disabled and booted the installed disk with the media detached. The guest checked the Home window under the TV account, the Stremio settings endpoint and a page rendered by Chromium.
* The same job booted the 3 MiB Net ISO with BIOS and UEFI and reached the downloaded kernel and initrd. A separate automated installation used those boot components to fetch and verify the published Full ISO. Both installed guests reported `Frostline first boot passed for boxos-tv`.
* The [graphical kiosk check](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/52733282167) launched the packaged browser through the Frostline launcher on an isolated Openbox display. JavaScript changed the window title and a second launch reused the browser process. This run also passed 13 unit tests and the GTK navigation check.
* The [upgrade check](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/52733986208) extracted 0.1.0 from the Preview 2 ISO, installed it in a disposable Ubuntu 24.04 container, applied the published update, checked that the shortcuts file survived and confirmed the updater reported no newer version.

Chromium 159.0.8154.112-1 runs as the ordinary TV user. Its AppArmor profile permits the operations needed to set up Chromium's own user namespace and chroot. The package removes setuid and setgid bits from the browser bundle. Keep the headless and graphical checks when updating the browser or its profile.

The next acceptance pass needs a physical PC, a remote and provider accounts. Check HDMI output and audio, hardware decode, remote pairing and reconnect, and actual playback including DRM, resolution and audio sync.

## Maintainer checks

| Check | Evidence |
| --- | --- |
| App package reproducibility | `scripts/package-store dist --check` compares source-built bytes against both committed mirrors and catalog hashes. |
| Shell and personal data | `/usr/bin/python3 -m unittest discover -s tests -v` covers launcher behavior, per-profile data, damaged store downloads and offline removal. |
| TV navigation | `tests/shell_smoke.py` exercises real GTK widgets, focus restoration, drawer isolation, grid sizing, profile switching and the updater entry. |
| Offline and network installation | The release job's VM logs describe the boot mode and network configuration. The disposable seed supplies storage choices and prints a marker only after reaching first login and passing runtime checks. |
| Physical devices and media | Exercise HDMI audio, hardware decode, overscan, suspend, remote pairing and sign-in with real hardware and accounts. A returned HTML TV client or a running Stremio endpoint does not verify provider playback. |

For recovery, inspect `journalctl -b -u lightdm`, `journalctl -b -u frostline-stremio`, `journalctl -k -b` and the TV account's `.xsession-errors`. Query the streaming server at `http://127.0.0.1:11470/settings`. Check `dpkg-query -W boxos-frostline` and run `/usr/lib/boxos-frostline/updates.py check` to distinguish a version issue from a network or feed failure.
