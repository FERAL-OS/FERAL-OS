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
echo "== boot logo"
if python3 -c "import numpy, scipy, PIL" 2>/dev/null; then
    python3 board/common/videos/make-video.py --check || bad "logo picture"
    # the startup videos are rendered at build time; make sure each script still draws a frame
    if [ -f /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf ]; then
        s=board/common/videos
        python3 $s/make-galaxy.py --still 7.9 "$tmp/a.png" --version "0.0.0.0 Check" >/dev/null || bad "make-galaxy.py"
        python3 $s/make-sunbeam.py --still 7.9 "$tmp/s.png" --version "0.0.0.0 Check" >/dev/null || bad "make-sunbeam.py"
        python3 $s/make-win98.py --still 7.9 "$tmp/w.png" --version "0.0.0.0 Check" >/dev/null || bad "make-win98.py"
        python3 $s/make-documentary.py --still 7.9 "$tmp/d.png" --version "0.0.0.0 Check" >/dev/null || bad "make-documentary.py"
        python3 $s/make-electrician.py --still 8.0 "$tmp/e.png" --version "0.0.0.0 Check" >/dev/null || bad "make-electrician.py"
        python3 $s/make-satire.py --still 12.0 "$tmp/t.png" --version "0.0.0.0 Check" >/dev/null || bad "make-satire.py"
        python3 $s/make-crt.py --still 6.0 "$tmp/c.png" >/dev/null || bad "make-crt.py"
        # every video plays the same jingle: the same eight notes in the same order and timing
        python3 - <<'PY' || bad "the startup videos do not all play the same jingle"
import importlib.util, sys
sys.path.insert(0, "board/common/videos")
def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
import vidkit
chime = load("chime", "board/common/videos/make-chime.py")
crt = load("crt", "board/common/videos/make-crt.py")
pre = chime.PRESETS["ribbon"]
ribbon = [round(hz, 2) for _, hz, _ in pre["melody"] + pre["coda"]]
assert ribbon == vidkit.JINGLE == crt.JINGLE, (ribbon, vidkit.JINGLE, crt.JINGLE)
starts = [s for s, _, _ in pre["melody"] + pre["coda"]]
rib_at = [round(s - starts[0], 2) for s in starts]
assert rib_at == vidkit.JINGLE_AT == crt.JINGLE_AT, (rib_at, vidkit.JINGLE_AT, crt.JINGLE_AT)
PY
    else
        echo "skipped the video scripts: needs DejaVu Sans Mono"
    fi
else
    echo "skipped: needs numpy, scipy and Pillow"
fi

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
