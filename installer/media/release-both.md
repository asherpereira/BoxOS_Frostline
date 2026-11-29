Choose **one** bootable ISO. Attach it directly as your VM's virtual DVD.

| Download | When to use it |
| --- | --- |
| **[Full ISO](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.2/BoxOS-Frostline-0.1.0-amd64-Full.iso)** | Self-contained. Installs Ubuntu, the Frostline TV desktop and Firefox even with the VM network adapter disconnected. Use 4 GiB RAM or more. |
| **[Network ISO](https://github.com/asherpereira/BoxOS_Frostline/releases/download/v0.1.0-preview.2/BoxOS-Frostline-0.1.0-amd64-Net.iso)** | Smaller initial download. At boot it downloads the Full image from this GitHub release over HTTPS, verifies its embedded SHA-256 and runs the same installer. Use 6 GiB RAM or more and a DHCP Ethernet adapter (VM NAT works). The initial download saves space on the host; the guest still transfers the Full image. |

Choose an x86-64 VM with 2 CPUs and an empty 24 GiB disk. Remove the virtual DVD after setup. On Apple Silicon, choose x86_64 emulation in UTM. Each ISO has an optional SHA-256 file. Streaming services require Internet access.
