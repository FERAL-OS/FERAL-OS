# SPDX-License-Identifier: GPL-3.0-or-later
# shared by the scripts that deal with partitions and slot.env
# Copy uconsole-a06/rootfs-overlay/usr/lib/feral/slots.sh. feral_disk finds the disk we
# booted from and feral_slot reads feral.slot= from the kernel command line; both work on
# any board that boots from a block device with the layout in genimage.cfg.
