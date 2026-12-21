#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Renders the built-in startup videos into the image being built. The boards' post-build.sh
# runs it with the target directory. Nothing is stored as an .mp4 in the repo: change a
# script in board/common/videos (or the logo) and the next build has the new video.
#
# Needs on the build machine: python3 with numpy, scipy and Pillow, ffmpeg, and DejaVu
# Sans Mono (Debian: python3-numpy python3-scipy python3-pil ffmpeg fonts-dejavu-core).
# FERAL_SKIP_VIDEO=1 skips it, for a quick local build that does not need the videos;
# the image then has no built-in videos, and the startup screen stays black.
target=${1:?usage: render-video.sh TARGET_DIR}
here=$(cd "$(dirname "$0")" && pwd)
root=${BR2_EXTERNAL_FERAL_PATH:-$here/../..}
out=$target/usr/share/feral/video

if [ "${FERAL_SKIP_VIDEO:-}" = 1 ]; then
    echo "render-video: FERAL_SKIP_VIDEO=1, so the image has no startup videos" >&2
    exit 0
fi

# the system python, not one Buildroot built, which would not have numpy
py=/usr/bin/python3
[ -x "$py" ] || py=python3
missing=
"$py" -c 'import numpy, scipy, PIL' 2>/dev/null || missing="$missing python3-numpy python3-scipy python3-pil"
command -v ffmpeg >/dev/null || missing="$missing ffmpeg"
[ -f /usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf ] || missing="$missing fonts-dejavu-core"
if [ -n "$missing" ]; then
    echo "render-video: cannot render the startup videos, this machine lacks:$missing" >&2
    echo "render-video: install them (apt install$missing), or set FERAL_SKIP_VIDEO=1" >&2
    exit 1
fi

version=$(head -n 1 "$root/VERSION" 2>/dev/null)
mkdir -p "$out" || exit 1
s=$here/videos
echo "render-video: rendering the startup videos for ${version:-no version}"
# which ones this board wants: the VIDEO_ lines in its board.conf, which the board's overlay
# has already put in the target. n leaves a video out; anything else, or no line, builds it.
conf=$target/usr/lib/feral/board.conf
want() {
    (
        # shellcheck disable=SC1090
        [ ! -f "$conf" ] || . "$conf"
        eval "[ \"\${$1:-y}\" != n ]"
    )
}
# render NAME SETTING SCRIPT [ARGS...]
render() {
    name=$1 setting=$2 script=$3
    shift 3
    # the target directory is kept between builds, so clear out an earlier copy first
    rm -f "$out/$name.mp4"
    want "$setting" || { echo "render-video: leaving out $name ($setting=n)"; return 0; }
    "$py" "$s/$script" "$@" --out "$out/$name.mp4" && chmod 0644 "$out/$name.mp4" ||
        { echo "render-video: rendering $name failed" >&2; exit 1; }
}
render classic-ribbon VIDEO_CLASSIC_RIBBON make-video.py
render classic-crt VIDEO_CLASSIC_CRT make-crt.py
render galaxy VIDEO_GALAXY make-galaxy.py --version "$version"
render sunbeam VIDEO_SUNBEAM make-sunbeam.py --version "$version"
render win98 VIDEO_WIN98 make-win98.py --version "$version"
render documentary VIDEO_DOCUMENTARY make-documentary.py --version "$version"
render electrician VIDEO_ELECTRICIAN make-electrician.py --version "$version"
render satire VIDEO_SATIRE make-satire.py --version "$version"
