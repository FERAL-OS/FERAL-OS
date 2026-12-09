# SPDX-License-Identifier: GPL-3.0-or-later
# show this device's address at login, in orange
feral_ip=$(ip -4 -o addr show scope global 2>/dev/null |
    awk '{ sub(/\/.*/, "", $4); printf "%s%s %s", (NR > 1 ? ", " : ""), $2, $4 }')
if [ -n "$feral_ip" ]; then
    printf '\033[33m%s\033[0m\n' "IP: $feral_ip"
elif [ -f /etc/wifi.conf ]; then
    printf '\033[33m%s\033[0m\n' "IP: none yet, WiFi may still be connecting"
fi
unset feral_ip
