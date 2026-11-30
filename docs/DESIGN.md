# boxOS Frostline design and engineering handoff

**Baseline:** 0.1.0 development series, updated 30 November 2026. This is the editable design record for the Ubuntu implementation. Update the decisions, verification table and next test as the product changes.

## Released offline and network media

The [single-file installers](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.1.0-preview.2) target x86-64. Both lead to the same Ubuntu Subiquity installer. Disk selection, destructive changes and administrator creation remain interactive on normal boots. The [release branch](https://github.com/asherpereira/BoxOS_Frostline/tree/release/0.1.0-preview.2) holds the build scripts, installer definitions, browser support and VM checks. The original preview architecture is recorded below.

| Component | Contract |
| --- | --- |
| Full image | Contains the Ubuntu target layers, target kernel, bootloaders, required hardware modules, Frostline package and native Firefox. The signed on-disc APT repository is usable without DNS, a clock-based repository expiry or access to a mirror. Its installation key is removed from the target after provisioning. |
| Reusable USB | Flash the Full ISO byte-for-byte. Its hybrid partition layout retains the Ubuntu BIOS and EFI boot paths. Keep the ISO or stick as a snapshot of this version. The target receives security updates when it next has Internet access. |
| Tiny Net image | [Build script](https://github.com/asherpereira/BoxOS_Frostline/blob/release/0.1.0-preview.2/scripts/build-micro-net) compiles pinned iPXE source for BIOS and x86-64 UEFI and enforces a 5 MiB maximum. The published ISO is 3,145,728 bytes. The production image contains the network loader and its script. It requires DHCP Ethernet or VM NAT and an unsigned-loader-compatible firmware configuration. |
| Downloaded boot files | [iPXE script](https://github.com/asherpereira/BoxOS_Frostline/blob/release/0.1.0-preview.2/installer/media/network.ipxe) retrieves the kernel and initrd from versioned GitHub Release URLs over HTTPS. [Payload preparation](https://github.com/asherpereira/BoxOS_Frostline/blob/release/0.1.0-preview.2/scripts/prepare-net-payload) embeds the Full SHA-256 and TLS support in Casper. Casper downloads and verifies Full before mounting it. Preserve all three assets for the lifetime of each Net release. |
| Test evidence | The [air-gapped USB test](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46332277462) installed the released Full image from a read-only virtual USB with no NIC, using 1 January 2035 as the guest date. The installed disk reached the TV home screen and reported the local Firefox version. The [Full installation run](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46213678392) installed with no virtual network adapter and booted the GTK home screen from disk. The [media workflow](https://github.com/asherpereira/BoxOS_Frostline/blob/release/0.1.0-preview.2/.github/workflows/single-file-release.yml) boots Full as a raw USB disk and Net from optical media under BIOS and UEFI. The [Net acceptance run](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46332343069) covers both firmware paths, fetching Full from public GitHub and booting the installed desktop. Its installer fixture uses the supported offline mirror fallback to isolate release packages from changing Ubuntu security updates. |

Full uses the generic kernel and omits optional server-specific firmware from the original DVD. A successful VM install validates the OS and packaging. Physical hardware, individual streaming services, remote-control pairing and DRM playback retain their own acceptance checks. The versioned offline image includes the browser. Local interaction and first login work offline, while provider web content and new security fixes require connectivity.

## Purpose and audience

Frostline is a TV-first Linux system for a small PC in a living room. Someone sitting across the room should be able to power it on, pick a streaming service, use that service, return Home and adjust audio or networking. The owner needs a conventional administrative login and a way to rebuild the installation media. Contributors need source for every Frostline-specific layer, from the install profile through to tile focus behavior.

The original project brief describes a Fedora Silverblue and Electron prototype. The current product direction specifies Ubuntu and a lightweight, highly customizable desktop. This repository implements a fresh native shell from the functional brief. The earlier Electron files and VM snapshot were unavailable. Changes to that prototype's JavaScript are unnecessary in this codebase.

## Decisions and trade-offs

| Decision | Reason and consequence | Revisit when |
| --- | --- | --- |
| Ubuntu Server 24.04 LTS amd64 | Canonical supplies the PC boot chain, kernel, firmware and installer. The project owns a small set of distribution-specific packages and configuration. Updates use Ubuntu APT and Snap | An arm64 board or a newer Ubuntu release becomes a named hardware target |
| Subiquity with interactive storage and identity | The operator chooses the disk and administrator. Ubuntu handles partitioning, bootloader installation and recovery logs. The first version uses Ubuntu's text installer UI | A branded installer frontend can reliably reproduce storage selection, encryption and recovery |
| GTK 3 / Python / Cairo on X11 with Openbox | Local navigation, clock and artwork work without a browser or network service. Openbox supplies global keys, activation and normal dialogs. Simple source files control the entire home screen | Measured idle resource use, HDR or compositor requirements justify a Wayland or other backend |
| Full browser for streaming | Websites retain their own sign-in, updates and media controls. Each app gets a persistent profile. Chrome variants can differ in codec and DRM behavior | A provider publishes a supported Linux TV integration, or playback tests justify a different browser |
| One shared TV account plus separate administrator | The TV account can autologin without exposing the operator's password or granting shell-wide sudo. People with physical access can use its already-signed-in streaming sessions | Product profiles or per-person parental controls are introduced |
| An editable app catalog and up to 15 custom apps | Five launch destinations are available out of the box. Owners can fill the rest of the original 20-slot dock without editing system files | Tile reordering, deletion or a larger catalog needs stable user-defined IDs |
| Mutable package-managed root | Standard Ubuntu troubleshooting and packages work. A/B system images, atomic upgrades and rollback would require a different update and storage design | Field deployments need appliance-grade updates and recovery |

**Resource target.** Minimize work done by the home screen when idle. It reuses a rendered Cairo surface until the hero size changes and updates the clock once a second. Each open browser profile can have its own browser processes and memory cost. Idle RSS, time-to-Home, resume latency and 4K frame rate have no published measurements yet. Record measurements with the display mode, GPU, kernel, browser and number of open apps.

## Installer and boot in the original preview

| Stage | Implementation | What passes to the next stage |
| --- | --- | --- |
| Assemble the shell | `scripts/package`, `packaging/control` | A root-owned, architecture-independent Debian package that can be inspected or installed separately |
| Prepare the ISO | `scripts/build-iso` | A remaster of a pinned Canonical server ISO, with the Debian package, `/autoinstall.yaml`, branded GRUB menu entries and updated media checksums |
| Boot installation media | Upstream GRUB, kernel, initrd and Casper | Existing BIOS and EFI boot records are replayed by xorriso. The HWE menu entry remains available |
| Select an install target | Subiquity reads the profile from the ISO root | Locale, keyboard, network, storage and administrator identity are interactive. The shipping profile contains no target disk or password |
| Populate Ubuntu | Subiquity, curtin and Ubuntu mirrors | A normal target root under `/target`. The installer requires a working mirror. The ISO embeds the Frostline package and fetches its Ubuntu dependencies |
| Configure the appliance | `curtin in-target` installs the package and calls `session/configure-appliance` | A dedicated TV user, LightDM autologin, NetworkManager renderer, graphical boot target, Plymouth theme and first-boot browser service |
| Start the TV session | LightDM loads `frostline.desktop` | The session starts Openbox, a policy authentication agent and the GTK application under the TV user |
| Prepare streaming | `boxos-browser.service` and `ensure-browser` | snapd installs Chromium if missing and systemd retries on failure. A first launch can report that browser setup is still in progress |

The base image digest is pinned in the builder. It was checked against Canonical's signed checksum manifest and CD-image key with fingerprint `843938DF228D22F7B3742BC0D94AA3F0EFE21092`. When advancing the base, authenticate the new manifest, check the exact filename, inspect both GRUB configurations, audit media checksum handling and repeat BIOS and UEFI boot tests. A checksum for a locally built ISO belongs to that build, since generated files contain timestamps and installations can resolve newer Ubuntu packages.

The setup helper serializes concurrent invocations with `flock`. It records the chosen TV user under `/var/lib/boxos-frostline/tv-account` before creating it. It selects a suffix if the original name already exists. A separate Netplan fragment changes the default renderer while preserving installer-written interface definitions. An explicit per-interface renderer can override that default. Test static addressing, Wi-Fi credentials and HDMI audio on the target machine.

## Session, focus and app lifetime

The shell's primary process is a `Gtk.Application` with ID `org.boxos.Frostline`. Openbox binds F1, Super+Home and XF86HomePage to `boxos-home`. A second invocation on the same graphical session bus activates the primary process. It returns to Home and presents its window with an X server timestamp. Keeping this path outside the browser allows Home to work while a provider has keyboard focus.

| User action | State transition |
| --- | --- |
| Select a tab | Replace the body's widgets and update the active nav item. Search focuses the entry. Home focuses its featured action |
| Press an arrow | GTK moves focus spatially. Left/right edit the caret inside a search entry. Enter activates the focused button |
| Open quick settings | A modal two-column panel takes focus. Back closes it. Full settings dismisses it and switches pages |
| Launch a service | Look for an existing window by per-app WM class, with the tracked browser PID as a fallback. Activate a match with `wmctrl` |
| Launch with no existing window | Resolve an installed browser, construct an argument array with an HTTPS destination and per-app profile, then spawn as the TV user. Browser choice is Chrome Stable, Chrome, Chromium, explicit Snap path, then Ubuntu's Chromium wrapper |
| Double-select while opening | Recognize the pending process and report the opening state. Window activation and launch failures are surfaced in the shell |
| Press global Home in the browser | Present the shell. The provider process can continue, including playback. Selecting the tile again resumes its open window |
| Close an external window | Openbox handles Alt+F4. Relaunching the app reuses the profile. Provider-owned state determines where a fresh browser opens |
| End the TV session | Attempt a normal window close and terminate tracked browser processes during application shutdown. Test crash and sleep recovery separately |

Resume currently means returning to a **live window**. Cross-reboot playback position depends on the service and browser profile. A crash-recovery plan, memory limit and background audio policy are open design items. Avoid applying a television user-agent override globally. A provider-specific override should be justified with observed behavior on actual hardware.

## Screen and input design

Home uses a high-contrast header, a branded hero and a horizontally scrollable row of large service tiles. The artwork is local Cairo code. No remote image host controls the boot experience. GTK CSS owns colors, focus treatment and typography. The feature list is local editorial data; it currently links to a service rather than promising an available film. Discover groups the installed services. Search matches app names and categories. Settings delegates system configuration to existing Linux tools.

| Control | Backend | Acceptance check |
| --- | --- | --- |
| Wi-Fi / Ethernet | NetworkManager through `nmtui connect` and `nmtui edit` | Connect to a network, return Home, reboot and verify connectivity |
| Bluetooth | BlueZ and Blueman | Pair the target remote, identify emitted events and reconnect following a cold boot |
| Display | XRandR through ARandR | Detect HDMI, change resolution and recover from an unsupported mode |
| Audio | PipeWire, WirePlumber, pavucontrol, Openbox media-key bindings | Select HDMI or Bluetooth, play audio, adjust volume and verify persistence |
| Power | An explicit Restart / Shut down dialog, followed by `systemctl` | Cancel preserves the session. Confirm performs the requested action under normal system policy |
| App settings | Native app grid and add dialog | Save an HTTPS tile, restart the shell and launch it under its own profile |

Reference input is keyboard or a remote that sends keyboard events. Apple TV 4K remote pairing, native gamepad input, HDMI-CEC, swipe gestures and wake-from-suspend remain hardware work. The system tools still present their upstream desktop or terminal UIs. A later TV-native settings interface should expose state, confirm or roll back disruptive changes, and restore focus on return.

## Files and data boundaries

| Location | Owner and contents |
| --- | --- |
| `/usr/lib/boxos-frostline/` | Distribution package. GTK code, validated catalog, style, setup and session scripts |
| `/usr/share/xsessions/frostline.desktop` | Login-session registration |
| `/usr/share/boxos-frostline/openbox.xml` | Global keyboard and media key bindings |
| `/etc/lightdm/lightdm.conf.d/60-boxos-frostline.conf` | Appliance-specific autologin settings |
| `/usr/share/plymouth/themes/frostline/` | Startup artwork script and theme metadata |
| `$XDG_CONFIG_HOME/boxos-frostline/apps.json` | TV account's custom web apps. Normally under `~/.config`. Each entry contains a display name and HTTPS URL. The current shell writes to a temporary file and renames it |
| `~/.config/frostline/firefox/<id>/` | Firefox profile for a single TV tile in the single-file release |
| `~/snap/chromium/common/frostline/<id>/` | Persistent Chromium profile in a Snap-writable location |
| `~/.config/frostline/<id>/` | Chrome-family profile for the Chrome executable path |
| `/var/log/installer/`, system journal, TV home `.xsession-errors` | Diagnostic information for installer, first boot and graphical session |

The browser handles provider credentials inside the local profile. The shell has no account backend, content scraper, embedded browser debug port or remote administration listener. Launch arguments are passed as an array. Custom tiles accept HTTPS URLs. Keep browser sandboxing enabled in the installed product. A profile is sensitive user data when collecting diagnostics.

Package upgrades replace the package-owned shell files. Running the normal package install alone does not opt a machine into appliance mode. The dedicated ISO provisioner changes the display manager, boot settings and login behavior. The repository does not yet publish an APT feed or provide a signed OS upgrade channel.

## Verification and continuation

| Check | Evidence for the initial implementation | Remaining work |
| --- | --- | --- |
| Input ISO | Checked SHA-256 against Canonical's signed 24.04.5 manifest | Repeat whenever pinning a new point release |
| Distribution package | Built and extracted the Debian package. APT successfully resolved its dependency graph against Noble repositories with recommendations disabled | Track package updates and installed footprint |
| Bootable media | Built an approximately 3.8 GiB ISO. Verified both El Torito entries, installer config, package paths and modified payload checksums | USB and Secure Boot on physical machines |
| VM boot | SeaBIOS reached the branded GRUB menu and Subiquity language screen. OVMF booted the Ubuntu kernel and Casper from the same ISO | Repeat the full installation on UEFI hardware |
| Shell | Six unit tests and a GTK/X11 integration test exercised launch arguments, window reuse, custom data handling, page changes, focus, search and quick settings. The README image was rendered from this shell | Verify with real browser windows and physical remote key repeat |
| Installed TV session | A separate workflow installs the image to a disposable QEMU disk, removes both installer media, boots the disk and looks for the actual Frostline X11 window under the generated TV account | Consult the workflow result below for the tested revision |
| Streaming | Catalog URLs, launch arguments and resume selection logic are covered | Actual provider login, DRM playback, resolution, audio sync and provider-specific Back behavior |
| Hardware | No physical TV box or remote was available for the initial work | Measure device-specific input, output, timing and memory |

The current ISOs are on [Releases](https://github.com/asherpereira/BoxOS_Frostline/releases/tag/v0.1.0-preview.2). For the earlier preview, the [installer build history](https://github.com/asherpereira/BoxOS_Frostline/actions/workflows/installer.yml) contains the downloadable ISO and checksum. The [installed-session verification history](https://github.com/asherpereira/BoxOS_Frostline/actions/workflows/installed-session.yml) contains the guest serial logs. A successful install test prints `Frostline first boot passed for <account>` after finding the shell window. Inspect `install.log` and `first-boot.log` to locate failures. The VM-only cloud-init seed copies the production late commands and supplies a disposable identity and disk layout. The seed and its test service are never included in the production ISO.

The [first installed-session run](https://github.com/asherpereira/BoxOS_Frostline/actions/runs/46090070721) completed appliance provisioning and powered off the installer. The runner then lost access to KVM before QEMU could boot the installed disk. The verifier now tries hardware acceleration on each boot and falls back to software emulation if KVM cannot start. Changes to the VM verifier run this test on pull requests.

### Next milestones and acceptance criteria

1. **Real-device installation.** Record PC model, GPU, firmware mode, output resolution and network link. Install on a spare drive, remove the USB, verify automatic TV login, open a service, return Home, and sign into the separate administrator console. Record time-to-Home and idle resident memory.
2. **Service compatibility.** For each of the five built-ins record the browser build, sign-in result, a ten-minute playback result, selected stream resolution and audio behavior. Establish a desktop YouTube fallback if the TV endpoint redirects. Keep DRM and provider policy differences visible in test results.
3. **Remote and controller layer.** Collect Linux input events from the actual Apple TV remote and one generic gamepad. Specify direction, select, Back, Home and media keys. Test wake, reconnect, long presses and global Home in a provider window.
4. **TV-native settings.** Replace the most-used external dialogs in order of observed friction. A Wi-Fi screen should list signals and active network, accept a passphrase, show errors and restore the tile's focus. Display changes need a timed revert control. Audio needs a test tone and explicit active output.
5. **Library and visual polish.** Add app removal and reorder with persistent unique IDs. If adding a content feed, choose a licensed data source and define cache expiry, offline behavior and provider deep links first. Use permission-cleared logos and artwork. Extend profiles only after defining which browser data they isolate.
6. **Distribution and updates.** Decide on project licensing, distribution naming, release signing, image hosting and an update/rollback mechanism. Maintain offline installation and preserve the boot files used by released Net images. Document arm64 as a separate target with its own boot and hardware acceptance tests.

Spotify customization, Beautiful Lyrics, RPM packaging and deployment to a friend's server came from the early prototype brief. The first Ubuntu release uses Spotify Web and Debian packages. Those integrations, as well as server deployment, each need an owner and a scoped use case before implementation.

## Upstream references

* [Canonical's autoinstall reference](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html)
* [Supplying an autoinstall configuration on installation media](https://canonical-subiquity.readthedocs-hosted.com/en/latest/tutorial/providing-autoinstall.html)
* [Ubuntu image verification and signing-key fingerprints](https://documentation.ubuntu.com/security/software-integrity/image-verification/)
* [Canonical's 24.04.5 installation media](https://releases.ubuntu.com/24.04.5/)
* [xorriso boot image replay](https://manpages.debian.org/unstable/xorriso/xorriso.1.en.html)
