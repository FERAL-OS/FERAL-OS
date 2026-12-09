#!/bin/bash
# SPDX-License-Identifier: GPL-3.0-or-later
# Quick checks, not a full build. Run from the repo root: .github/check.sh
# Needs shellcheck, gcc, ImageMagick, make and git.
set -u
failed=0
bad() { echo "FAIL: $*"; failed=1; }
tmp=$(mktemp -d) || exit 1
trap 'rm -rf "$tmp"' EXIT

echo "== shell scripts"
while read -r f; do
    sh -n "$f" || bad "$f does not parse"
    shellcheck -s sh -S error "$f" || bad "shellcheck: $f"
done < <({
    grep -rlI '^#!/bin/sh' board
    find board -path '*/rootfs-overlay/*' \( -name '*.sh' -o -path '*/etc/default/*' \)
} | sort -u)

echo "== update splash"
for def in "" -DTEST; do
    # shellcheck disable=SC2086
    gcc -Wall -Werror $def -o "$tmp/splash" package/feral-splash/feral-splash.c ||
        bad "feral-splash.c $def"
done

gcc -Wall -Werror -o "$tmp/dock" package/feral-dock/feral-dock.c || bad "feral-dock.c"
gcc -Wall -Wextra -Werror -o "$tmp/keys" package/feral-keys/feral-keys.c || bad "feral-keys.c"

echo "== pictures"
for png in package/feral-splash/update.png package/feral-dock/dock.png board/common/boot-logo.png; do
    read -r format w h < <(identify -format '%m %w %h\n' "$png")
    [ "${format:-}" = PNG ] || { bad "$png is not a PNG"; continue; }
    case $png in
        */boot-logo.png)
            [ "$w" -le 1280 ] && [ "$h" -le 720 ] || bad "$png must be at most 1280x720" ;;
    esac
done

echo "== build config"
version=2026.11
git -c advice.detachedHead=false clone -q --depth 1 --branch $version https://github.com/buildroot/buildroot.git "$tmp/br" ||
    { bad "cannot fetch Buildroot $version"; exit 1; }
for config in configs/*_defconfig; do
    make -s -C "$tmp/br" O="$tmp/out" BR2_EXTERNAL="$PWD" "$(basename "$config")" >/dev/null ||
        { bad "$config does not load"; continue; }
    # a misspelt or unmet option is silently dropped, so look for each one
    while read -r line; do
        grep -qFx -- "$line" "$tmp/out/.config" || bad "$config: $line was ignored"
    done < <(grep '^BR2_' "$config")
done

[ $failed = 0 ] && echo "All checks passed"
exit $failed
