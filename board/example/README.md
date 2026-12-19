# Example board

A starting point for a new device. Nothing in this folder is built: no file in
`configs/` points here, so the build server and `.github/check.sh` ignore it
(the scripts in it are still checked for syntax). To add a board, copy it:

```
cp -r board/example board/my-board
```

then rename it to match your device, because the folder name becomes the board
name that `update` uses to refuse another board's system. Next, write
`configs/feral_my_board_defconfig` starting from `defconfig.example`, and go
through the files below. Every value that you must set is written `CHANGEME`, so
`grep -rn CHANGEME board/my-board` lists what is left. Each one says at the top what it is for and what the
uConsole A06 puts in its own.

| File | What it is |
|------|------------|
| `defconfig.example` | The Buildroot settings: CPU, kernel, bootloader, which feral packages. Copy it to `configs/` under a real name. |
| `linux.fragment` | Kernel options the device needs on top of the default. |
| `uboot.fragment` | Bootloader options, if the board uses U-Boot. |
| `patches/linux`, `patches/uboot` | Patches for the kernel and bootloader, applied by Buildroot in name order. |
| `busybox.fragment` | Extra BusyBox applets. |
| `boot.cmd` | The boot script: picks system slot a or b and falls back. Written for U-Boot. |
| `genimage.cfg` | The disk layout: bootloader, boot partition, rootfs a and b, data. |
| `post-build.sh`, `post-image.sh` | Work out the release file and the update files. They name everything after the folder, so they work as they are. |
| `wpa_supplicant.conf.example` | The WiFi file people fill in on the boot partition. |
| `rootfs-overlay/usr/lib/feral/board.conf` | Facts about the hardware that it cannot report: battery, startup chime, sound card, speaker equalizer. |
| `rootfs-overlay/usr/bin/audio-route` | Sets the sound codec's mixer so sound comes out. |
| `rootfs-overlay/etc/asound.conf` | The default sound device, rewritten by `speaker-eq`. |
| `rootfs-overlay/usr/lib/feral/slots.sh` | Finds the disk and the running slot. |
| `rootfs-overlay/etc/init.d/*`, `usr/bin/*` | Boot-time and board-specific commands. Most are the same on every board and could move to `board/common`. |

The things every board gets for free are in `board/common`: the startup chime,
`boot`, `speaker-eq`, `battery`, `help`, and the rest. They ask the board only
through `board.conf` and the small scripts above, so a board that leaves a
setting out simply goes without that feature.
