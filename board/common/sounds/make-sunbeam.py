#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the "sunbeam" startup video: a dark room, with a beam of sunlight sliding in as a cloud
passes and dust drifting through it. The feralOS word appears on the dark side with the
version under it. Inspired by the PS3 startup.

usage: make-sunbeam.py [--version "0.1.1.1 Ferax"] [--out FILE.mp4]
       make-sunbeam.py --still T OUT.png [--version TEXT]    one frame, T seconds in

The version is the first line of the VERSION file. Without one, nothing is shown under the word.

Needs numpy, Pillow, ffmpeg and DejaVu Sans Mono. Run it from anywhere.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vidkit import (CREAM, JINGLE, JINGLE_AT, clean, fit_text, wide, H, RATE, W, Glow, Sprite, bell, ease_out, finish, grain,  # noqa: E402
                    lowpass_noise, pad, reverb, run, smooth, text_layer, times, wordmark)

NAME = "sunbeam"
DEFAULT_OUT = f"{NAME}.mp4"
DUR = 9.6
T_JINGLE = 3.4          # the first note of the jingle, after the word has arrived
S_REST = W * 0.62 + H * 0.35          # where the beam finally lies (across x*0.62+y)
T_WORD = 3.0


def make_frames(version):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    idx = ((xx * 0.62 + yy) * 2).astype(np.int32)           # which beam position each pixel is at
    axis = np.arange(0, 1600, 0.5, dtype=np.float32)
    fade = np.clip(1 - (yy / H) * 0.55, 0.3, 1)[..., None]
    # a warm patch of light on the floor, to the right
    floor = (np.exp(-(((np.arange(H) - H * 1.02) / 110.0) ** 2))[:, None]
             * np.exp(-(((np.arange(W) - W * 0.78) / 380.0) ** 2))[None, :])[..., None].astype(np.float32)
    rng = np.random.default_rng(9)
    mx, my = rng.uniform(0, W, 260), rng.uniform(0, H, 260)
    mvx, mvy = rng.uniform(40, 150, 260), rng.uniform(-60, 60, 260)
    mr, mu = rng.uniform(1.0, 3.2, 260), rng.uniform(0.3, 1.0, 260)
    bx, by = rng.uniform(0, W, 12), rng.uniform(0, H, 12)
    bvx, bvy = rng.uniform(30, 90, 12), rng.uniform(-40, 40, 12)
    br, ba = rng.uniform(12, 26, 12), rng.uniform(14, 34, 12)

    word = wordmark(1.05)
    wx0, wy = round(W * 0.30 - word.width / 2), round(H * 0.46 - word.height / 2)
    word_sprite, word_glow = Sprite(word), Glow(word, 18)
    tag = Sprite(fit_text(wide(version), 20, CREAM, 560)) if version else None
    tx, ty = round(W * 0.30), round(H * 0.46 + 82)
    speckle = grain()

    def frame_at(t):
        p = ease_out((t - 0.5) / 3.6)                          # how far the beam has come
        s0 = S_REST - 760 * (1 - p)
        cloud = 1 - 0.16 * math.exp(-(((t - 2.3) / 0.3) ** 2))   # a thin cloud passes over
        inten = smooth((t - 0.4) / 3.0) * cloud
        band = np.exp(-(((axis - s0) / 150) ** 2))[idx][..., None]
        soft = np.exp(-(((axis - s0) / 420) ** 2))[idx][..., None]
        room = smooth(t / 1.2)
        frame = np.empty((H, W, 3), np.float32)
        frame[:] = np.array([14, 9, 7.], np.float32) * room
        frame += band * fade * np.array([255, 190, 110.], np.float32) * 0.85 * inten
        frame += soft * np.array([90, 45, 12.], np.float32) * inten
        frame += floor * np.array([255, 160, 70.], np.float32) * 0.9 * (inten * smooth((p - 0.25) / 0.75))
        # dust, drifting and slowing to rest, brightest where the beam is
        tau = 10 * ease_out(t / 7.0)
        mfade = smooth((t - 0.8) / 2.0)
        x, y = (mx + mvx * tau) % W, (my + mvy * tau) % H
        inb = np.exp(-((((x * 0.62 + y) - s0) / 260) ** 2))
        alpha = np.minimum(1, 0.15 + inb * 0.9) * mu * mfade
        dust = Image.new("L", (W * 2, H * 2), 0)
        d = ImageDraw.Draw(dust)
        for i in range(260):
            r = mr[i] * 2
            d.ellipse((x[i] * 2 - r, y[i] * 2 - r, x[i] * 2 + r, y[i] * 2 + r), fill=int(255 * alpha[i]))
        dust = np.asarray(dust.resize((W, H), Image.BOX).filter(ImageFilter.GaussianBlur(0.8)), dtype=np.float32)[..., None] / 255
        frame *= 1 - dust
        frame += dust * np.array([255, 225, 180.], np.float32)
        # a few big soft out-of-focus specks, nearer the camera
        bok = Image.new("L", (W // 2, H // 2), 0)
        bd = ImageDraw.Draw(bok)
        for i in range(12):
            bxx, byy = (bx[i] + bvx[i] * tau) % W / 2, (by[i] + bvy[i] * tau) % H / 2
            r = br[i] / 2
            bd.ellipse((bxx - r, byy - r, bxx + r, byy + r), fill=int(ba[i] * mfade * (0.3 + inb[i])))
        bok = np.asarray(bok.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(3)), dtype=np.float32)[..., None] / 255
        frame += bok * np.array([255, 200, 140.], np.float32)
        # the word, on the dark side of the room
        w_in = smooth((t - T_WORD) / 1.2)
        bloom = 0.12 + 0.9 * math.exp(-(((t - T_WORD - 0.9) / 0.5) ** 2))
        gx = wx0 - round(14 * (1 - ease_out((t - T_WORD) / 1.6)))
        word_glow.add(frame, gx, wy, bloom * w_in)
        word_sprite.over(frame, gx, wy, w_in)
        if tag:
            tag.over(frame, tx - tag.w // 2, ty, smooth((t - 4.4) / 0.8))
        frame += speckle
        return np.clip(frame, 0, 255).astype(np.uint8)

    return frame_at


def make_audio():
    n = int(DUR * RATE)
    buf = np.zeros((n, 2))
    t = times(n)
    # a warm chord (D, A, E, F sharp, A) that swells as the sun comes out, and a breath of air
    pad(buf, [73.42, 146.83, 220.0, 329.63, 369.99, 440.0], 0.4, 3.6, 4.2, 7.2, 0.040)
    air = lowpass_noise(n, 900, 17) * smooth((t - 0.5) / 2.5) * (1 - smooth((t - 3.0) / 2.5)) * 0.06
    buf[:, 0] += air
    buf[:, 1] += np.roll(air, 1100)
    # the feral OS jingle (JINGLE in vidkit.py) on a music box, a note at a time as the light spreads
    box = ((1, 1.0), (4.0, 0.25), (9.0, 0.08))
    when = [T_JINGLE + o for o in JINGLE_AT]
    amps = [0.05, 0.05, 0.05, 0.09, 0.06, 0.05, 0.05, 0.08]
    melody = list(zip(when, JINGLE, amps))
    for at, f, a in melody:
        bell(buf, f, at, 0.9, a, pan=0.35 + 0.3 * ((int(at * 10) % 3) / 2), partials=box)
    # the word arriving: a soft low bloom
    for f, a in [(146.83, 0.09), (220.0, 0.07), (293.66, 0.05), (440.0, 0.03)]:
        bell(buf, f, 3.05, 2.4, a, partials=((1, 1.0), (2.0, 0.3)))
    # a long soft chime on D as the last line settles
    for f, a in [(587.33, 0.045), (880.0, 0.04), (1479.98, 0.03)]:
        bell(buf, f, when[-1], 1.8, a, partials=box)
    return finish(reverb(buf, 2.2, 0.28, seed=8))


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--version" in argv:
        i = argv.index("--version")
        argv[i + 1] = clean(argv[i + 1])
    run(__doc__, DUR, make_frames, make_audio, DEFAULT_OUT, argv)
