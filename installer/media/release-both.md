## Existing installations

If you installed 0.1, sign in as the administrator in a text console and run the following commands. This is a one-time upgrade. Your disk, TV account and custom apps are preserved. Chromium uses its own sign-ins.

```bash
curl -fLO https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.2.0/boxos-frostline_0.2.0_amd64.deb
curl -fLO https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.2.0/boxos-frostline_0.2.0_amd64.deb.sha256
sha256sum -c boxos-frostline_0.2.0_amd64.deb.sha256 && sudo apt install ./boxos-frostline_0.2.0_amd64.deb
```

Reboot after the package installs. Future releases can be installed from **Settings → Software updates**. Ubuntu system security updates continue through APT.

## New installations

**[Full ISO](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.2.0/BoxOS-Frostline-0.2.0-amd64-Full.iso)** installs offline and can be flashed to a reusable USB. Use 4 GiB of RAM and an empty 24 GiB disk for a VM.

**[Tiny Net ISO](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.2.0/BoxOS-Frostline-0.2.0-amd64-Net.iso)** boots the same installer using GitHub downloads. Use DHCP Ethernet or VM NAT, 6 GiB of RAM, and disable Secure Boot for the unsigned Net loader.

## TV experience

Home features real film art and service marks. The right-side quick settings panel supports D-pad navigation and Back. Add people under **Settings → Household profiles**. **Apps → App Store** downloads Gallery and Timer from this release for the selected profile. Chromium opens each web app in its own kiosk profile. YouTube uses its TV interface and Stremio has a local streaming service.
