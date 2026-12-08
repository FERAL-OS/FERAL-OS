# SPDX-License-Identifier: GPL-3.0-or-later
cat /run/feral-update-failed /run/feral-update 2>/dev/null |
    while IFS= read -r line; do printf '\033[33m%s\033[0m\n' "$line"; done
