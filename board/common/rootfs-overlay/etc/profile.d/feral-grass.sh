# SPDX-License-Identifier: GPL-3.0-or-later
# "touch grass" cannot be done from in here. Every other touch works as normal.
# To really make a file called grass: touch ./grass
touch() {
    if [ $# -eq 1 ] && [ "$1" = grass ]; then
        echo "touch: grass: not found on this device. It is outside."
        echo "Take the PAW with you. Bring snacks."
        return 1
    fi
    command touch "$@"
}
