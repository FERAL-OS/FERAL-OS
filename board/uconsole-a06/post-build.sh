#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
BOARD_DIR=$(dirname "$0")
install -m 0644 -D "$BOARD_DIR/extlinux.conf" "$BINARIES_DIR/extlinux/extlinux.conf"
