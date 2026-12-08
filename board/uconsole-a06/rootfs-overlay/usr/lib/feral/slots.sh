# SPDX-License-Identifier: GPL-3.0-or-later
# shared by the scripts that deal with partitions and slot.env

# the SD card we booted from, ready for a partition number: /dev/mmcblk2p
feral_disk() {
    dev=$(awk '$5 == "/" { print $3 }' /proc/self/mountinfo | tail -n 1)
    name=$(basename "$(readlink -f "/sys/dev/block/$dev")")
    echo "/dev/${name%[0-9]}"
}

feral_slot() {
    sed -n 's/.*feral\.slot=\([ab]\).*/\1/p' "${CMDLINE:-/proc/cmdline}"
}

# read one value from slot.env: slot_get FILE KEY
slot_get() {
    sed -n "s/^$2=//p" "$1" 2>/dev/null | head -n 1
}

# slot_set SLOT TRY: write slot.env on the boot partition
slot_set() {
    m=$(mktemp -d) || return 1
    mount -t vfat "$(feral_disk)3" "$m" || { rmdir "$m"; return 1; }
    printf 'slot=%s\ntry=%s\ntried=0\n' "$1" "$2" > "$m/slot.new" &&
        mv "$m/slot.new" "$m/slot.env"
    r=$?
    umount "$m" && rmdir "$m"
    return $r
}
