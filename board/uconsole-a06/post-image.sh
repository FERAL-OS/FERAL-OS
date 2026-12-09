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
cp feral-update.ppm.gz "feral-update-$board.ppm.gz"
# the old names, for cards installed before the board was in them.
# Remove once none are left; feral-update.ppm.gz is already there.
cp "feral-update-$board.img.xz" feral-update.img.xz
cp "feral-update-$board.txt" feral-update.txt
