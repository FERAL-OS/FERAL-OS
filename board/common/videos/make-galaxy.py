#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the "galaxy" startup video: a barred spiral galaxy (SBb) fades up out of the dark and
turns slowly until it settles. Then the feralOS word arrives with the version number and name
under it.

usage: make-galaxy.py [--version "0.1.1.1 Ferax"] [--out FILE.mp4]
       make-galaxy.py --still T OUT.png [--version TEXT]    one frame, T seconds in

The version is the first line of the VERSION file. board/common/render-video.sh passes it in
when the image is built. Without one, nothing is shown under the word.
Needs numpy, Pillow, ffmpeg and DejaVu Sans Mono. Run it from anywhere.
"""
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vidkit import (CREAM, JINGLE_AT, clean, JINGLE, ORANGE, H, RATE, W, Glow, Sprite, bell, ease_out, finish,  # noqa: E402
                    fit_text, grain, lowpass_noise, pad, reverb, run, smooth, text_layer,
                    times, wide, wordmark)

NAME = "galaxy"
DEFAULT_OUT = f"{NAME}.mp4"
DUR = 10.6
T_REST = 6.2          # everything has settled by now
T_JINGLE = 4.0         # the first note of the jingle, after the word has arrived
T_WORD = 3.0          # the word starts to arrive
CW, CH = 1600, 900    # the galaxy is drawn bigger than the screen, so it can turn and zoom
TURN, ZOOM = 6.0, 0.12


def smooth_noise(rng, shape, step):
    small = rng.standard_normal((shape[0] // step + 2, shape[1] // step + 2)).astype(np.float32)
    big = np.asarray(Image.fromarray(small, "F").resize((shape[1], shape[0]), Image.BICUBIC))
    return (big - big.mean()) / big.std()


def galaxy():
    """the galaxy and the stars, two pictures the size of the canvas"""
    rng = np.random.default_rng(4)
    yy, xx = np.mgrid[0:CH, 0:CW].astype(np.float32)
    ang = math.radians(-24)
    dx, dy = xx - CW / 2, yy - CH / 2
    u = dx * math.cos(ang) + dy * math.sin(ang)
    v = (-dx * math.sin(ang) + dy * math.cos(ang)) / 0.33
    r = np.hypot(u, v) + 1
    th = np.arctan2(v, u)
    arms = 0.5 + 0.5 * np.cos(2 * (th - 1.7 * np.log(r / 40)))
    dens = np.exp(-r / 230) * (0.35 + 0.65 * arms) + 1.6 * np.exp(-((r / 60) ** 2))
    dens *= 2.5 + 0.1 * smooth_noise(rng, (CH, CW), 3)
    t = np.exp(-((r / 90) ** 2))[..., None]
    col, core = np.array([255, 150, 60.]) / 255, np.array([255, 230, 200.]) / 255
    gal = dens[..., None] * (col * (1 - t) + core * t) * 150
    stars = np.zeros((CH, CW, 3), np.float32)
    hit = rng.random((CH, CW)) > 0.9985
    stars += hit[..., None] * rng.uniform(120, 255, (CH, CW, 1))
    to_img = lambda a: Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))
    return to_img(gal), to_img(stars)


def make_frames(version):
    gal_img, star_img = galaxy()
    rng = np.random.default_rng(11)
    # brighter stars that twinkle, in canvas coordinates
    tw_x, tw_y = rng.uniform(40, CW - 40, 110), rng.uniform(40, CH - 40, 110)
    tw_amp, tw_phase = rng.uniform(110, 255, 110), rng.uniform(0, 6.28, 110)
    tw_rate, tw_start = rng.uniform(1.3, 3.1, 110), rng.uniform(0.2, 2.8, 110)
    k = np.exp(-((np.arange(-2, 3)[:, None] ** 2 + np.arange(-2, 3)[None, :] ** 2) / 1.6)).astype(np.float32)
    # dim the middle so the word reads over the bright core
    ov = Image.new("L", (W, H), 0)
    ImageDraw.Draw(ov).ellipse((W / 2 - 420, H / 2 - 130, W / 2 + 420, H / 2 + 110), fill=150)
    dim = (np.asarray(ov.filter(ImageFilter.GaussianBlur(50)), dtype=np.float32) / 255.0)[..., None]

    word = wordmark(1.1)
    wx, wy = W // 2 - word.width // 2, H // 2 - 10 - word.height // 2
    word_sprite, word_glow = Sprite(word), Glow(word, 20)
    tag = None
    if version:
        tag = Sprite(fit_text(wide(version), 20, CREAM, 760))
        tag_xy = (W // 2 - tag.w // 2, H // 2 + 70)
    speckle = grain()
    cs, cc = np.array([W / 2, H / 2]), np.array([CW / 2, CH / 2])

    def frame_at(t):
        m = 1 - ease_out((t - 0.3) / (T_REST - 0.3))           # 1 while moving, 0 once settled
        delta, s = math.radians(TURN) * m, 1 + ZOOM * m
        kk, c, sn = 1 / s, math.cos(delta), math.sin(delta)
        coef = (kk * c, kk * sn, cc[0] - kk * (c * cs[0] + sn * cs[1]),
                -kk * sn, kk * c, cc[1] - kk * (-sn * cs[0] + c * cs[1]))
        look = lambda img: np.asarray(img.transform((W, H), Image.AFFINE, coef, Image.BICUBIC), dtype=np.float32)
        star_fade = smooth((t - 0.2) / 2.2)
        gal_fade = smooth((t - 0.8) / 3.4) ** 1.4
        frame = look(gal_img) * gal_fade + look(star_img) * star_fade
        # the twinkling stars, put where the turn has moved them
        calm = smooth((t - 3.5) / (T_REST - 3.5))
        for i in range(110):
            p = cs + s * np.array([[c, -sn], [sn, c]]) @ (np.array([tw_x[i], tw_y[i]]) - cc)
            px, py = int(round(p[0])), int(round(p[1]))
            if 2 <= px < W - 2 and 2 <= py < H - 2:
                wave = 1 + 0.45 * math.sin(tw_rate[i] * t * 2.2 + tw_phase[i]) * (1 - calm)
                on = smooth((t - tw_start[i]) / 0.9) * star_fade
                frame[py - 2:py + 3, px - 2:px + 3] += (k * tw_amp[i] * 0.9 * wave * on)[..., None]
        # the word
        w_in = smooth((t - T_WORD) / 1.4)
        frame *= 1 - dim * 0.59 * w_in
        bloom = 0.15 + 1.1 * math.exp(-(((t - T_WORD - 1.0) / 0.55) ** 2))
        word_glow.add(frame, wx, wy, bloom * w_in)
        word_sprite.over(frame, wx, wy - round(5 * (1 - ease_out((t - T_WORD) / 1.6))), w_in)
        # the line, the name and the version
        half = int(250 * ease_out((t - 4.3) / 0.9))
        if half > 0:
            y = H // 2 + 58
            frame[y:y + 2, W // 2 - half:W // 2 + half] = (np.array(ORANGE) * 0.9 + frame[y:y + 2, W // 2 - half:W // 2 + half] * 0.1)
        if tag is not None:
            tag.over(frame, *tag_xy, smooth((t - 4.6) / 0.9))
        frame += speckle
        return np.clip(frame, 0, 255).astype(np.uint8)

    return frame_at


def make_audio():
    n = int(DUR * RATE)
    buf = np.zeros((n, 2))
    t = times(n)
    # an open fifth and a ninth on D that swell out of nothing, and a low drone under them
    pad(buf, [73.42, 110.0, 164.81, 220.0, 329.63], 0.4, 4.2, 4.4, 7.4, 0.045)
    pad(buf, [73.42], 0.2, 3.6, 4.4, 7.4, 0.10, partials=2)
    # a breath of air as the galaxy comes up
    air = lowpass_noise(n, 1800, 7) * smooth((t - 0.6) / 2.2) * (1 - smooth((t - 3.0) / 1.2)) * 0.03
    buf[:, 0] += air
    buf[:, 1] += np.roll(air, 900)
    # stars appearing, as small high pings: (when, pitch in Hz, loudness, left 0 to right 1)
    for when, freq, amp, pan in [
            (1.00, 1108.73, 0.018, 0.28), (1.06, 1479.98, 0.029, 0.39), (1.25, 2217.46, 0.024, 0.46),
            (1.28, 1318.51, 0.014, 0.33), (1.77, 1760.00, 0.026, 0.57), (2.19, 1318.51, 0.021, 0.28),
            (2.25, 880.00, 0.017, 0.66), (2.35, 1760.00, 0.022, 0.54), (2.35, 1318.51, 0.017, 0.27),
            (2.43, 1108.73, 0.024, 0.34), (2.60, 987.77, 0.017, 0.79), (2.76, 880.00, 0.025, 0.56),
            (3.00, 2217.46, 0.027, 0.33), (3.06, 1108.73, 0.024, 0.16), (3.08, 880.00, 0.030, 0.65)]:
        bell(buf, freq, when, 0.7, amp, pan=pan, partials=((1, 1.0), (2.0, 0.2)))
    # a rising shimmer into the word, and the word itself arriving
    rise = lowpass_noise(n, 7000, 9) * smooth((t - 2.0) / 1.0) * (1 - smooth((t - 3.1) / 0.25)) * 0.05
    buf[:, 0] += rise
    buf[:, 1] += np.roll(rise, 700)
    for f, a in [(146.83, 0.10), (220.0, 0.075), (293.66, 0.06), (369.99, 0.04), (440.0, 0.025)]:
        bell(buf, f, 3.2, 2.2, a, pan=0.5)
    # the feral OS jingle, eight glassy notes as the word arrives
    for j, f in enumerate(JINGLE):
        bell(buf, f, T_JINGLE + JINGLE_AT[j], 1.7, 0.045 + 0.008 * j, pan=0.3 + 0.4 * (j % 2))
    sweep = np.sin(2 * math.pi * np.cumsum(73.42 + 73.42 * np.exp(-(t - 3.2) / 0.09) * (t >= 3.2)) / RATE)
    buf[:, 0] += sweep * np.exp(-np.maximum(t - 3.2, 0) / 0.5) * (t >= 3.2) * 0.12
    buf[:, 1] += sweep * np.exp(-np.maximum(t - 3.2, 0) / 0.5) * (t >= 3.2) * 0.12
    # the version name appearing
    bell(buf, 880.0, 3.8, 0.9, 0.03, pan=0.6, partials=((1, 1.0), (2.0, 0.2)))
    return finish(reverb(buf, 2.6, 0.32))


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--version" in argv:
        i = argv.index("--version")
        argv[i + 1] = clean(argv[i + 1])
    run(__doc__, DUR, make_frames, make_audio, DEFAULT_OUT, argv)
