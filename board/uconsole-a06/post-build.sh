#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
mkdir -p "$TARGET_DIR/data"
install -m 0644 "$(dirname "$0")/wpa_supplicant.conf.example" "$BINARIES_DIR/"
# which version this is, so that update can tell what is newer
{
    echo "commit=$(git -C "$BR2_EXTERNAL_FERAL_PATH" rev-parse HEAD 2>/dev/null || echo unknown)"
    echo "built=$(date -u +%s)"
    # the number and name, set by hand in the VERSION file at the top of the repo
    echo "version=$(head -n 1 "$BR2_EXTERNAL_FERAL_PATH/VERSION" 2>/dev/null || echo unknown)"
    # which hardware, so that update never installs another board's system
    echo "board=$(basename "$(dirname "$0")")"
} > "$TARGET_DIR/etc/feral-release"
# the startup videos, made now from the scripts in board/common/videos, with this version on them
sh "$BR2_EXTERNAL_FERAL_PATH/board/common/render-video.sh" "$TARGET_DIR" || exit 1
# an empty data partition for a freshly flashed card
"$HOST_DIR/sbin/mkfs.ext4" -q -F -L data "$BINARIES_DIR/data.ext4" 256M
