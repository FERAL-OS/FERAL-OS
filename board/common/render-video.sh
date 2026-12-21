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
"$py" "$s/make-video.py" --out "$out/classic-ribbon.mp4" &&
"$py" "$s/make-crt.py" --out "$out/classic-crt.mp4" &&
"$py" "$s/make-galaxy.py" --version "$version" --out "$out/galaxy.mp4" &&
"$py" "$s/make-sunbeam.py" --version "$version" --out "$out/sunbeam.mp4" &&
"$py" "$s/make-win98.py" --version "$version" --out "$out/win98.mp4" || { echo "render-video: rendering failed" >&2; exit 1; }
chmod 0644 "$out"/*.mp4
