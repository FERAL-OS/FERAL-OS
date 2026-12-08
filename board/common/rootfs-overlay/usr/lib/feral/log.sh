# SPDX-License-Identifier: GPL-3.0-or-later
# feral's entries in the kernel log, and so in boot.log on the boot partition.
# note: log only. say: also show on screen, in orange. paint: orange, no newline.
# (boot.cmd turns the console's colour 3 into orange)
paint() {
    if [ -t 1 ]; then
        printf '\033[33m%s\033[0m' "$*"
    else
        printf '%s' "$*"
    fi
}
note() {
    { echo "feral: $*" > "${KMSG:-/dev/kmsg}"; } 2>/dev/null
    return 0
}
say() {
    paint "$*"
    echo
    note "$*"
}
