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
  dosfstools mtools genimage \
  python3-numpy python3-scipy python3-pil ffmpeg fonts-dejavu-core
```

The last line is only for the startup videos (see below). Set `FERAL_SKIP_VIDEO=1` to build
without them.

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

Log in as `root` with the password `feral`. This is public, so SSH stays off
until you change it: run `passwd` on the device, then reboot. The new password
survives updates.

To build with your own password instead, run `make menuconfig`, go to
`System configuration > Root password`, then rebuild (`make`). Buildroot keeps
what you type in its `.config`, as plain text unless you enter a hash. Never
commit it.

## Storage

feral OS runs from the SD card. The A-06 core used for development has no eMMC.

## Card layout

| Partition | What it holds |
| --- | --- |
| 3 | boot script (`boot.cmd`) and `slot.env` |
| 4 | system A, including its kernel |
| 5 | system B, empty until the first update |
| 6 | data: your changes to `/etc`, and `/root` |

The two system slots are 2GB each, and 16GB is the minimum recommended card
size. The data partition grows to fill the rest of the card on first boot. Slot
sizes are fixed when the card is flashed.

## WiFi

Type `wifi` on the device, or set it up from a PC: on the card's boot partition,
fill in `wpa_supplicant.conf.example` and rename it to `wpa_supplicant.conf`. At
the next boot the file is moved off that partition.

## Updates

`update` writes the newest release into whichever system is not running, then
restarts into it after five seconds. `update --no-reboot` stops before that, and
`reboot` switches when you are ready. If the new one does not finish booting,
the device restarts and the old one comes back by itself. `update --snapshot`
takes untested builds too.

An update can also be dropped onto the boot partition from another computer:
`feral-update-<board>.tar`. At the end of boot, `S99sideload`
checks the board, that it is newer and the SHA-256 sum, installs it with
`update --file`, removes the file and restarts. A file that fails is renamed
to `.failed` so it is not tried every boot.

Startup videos work the same way. Every `.mp4` in a `video` folder on the boot
partition is added early in boot by `S06videos` (the way `boot video add` does it, into
`/etc/feral/video`, which is kept across updates) and removed from the card. One that
cannot be added is left alone and the reason is in `boot.log`.

The startup video is any `.mp4`, played by ffmpeg (`boot video` in the image): the
picture to the screen, scaled to fit, and the sound through ALSA at 44.1 kHz. It plays
from `S02bootvideo`, right after `S01bootpic` has frozen the screen, and `S99zclear`
waits for it to finish before clearing the screen, for up to 15 seconds after a 3 second pause.
The built-in videos are 9.6 to 11.3 seconds long.

The eight built-in videos are not stored in the repo. Each build makes them, in the post-build
step, with `board/common/render-video.sh`, so changing a script or the logo is all it takes
to change a video:

| Video | Script | Notes |
| --- | --- | --- |
| `classic-ribbon` | `board/common/videos/make-video.py` | the chime comes from `make-chime.py`; ends on the cat logo |
| `classic-crt` | `board/common/videos/make-crt.py` | its sound is made in the script; ends on the cat logo |
| `galaxy` | `board/common/videos/make-galaxy.py` | a barred spiral (SBb) galaxy; the first line of `VERSION` is shown under the word |
| `sunbeam` | `board/common/videos/make-sunbeam.py` | inspired by the PS3 startup; the first line of `VERSION` is shown under the word |
| `win98` | `board/common/videos/make-win98.py` | a retro 90s splash; the first line of `VERSION` is shown under the word |
| `documentary` | `board/common/videos/make-documentary.py` | pixel art night scene; the first line of `VERSION` is shown under the title |
| `electrician` | `board/common/videos/make-electrician.py` | pixel art dog, switch, lamp and calico cat; the version is shown under the logo |
| `satire` | `board/common/videos/make-satire.py` | the galaxy as a film trailer played by strings, about 23 seconds; the version is shown under the logo |

A board chooses which of these are built with the `VIDEO_` lines in its
`rootfs-overlay/usr/lib/feral/board.conf` (`y` or `n`; a missing line means `y`).

All eight play the same jingle, D F# A D F# going up, then E C# D to settle (eight notes): the same notes in the same order with the same gaps between them (the timing of the sunbeam video), each in its own sound (`JINGLE` and `JINGLE_AT` in `vidkit.py`, and the `ribbon` melody and coda in `make-chime.py`; `.github/check.sh` checks they agree). `galaxy`, `sunbeam` and `win98` share `vidkit.py` and the word from `logo-parts/wordmark.png`. The
build machine needs python3 with numpy, scipy and Pillow, ffmpeg and DejaVu Sans Mono (on
Debian: `python3-numpy python3-scipy python3-pil ffmpeg fonts-dejavu-core`). Rendering all
eight takes a few minutes and adds about 21 MB to the image. If the tools are missing the
build stops and says which, or set `FERAL_SKIP_VIDEO=1` for a quick local build without the
videos. Each script can also be run by hand: `--out FILE.mp4` picks where the video goes, and
`--still T OUT.png` (all but `make-video.py`) writes one frame to look at. The classic videos
start and end on `board/common/logo-parts/feral-logo.png`. That picture is made from `stage.png`
and the tail drawn in `make-video.py`, so after changing either, run `make-video.py --logo` to
write it again (`make-video.py --check` checks it, and `.github/check.sh` runs it).

PAW checks for releases once a day when WiFi is set up. `update on boot` also
checks while booting, and `update off` stops all checking.
Updates are checked against a SHA-256 sum but are not signed yet.

While updating, the device shows the picture belonging to the version it is
installing. To change it for the next release, replace
`package/feral-splash/update.png` with any PNG and commit it. It is shrunk to
fit 960x540; keep the bottom 70 pixels clear for the progress bar. After
changing it in a local build, run `make feral-splash-rebuild all`.

The kernel's boot logo is `board/common/boot-logo.png`. It is plain black now, because the
startup video does the showing, so it is only seen for a moment before the video starts, or
if the video is off. The cat picture it used to be is kept in
`board/common/logo-parts/feral-logo.png`: the videos use it as their finishing picture, and
you can copy it over `boot-logo.png` to bring it back. It is made, not drawn by hand:
`make-video.py --logo` takes `board/common/logo-parts/stage.png` (the picture without the
cat's tail) and draws the tail on it, which lets the video draw the tail in any pose. Any PNG works as the boot logo. It is shown at its real
size, up to 1280x720 (not transparent), and it is reduced to 224 colours. It is not shown
if the screen area is smaller than the picture, such as when booting with HDMI attached
and a full-screen picture. After changing it in a local build, run
`make linux-rebuild all`.

Updates never change the bootloader or the boot script. Changes to those need
the card flashing again.

## Boot log

The FAT boot partition holds `boot.log` (this boot) and `boot.prev.log` (the one
before). Put the card in a PC to read them. `boot.log` is saved early in boot,
again once everything has started, and at shutdown, so it helps diagnose display
or driver problems without a serial adapter. feral's own entries start with
`feral:`; on the device, run `dmesg | grep feral:`.

## Upgrade path

The first target kernel is Linux 6.6 LTS. The planned upgrade target is 6.18
(the next LTS). When upgrading, update `BR2_LINUX_KERNEL_LATEST_6_6=y` to
`BR2_LINUX_KERNEL_LATEST_6_18=y` in `configs/feral_uconsole_a06_defconfig`,
verify patch applicability, and test.

## Adding a board

`board/example` is an empty copy of everything a board folder holds, with a note in
each file on what goes there and what the uConsole A06 puts in its own. Nothing in
it is built. Copy it to `board/NAME`, write `configs/feral_NAME_defconfig` from the
`defconfig.example` inside, and fill it in. What a board leaves out of its
`board.conf` (battery numbers, startup video, sound card, speaker equalizer) it
simply goes without. `board/common` is shared by every board, so it must not name
a chip, a codec or a card.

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

U-Boot patches in `board/uconsole-a06/patches/uboot/`:

| Patch | Source | Notes |
|---|---|---|
| 0001-add-board-clockworkpi-a06.patch | Armbian, ported to 2026.01 | Board DTS, defconfig |
| 0002-rk3399-always-init-rkclk.patch | Piotr Szczepanik (Armbian) | Force clock init |

## AXP20x power management

A patch for AXP20x (battery/power management) is not included yet.

## What a successful build proves

A successful `make` means the toolchain compiled. It does not mean the image
boots. Test by writing to SD and powering on the hardware.
