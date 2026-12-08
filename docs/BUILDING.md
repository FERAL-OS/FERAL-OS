# Building feral OS

Target: ClockworkPi uConsole with A-06 core (RK3399), V5 mainboard, CWU50 screen.

## Prerequisites

Buildroot 2026.11, cloned next to this repo:

```
parent/
  buildroot/
  FERAL-OS/
```

Host packages needed:

```bash
apt-get install gcc g++ make git python3 python3-dev \
  libssl-dev swig bc flex bison cpio rsync unzip \
  dosfstools mtools genimage
```

## First build

```bash
cd buildroot
make BR2_EXTERNAL=../FERAL-OS feral_uconsole_a06_defconfig
make
```

Output is in `buildroot/output/images/sdcard.img`.

## Writing the SD card

Find your SD card device (e.g. `/dev/sdX` or `/dev/mmcblkX`), then:

```bash
sudo dd if=output/images/sdcard.img of=/dev/sdX bs=4M status=progress conv=fsync
```

Do not write to the wrong device. Double-check with `lsblk` before running dd.

## Root password

The build does not set a root password by default. To set one, run
`make menuconfig`, go to `System configuration > Root password`, set your
password, then rebuild (`make`). The password is stored hashed in the
rootfs overlay. Never commit plaintext passwords.

## SD card device node

The uConsole A-06 has built-in eMMC on the core module (appears as mmcblk0).
The SD card slot appears as mmcblk1. The extlinux.conf and genimage.cfg use
mmcblk1p4 for the rootfs. If your board shows the SD card at a different
device node, edit `board/uconsole-a06/extlinux.conf` before building.

Verify after first boot with `lsblk`.

## Boot log

The init script `/etc/init.d/S02dmesg-save` saves the kernel log to
`/var/log/boot.log` on every boot. Useful for diagnosing display or driver
issues without a serial adapter.

## Upgrade path

The first target kernel is Linux 6.6 LTS. The planned upgrade target is 6.18
(the next LTS). When upgrading, update `BR2_LINUX_KERNEL_LATEST_6_6=y` to
`BR2_LINUX_KERNEL_LATEST_6_18=y` in `configs/feral_uconsole_a06_defconfig`,
verify patch applicability, and test.

## Patches

Kernel patches in `board/uconsole-a06/patches/linux/` are applied by Buildroot
in filename order:

| Patch | Source | Notes |
|---|---|---|
| 0001-rockchip-suspend.patch | Autianic | Rockchip SIP and suspend driver |
| 0002-clockworkpi-dts-a06.patch | Autianic | A06 device tree for Linux |
| 0003-backlight-ocp8178.patch | Autianic | OCP8178 backlight driver |
| 0004-panel-cwu50.patch | FERAL-OS, ported to 6.6 | CWU50 MIPI DSI panel driver |
| 0005-clockworkpi-dts-uconsole.patch | Autianic | uConsole DTS adjustments |

U-Boot patches in `board/uconsole-a06/patches/u-boot/`:

| Patch | Source | Notes |
|---|---|---|
| 0001-add-board-clockworkpi-a06.patch | Armbian, ported to 2026.01 | Board DTS, defconfig |
| 0002-rk3399-always-init-rkclk.patch | Piotr Szczepanik (Armbian) | Force clock init |

## AXP20x power management

A patch for AXP20x (battery/power management) is intentionally excluded from
the first boot. Add it as a separate step once basic boot is verified.

## What a successful build proves

A successful `make` means the toolchain compiled. It does not mean the image
boots. Test by writing to SD and powering on the hardware.
