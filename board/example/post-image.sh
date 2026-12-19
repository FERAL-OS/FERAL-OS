#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Make the files an update needs: the system, a description of it and its
# picture, all named after this board.
set -e
board=$(basename "$(dirname "$0")")
cd "$BINARIES_DIR"
xz -T0 -c rootfs.ext4 > "feral-update-$board.img.xz"
{
    cat "$TARGET_DIR/etc/feral-release"
    echo "size=$(stat -c %s "feral-update-$board.img.xz")"
    echo "sha256=$(sha256sum "feral-update-$board.img.xz" | cut -d' ' -f1)"
} > "feral-update-$board.txt"
mv feral-update.ppm.gz "feral-update-$board.ppm.gz"
# the one file people download to update; the loose ones are for devices that predate it
tar -cf "feral-update-$board.tar" "feral-update-$board.txt" "feral-update-$board.img.xz" \
    "feral-update-$board.ppm.gz"
