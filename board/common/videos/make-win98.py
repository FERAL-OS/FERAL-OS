#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the "win98" startup video: a retro 90s splash, a cloudy sky and a sliding bar.

    make-win98.py [--version "0.1.1.1 Ferax"] [--out win98.mp4]
    make-win98.py --still T OUT.png [--version "..."]
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vidkit as k

DUR = 11.0
T_J = 3.0     # when the jingle starts
W, H = 1280, 720
BAR = 44      # height of the sliding bar at the bottom
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"


def clouds():
    """soft cloud cover that wraps left to right, so it can drift for ever"""
    rng = np.random.default_rng(98)
    total = np.zeros((H, W))
    for cells, weight in ((5, 1.0), (10, 0.55), (20, 0.3), (40, 0.16), (80, 0.08)):
        g = rng.random((cells * 9 // 16 + 2, cells)).astype(np.float32)
        g = np.hstack([g[:, -2:], g, g[:, :2]])
        step = W // cells
        big = Image.fromarray(g).resize((g.shape[1] * step, g.shape[0] * step), Image.BICUBIC)
        total += weight * np.asarray(big)[:H, 2 * step:2 * step + W]
    total /= total.max()
    return np.clip((total - 0.42) / 0.3, 0, 1)


def make_frames(version):
    t_y = np.linspace(0, 1, H)[:, None]
    sky = (1 - t_y) * np.array([18, 88, 190]) + t_y * np.array([150, 205, 248])
    sky = np.repeat(sky[:, None, :], W, axis=1).astype(np.int16)
    lift = (255 - sky).astype(np.int16)
    alpha = (clouds() * 245).astype(np.int16)

    # the real wordmark, with the white letters made black so they read against the sky
    word = np.array(Image.open(k.WORD).convert("RGBA"))
    rgb = word[..., :3].astype(int)
    word[rgb.max(axis=2) - rgb.min(axis=2) < 90, :3] = 12
    parts, _ = ndimage.label(word[..., 3] > 40)     # drop the stray specks around the letters
    size = np.bincount(parts.ravel())
    word[(size[parts] < 200) & (parts > 0), 3] = 0
    word = Image.fromarray(word).resize((800, 171), Image.LANCZOS)

    top = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(top)
    top.alpha_composite(word, (240, 250))
    small = ImageFont.truetype(F % "-Bold", 30)
    if version:
        d.text((1036, 455), version, font=small, fill=(12, 12, 12), anchor="rs")

    # one repeat of the bar: deep blue to pale blue and back
    x = np.arange(W)
    mix = (0.5 - 0.5 * np.cos(2 * np.pi * x / 640))[:, None]
    bar = ((1 - mix) * np.array([0, 0, 128]) + mix * np.array([120, 200, 255])).astype(np.uint8)
    bar = np.repeat(bar[None], BAR, axis=0)

    def frame_at(t):
        a = np.roll(alpha, int(t * 22), axis=1)
        f = sky + ((lift.astype(np.int32) * a[..., None]) >> 8).astype(np.int16)
        img = Image.fromarray(f.astype(np.uint8))
        shown = min(1.0, max(0.0, (t - 0.5) / 1.2))
        if shown:
            img.paste(top, (0, 0), top.getchannel("A").point(lambda p: int(p * shown)))
        out = np.array(img)
        out[H - BAR:] = np.roll(bar, int(t * 420), axis=1)
        fade = min(1.0, t / 0.5, max(0.0, (DUR - t) / 0.5))
        if fade < 1:
            out = (out * fade).astype(np.uint8)
        return out

    return frame_at


def make_audio():
    """a warm, airy 90s startup: swelling chords, a harp run, the jingle, a last glow"""
    n = int(DUR * k.RATE)
    buf = np.zeros((n, 2))
    # D major, G major, A major, then home to D
    k.pad(buf, [73.42, 146.83, 220.0, 369.99, 440.0], 0.1, 1.6, 2.8, 4.2, 0.050)
    k.pad(buf, [98.0, 196.0, 293.66, 392.0, 493.88], 3.0, 4.2, 5.0, 6.2, 0.042)
    k.pad(buf, [110.0, 220.0, 329.63, 440.0, 554.37], 5.2, 6.0, 6.6, 7.6, 0.042)
    k.pad(buf, [73.42, 146.83, 293.66, 369.99, 440.0, 587.33], 6.8, 7.8, 8.8, 10.8, 0.050)
    # a harp run climbing into the jingle
    for i, f in enumerate([146.83, 220.0, 293.66, 369.99, 440.0, 587.33, 739.99, 880.0]):
        k.bell(buf, f, 1.0 + i * 0.2, 1.1, 0.035, pan=0.15 + 0.1 * i, partials=((1, 1.0), (2.0, 0.4), (3.0, 0.15)))
    box = ((1, 1.0), (4.0, 0.25), (9.0, 0.08))
    for i, (offset, f) in enumerate(zip(k.JINGLE_AT, k.JINGLE)):
        k.bell(buf, f, T_J + offset, 1.2, 0.075, pan=0.35 + 0.15 * (i % 3), partials=box)
    # sparkles over the last chord
    for i, f in enumerate([1174.66, 1479.98, 1760.0, 2349.32]):
        k.bell(buf, f, 7.5 + i * 0.12, 1.5, 0.022, pan=0.2 + 0.2 * i)
    return k.finish(k.reverb(buf, 3.0, 0.42, seed=8), fade_out=1.2)

if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--version" in argv:
        i = argv.index("--version")
        argv[i + 1] = re.sub(r"[^A-Za-z0-9 .+_-]", "", argv[i + 1]).strip()[:40]
    k.run(__doc__, DUR, make_frames, make_audio, "win98.mp4", argv)
