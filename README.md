
<img width="463" height="110" alt="feralos-boot_logo" src="https://github.com/user-attachments/assets/a2b9f4bf-18a5-4c85-834b-86e5d3a0cbdd" />

# Feral OS 🐾

**Assigned feral at boot.**

feral OS is a lightweight, hybrid terminal-based, offline-first Linux distribution with an optional UI, built with Buildroot. It is the operating system for [FERAL](https://github.com/FERAL-OS) (Field Expedient Reconnaissance and Analysis Laboratory) devices.

feral OS is not intended to be a commercial product.

## Principles

- No online accounts. Local Linux user accounts only.
- No required cloud.
- Your data stays on your devices unless you set it up to go somewhere else.
- Modular. Computer Lego. Bring your own bullshit.

## Status

Early and in progress. As of 8 December 2026, feral OS boots to a login prompt on the uConsole A-06, on both the built-in screen and HDMI.

There is nothing to download yet, but you can [build it from source](docs/BUILDING.md).

The first release, **Ferax** (0.1.1.x), targets PAW (Peripheral Access Workstation) on the ClockworkPi uConsole with the A-06 core.

A [panel driver](https://github.com/FERAL-OS/uconsole-a06-cwu50-driver) for the newer CWU50 screen is built into feral OS.

## SD card

16GB is the minimum recommended size.

## Roadmap

Subject to change. Ferax is expected in late December 2026.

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

:3
