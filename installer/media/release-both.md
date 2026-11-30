Choose one bootable x86-64 installer.

| Download | What you need |
| --- | --- |
| **[Full ISO · offline installer](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.2/BoxOS-Frostline-0.1.0-amd64-Full.iso)** | Contains Ubuntu, the custom Frostline desktop, Firefox and the packages required to install them. Use 4 GiB RAM. |
| **[Net ISO · tiny network installer](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.2/BoxOS-Frostline-0.1.0-amd64-Net.iso)** | Contains the bootloader and network startup script. It fetches its kernel, initrd and the Full payload from this GitHub release over HTTPS, then verifies the Full payload before starting setup. Use 6 GiB RAM, DHCP Ethernet or VM NAT, and disable Secure Boot for this unsigned loader. |

**For an offline USB**, flash the Full ISO to a spare USB stick (4 GB or larger) as a disk image. Flashing erases that stick. Boot the target PC from it and select the internal drive in setup. Keep the stick to install this version again, even without access to GitHub. The installed home screen and local settings work offline. Streaming and fetching future updates use the Internet.

**For a VM**, choose x86-64, two CPUs and an empty 24 GiB disk. Attach either ISO as the virtual DVD, then eject it after setup. The similarly named kernel and initrd assets are downloaded automatically by the Net installer. SHA-256 files are available for both ISOs.
