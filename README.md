
<img width="463" height="110" alt="feralos-boot_logo" src="https://github.com/user-attachments/assets/a2b9f4bf-18a5-4c85-834b-86e5d3a0cbdd" />

# Feral OS 🐾

**Assigned feral at boot.**

feral OS is a lightweight, hybrid terminal-based, offline-first Linux distribution with an optional UI, built with Buildroot. It is the operating system for [FERAL](https://github.com/FERAL-OS) (Field Expedient Reconnaissance and Analysis Laboratory) devices.

feral OS is not intended to be a commercial product and any sale of it beyond charging a small fee above cost for physical media distribution is strongly discouraged as it goes against the spirit of the project.

## Principles

- No online accounts. Local Linux user accounts only.
- No required cloud.
- Your data stays on your devices unless you set it up to go somewhere else.
- Modular. 
- Use machine learning when it actually makes sense to (for example, the self-learning battery model)

## Status

Early and in progress. As of 8 December 2026, feral OS boots to a login prompt on the uConsole A-06, on both the built-in screen and HDMI.

Test builds are on the [releases page](https://github.com/FERAL-OS/FERAL-OS/releases) (marked pre-release, so expect rough edges), and you can also [build it from source](docs/BUILDING.md). See [Install](#install) below.

The first release, **Ferax** (0.1.1.x), targets PAW (Peripheral Access Workstation) on the ClockworkPi uConsole with the A-06 core.

A [panel driver](https://github.com/FERAL-OS/uconsole-a06-cwu50-driver) for the newer CWU50 screen is built into feral OS.

## SD card

16GB is the minimum recommended size.

## Supported boards

| Board | Name in file names | Status |
| --- | --- | --- |
| ClockworkPi uConsole, A-06 core (RK3399) | `uconsole-a06` | Works, in testing |

Each board has its own image. An update for one board is refused by any other.

On the uConsole the small boot partition is 512MB on a freshly written card, and it is the part Windows can read. Cards written before that change keep a 64MB one, and `update` works the same on both.

## Install

You need a supported board and a microSD card of at least 16GB. Writing to the card erases everything on it.

1. On the [releases page](https://github.com/FERAL-OS/FERAL-OS/releases), download the file named `feral-<board>-<version>-sdcard.img.xz` (a snapshot has its date and time instead of a version), using the board name from the table above. Only use the one for your board, and not the `feral-update` file, which is for the `update` command. The `source-and-licences` zip holds the source code of the software in the image.
2. Write it to the card. With [balenaEtcher](https://etcher.balena.io/) or Raspberry Pi Imager (choose "Use custom"), pick the `.img.xz` file as it is. On Linux:

   ```bash
   xz -dc feral-<board>-<version>-sdcard.img.xz | sudo dd of=/dev/sdX bs=4M status=progress conv=fsync
   ```

   Replace `/dev/sdX` with your card. Check with `lsblk` first, because the wrong device loses its data.
3. Put the card in the device and switch it on. The first boot takes a little longer while the data partition grows to fill the card.
4. Log in as `root` with the password `feral`. This password is public, so SSH stays off until you change it.
5. Run `passwd` to set your own password, then `wifi` to join a network, then `reboot`.
6. After that you can log in over SSH as `root`. The device's address is shown at login. On your network it appears as `FERAL-<name>-<board>`, for example `FERAL-PAW-UCONSOLE-A06`.

## Using it

| Command | Does |
| --- | --- |
| `update` | Installs the newest release, then restarts. `update --file` installs an update file from the current folder or the boot partition. `update --no-reboot` stops before the restart, and `update help` lists the rest. |
| `wifi` | Joins a network. |
| `wifipower` | WiFi power saving makes SSH sluggish. By default it is switched off while you are logged in over SSH or the device is charging, and left on otherwise to save battery. `wifipower ssh off` and `wifipower charging off` turn each of those off. |
| `brightness` | Shows or sets the screen brightness (uConsole). Try `brightness up`, `down`, `min`, `max` or a number. `brightness off` turns the screen off and any key turns it back on. The Fn brightness keys work too, and the level is kept across reboots. |
| `textsize` | Shows or sets the size of the text on screen: `textsize medium`, `large`, `huge` or `default`, or `textsize up` and `down`. The size is kept across reboots. Going back to `default` needs a reboot. |
| `battery` | Shows the battery level, power draw, capacity, condition and time left. The PAW works the level out itself, because the chip's number is unreliable, and learns the capacity and drain of your battery as you use it. While charging it says how long until it is full, rough at first and better once it has timed a charge. It warns at 15% and 10% and shuts down cleanly at 5%. `battery model` shows what it has learned, `battery power` shows how many watts each gear and screen brightness uses, and `battery export` prints it all as CSV. Other programs can read `/run/feral/battery/status`, and scripts in `/etc/battery.d/` run on low, critical, shutdown, plugged and unplugged. |
| `diag` | Prints what is needed to work out a problem, in one block: the build, the battery, the temperature, the network and the last lines of the kernel log. It leaves out passwords, the WiFi name and hardware addresses. It does show the IP address, so have a look before you post it somewhere public. Save it with `diag > /tmp/diag.txt` or copy it into a bug report. |
| `clock` | The screensaver, and a big clock with the date and the battery level. After 5 minutes with nothing typed the screen dims to brightness 2 and shows the clock, and after 30 minutes of clock the backlight turns off. Any key brings everything back. The clock moves a little every minute, more than the width of the digits, so no pixel stays lit in one place. `clock saver 10m` changes the delay and `clock saver 10m 1h` changes the screen off time too (`off` for either to switch it off). A mouse or trackball does not wake it, because a bump of the trackball is not someone being there; `clock mouse wake` makes it count. Running `clock` by hand does the same thing at once. The date is day-month-year and the time is 24 hour by default: `clock date mdy` or `ymd` and `clock time 12h` change that, and `clock settings` shows the settings. It does not start during an update, or when the battery is at 15% or less and not charging, so the warnings are seen. The settings are kept across reboots. |
| `boot` | How feral OS starts up. The startup video is the boot screen, and it is any .mp4, with its own sound. There are eight built-in ones, all made when the image is built (see docs/BUILDING.md), and they all play the same eight-note jingle. `classic-ribbon` is the default: ribbons of light gather into the feralOS word, f e r a l light up one note at a time, then the OS together, and the cat's tail swishes (about 11 seconds). `classic-crt` is a power-on self test: a screen switches on, a boot log types itself with clicks and beeps, and a scan line glitches down the screen and leaves the logo (about 11 seconds). `galaxy` is a barred spiral (SBb) galaxy that fades up out of the dark and turns until it settles, with the feralOS word and the version number and name under it (about 11 seconds). `sunbeam` is a dark room where a beam of sunlight slides in and dust drifts through it, with the word and the version under it, inspired by the PS3 startup (about 10 seconds). `win98` is a retro 90s splash: a drifting cloudy sky, the word, the version and a sliding bar (11 seconds). `documentary` is a pixel art nature programme where a cat wakes in the night grass (11 seconds). `electrician` is pixel art where a dog noses a switch, the wire lights up and the lamp finds a calico cat (11 seconds). `satire` is the galaxy as an over the top film trailer played by strings (23 seconds). The version comes from the first line of the `VERSION` file. `boot video` shows what plays, `boot video list` lists them, `boot video NAME` picks one and plays it, `boot video off` and `boot video on` switch it, `boot video mute` and `boot video unmute` keep the video but drop the sound, and `boot video test` plays it now. Add your own with `boot video add FILE.mp4` and remove it with `boot video remove NAME`. A 1280x720 file fills the screen exactly, any other shape is scaled to fit with black bars. Use H.264 and AAC at 30 fps or less (the CPU decodes it, there is no hardware decoding yet), up to 50 MB. Yours are kept in `/etc/feral/video`, survive updates, and win over a built-in one with the same name. Without a network, put the .mp4 files in a folder called `video` on the card's boot partition and they are added at the next boot. The choice is kept across reboots and updates. `boot video volume 20` sets the level (0 to 100, 0 is silent, the default is 35, and 100 is very loud) and plays it at that level. To change the volume of anything else, run `alsamixer`. It is scaled to whatever the screen is. |
| `volume` | (uConsole specific) The sound volume, 0 to 100, kept across reboots and updates. `volume` shows it, `volume 60` sets it, `volume up` and `volume down` move it by five, `volume mute` and `volume unmute` silence it and bring it back. 100 is the loudest the speaker plays cleanly, and each point down is half a decibel quieter. The startup chime follows it. When headphones are plugged in the sound switches to them by itself (stereo, and quieter, since headphones are far more sensitive); the speaker is mono. |
| `speaker-eq` | An equalizer for the uConsole speaker, which is small and thin on bass. `speaker-eq` shows the ten bands, `speaker-eq 500 4` sets the 500 Hz band to +4 dB (bands are 31 63 125 250 500 1k 2k 4k 8k 16k, gains run from -30 to 9), `speaker-eq reset` goes back to the starting curve, `speaker-eq flat` sets every band to 0, `speaker-eq off` and `speaker-eq on` switch it, and `speaker-eq test` plays the startup video and chime. It applies to everything that plays sound, headphones included, and survives updates. |
| `help` | Lists the commands that have help. `help textsize` shows the help of one. It also shows the shell's own built-in commands. |
| `credits` | Who made feral OS and the open source projects it is built from. |

To update without a network, copy `feral-update-<board>.tar` from the releases page onto the card's small boot partition (the one your computer can see) and boot it. The device installs it, deletes it and restarts.

If a new version fails to start, the device falls back to the one that worked. See [BUILDING.md](docs/BUILDING.md) for more.

## Roadmap

Subject to change. Ferax was released in December 2026.

| Major Release | Adds |
| --- | --- |
| **Ferax** (0.1.1.x) | First release: PAW on the uConsole A-06 |
| **Chowder** | Whisker support |
| **Catnip** | STALK support |

## Versions

Before stable, versions are `0.base.feature.release`. A change in the base number means a new Buildroot base, so apps need rebuilding.

## Licence

feral OS is licensed under [GPL-3.0](LICENSE). Linux kernel code, including drivers and kernel patches, is GPL-2.0 unless otherwise stated. Third-party packages keep their own licences.

## AI use

feral is made with AI assistance for prototyping, UI design, debugging and sanity checking.

## Legal

© 2026 Z.A (TheRealZAW, https://calicosunbeam.org) and contributors. Third party components remain under their respective licences. Contributions are accepted under the same licence as the part of the project they change.

feral OS™ is an unregistered trademark of this project, developed in the United Kingdom since May 2026. All rights in the name are reserved, including the right to bring a claim for passing off. Modified versions may describe themselves as a modified version of feral OS, but must not call themselves feral OS or present themselves as official. Contributing changes back to the main project is highly encouraged.

Linux® is a registered trademark of Linus Torvalds. ClockworkPi and uConsole are referenced only to identify compatible hardware. All other trademarks belong to their respective owners.

You are responsible for following the radio laws where you use this software. It is provided without warranty, to the extent permitted by law. See LICENSE.

:3
