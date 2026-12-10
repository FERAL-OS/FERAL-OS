# SPDX-License-Identifier: GPL-3.0-or-later
# show the version and this device's address at login, in orange
feral_commit=$(sed -n 's/^commit=//p' /etc/feral-release 2>/dev/null | cut -c1-7)
feral_built=$(sed -n 's/^built=//p' /etc/feral-release 2>/dev/null)
feral_ver=$(sed -n 's/^version=//p' /etc/feral-release 2>/dev/null)
if [ -n "$feral_commit" ]; then
    feral_date=$(date -u -d "@$feral_built" '+%Y-%m-%d %H:%M' 2>/dev/null)
    printf '\033[33m%s\033[0m\n' "feral OS ${feral_ver:+$feral_ver }($feral_commit${feral_date:+, built $feral_date UTC})"
fi
unset feral_commit feral_built feral_ver feral_date
feral_ip=$(ip -4 -o addr show scope global 2>/dev/null |
    awk '{ sub(/\/.*/, "", $4); printf "%s%s %s", (NR > 1 ? ", " : ""), $2, $4 }')
if [ -n "$feral_ip" ]; then
    printf '\033[33m%s\033[0m\n' "IP: $feral_ip"
elif [ -f /etc/wifi.conf ]; then
    printf '\033[33m%s\033[0m\n' "IP: none yet, WiFi may still be connecting"
fi
unset feral_ip
feral_bat=$(battery line 2>/dev/null)
[ -n "$feral_bat" ] && printf '\033[33m%s\033[0m\n' "Battery: $feral_bat"
unset feral_bat
