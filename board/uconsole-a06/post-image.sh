#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Make the two files an update needs: the system and a description of it.
set -e
xz -T0 -c "$BINARIES_DIR/rootfs.ext4" > "$BINARIES_DIR/feral-update.img.xz"
{
    cat "$TARGET_DIR/etc/feral-release"
    echo "size=$(stat -c %s "$BINARIES_DIR/feral-update.img.xz")"
    echo "sha256=$(sha256sum "$BINARIES_DIR/feral-update.img.xz" | cut -d' ' -f1)"
} > "$BINARIES_DIR/feral-update.txt"
