#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The "electrician" startup video: a dog noses the switch and the lamp finds a cat.

    make-electrician.py [--version "0.1.1.1 Ferax"] [--out electrician.mp4]
    make-electrician.py --still T OUT.png [--version "..."]
"""
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vidkit as k

DUR, PRESS, T_J = 11.0, 2.6, 3.0
ORANGE, OFF, BLACK = (255, 122, 0), (92, 62, 50), (8, 8, 14)
PATH = [(34, 116), (34, 16), (220, 16), (220, 30)]


def font(size, weight="-Bold"):
    return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVuSansMono{weight}.ttf", size)


def ramp(t, a, b):
    return min(1.0, max(0.0, (t - a) / (b - a)))


def wordmark():
    w = np.array(Image.open(k.WORD).convert("RGBA"))
    parts, _ = ndimage.label(w[..., 3] > 40)        # drop the stray specks around the letters
    size = np.bincount(parts.ravel())
    w[(size[parts] < 200) & (parts > 0), 3] = 0
    w = Image.fromarray(w)
    return w.crop(w.getbbox()).resize((460, 100), Image.LANCZOS)


def wire(d, upto):
    """the wire, lit orange for the first `upto` pixels from the switch"""
    d.line(PATH, fill=OFF, width=2)
    for (x0, y0), (x1, y1) in zip(PATH, PATH[1:]):
        length = abs(x1 - x0) + abs(y1 - y0)
        if upto <= 0:
            break
        s = min(1.0, upto / length)
        d.line([(x0, y0), (round(x0 + (x1 - x0) * s), round(y0 + (y1 - y0) * s))], fill=ORANGE, width=2)
        upto -= length
    for x, y in [(34, 70), (34, 34), (70, 16), (115, 16), (160, 16), (200, 16)]:
        d.rectangle([x - 2, y - 2, x + 3, y + 3], fill=(200, 200, 210))


def dog(d, t):
    """walks in from the right, noses the switch, then wags"""
    B, D, N = (190, 128, 74), (122, 76, 48), (20, 14, 18)
    walk = ramp(t, 0.4, 2.3)
    x = round(110 * (1 - walk))
    push = -1 if PRESS <= t < PRESS + 0.25 else (1 if 2.3 <= t < PRESS else 0)
    step = int(t * 8) % 2 if 0 < walk < 1 else -1
    bob = 1 if step == 1 else 0

    def p(*pts):
        return [(px + x, py - bob) for px, py in pts]

    def box(x0, y0, x1, y1, dx=0):
        return [x0 + x + dx, y0 - bob, x1 + x + dx, y1 - bob]

    for i, (lx, c) in enumerate([(60, D), (76, D), (55, B), (71, B)]):
        lift = 2 if step >= 0 and (i in (1, 2)) == (step == 0) else 0
        d.rectangle([lx + x, 138, lx + x + 3, 150 - lift], fill=c)
    wag = round(math.sin(t * 11) * 3) if t > T_J + 0.3 else 0
    d.polygon(p((76, 133), (83 + wag, 122), (86 + wag, 124), (80, 137)), fill=B)
    d.ellipse(box(51, 129, 81, 144), fill=B)
    d.polygon(p((48 + push, 128), (55 + push, 123), (62, 133), (54, 140)), fill=B)
    d.ellipse(box(43, 120, 57, 133, push), fill=B)
    d.ellipse(box(39, 125, 50, 132, push), fill=(240, 214, 180))
    d.rectangle(box(38, 125, 40, 128, push), fill=N)
    d.rectangle(box(47, 123, 48, 124, push), fill=N)
    d.ellipse(box(51, 121, 57, 133, push), fill=D)
    d.line(p((53, 135), (60, 130)), fill=(214, 60, 60), width=2)


def cat(img, open_, t):
    """a calico, sitting, facing us, tail on the floor"""
    WHITE, DARK, LINE = (246, 240, 230), (34, 28, 40), (196, 188, 178)
    tip = 1 if math.sin(t * 2.2) > 0.6 else 0
    shape = Image.new("1", img.size, 0)                 # the outline of the whole cat
    s = ImageDraw.Draw(shape)
    s.line([(228, 148), (240, 148), (245, 144), (245, 138 - tip)], fill=1, width=4, joint="curve")
    s.polygon([(215, 130), (225, 130), (231, 139), (232, 150), (208, 150), (209, 139)], fill=1)
    s.polygon([(210, 116), (215, 120), (225, 120), (230, 116), (230, 130), (226, 134),
               (214, 134), (210, 130)], fill=1)
    coat = Image.new("RGB", img.size, WHITE)            # the patches, clipped to that outline
    c = ImageDraw.Draw(coat)
    c.polygon([(208, 114), (220, 118), (218, 126), (208, 129)], fill=ORANGE)   # left of the face
    c.polygon([(222, 118), (232, 114), (232, 129), (225, 126)], fill=DARK)     # right of the face
    c.ellipse([222, 134, 236, 148], fill=ORANGE)                               # flank
    c.ellipse([204, 140, 215, 152], fill=DARK)                                 # other hip
    c.rectangle([233, 134, 248, 152], fill=ORANGE)                             # tail
    c.rectangle([242, 134, 248, 142], fill=DARK)                               # tail tip
    img.paste(coat, (0, 0), shape)
    d = ImageDraw.Draw(img)
    d.line([(220, 141), (220, 149)], fill=LINE)                                # front legs
    d.rectangle([219, 129, 221, 129], fill=(232, 130, 140))                    # nose
    for ex in (213, 223):
        if open_ == 2:
            d.rectangle([ex, 123, ex + 3, 126], fill=(150, 205, 70))
            d.rectangle([ex + 2, 123, ex + 2, 126], fill=BLACK)
        else:
            d.line([(ex, 126), (ex + 3, 126)], fill=BLACK)


def frames(version):
    word = wordmark()

    def at(t):
        # the lamp flickers once as it catches
        lit = 1.0 if t >= T_J + 0.2 else (0.8 if T_J <= t < T_J + 0.08 else 0.0)
        img = Image.new("RGB", (320, 180), (24, 20, 38))
        if lit:
            glow = Image.new("L", (320, 180), 0)
            g = ImageDraw.Draw(glow)
            g.polygon([(206, 46), (234, 46), (296, 150), (144, 150)], fill=int(70 * lit))
            g.ellipse([144, 140, 296, 160], fill=int(90 * lit))
            img.paste((255, 214, 130), (0, 0), glow)
        d = ImageDraw.Draw(img)
        d.fontmode = "1"
        d.rectangle([0, 150, 320, 180], fill=(16, 12, 24))
        wire(d, ramp(t, PRESS, T_J) * 300)
        d.rectangle([24, 116, 46, 140], fill=(235, 235, 240), outline=(120, 120, 130))
        on = t >= PRESS
        d.rectangle([31, 119, 39, 127] if on else [31, 123, 39, 131],
                    fill=(70, 200, 110) if on else (255, 80, 70))
        d.polygon([(208, 30), (232, 30), (242, 46), (198, 46)], fill=(232, 178, 50))
        d.ellipse([214, 43, 226, 54], fill=(255, 245, 190) if lit else (96, 92, 100))
        dog(d, t)
        eyes = 0 if t < 3.6 else (1 if t < 3.85 else 2)
        if any(b <= t < b + 0.18 for b in (6.2, 8.8, 9.15)):
            eyes = 0
        if lit:                                  # nobody knows the cat is there until now
            cat(img, eyes, t)
        if t > 5.6:
            d.text((115, 160), "wired with love"[:int((t - 5.6) * 16)], font=font(10), fill=(255, 255, 255))
        out = img.resize((1280, 720), Image.NEAREST).convert("RGBA")
        shown = ramp(t, T_J + 0.2, T_J + 1.0)
        if shown > 0:
            w = word.copy()
            w.putalpha(word.getchannel("A").point(lambda v: int(v * shown)))
            out.alpha_composite(w, (240, 225))
            if version:
                v = Image.new("L", (320, 180), 0)
                vd = ImageDraw.Draw(v)
                vd.fontmode = "1"
                vd.text((117, 90), version, font=font(9, ""), fill=int(255 * shown), anchor="mm")
                out.paste((255, 214, 130), (0, 0), v.resize((1280, 720), Image.NEAREST))
        a = np.asarray(out.convert("RGB"))
        fade = min(1.0, t / 0.4, max(0.0, (DUR - t) / 0.6))
        return a if fade >= 1 else (a * fade).astype(np.uint8)

    return at


def audio():
    buf = np.zeros((int(DUR * k.RATE), 2))
    k.pad(buf, [73.42, 146.83, 220.0, 369.99], 2.9, 4.0, 8.2, 10.8, 0.040)
    # little paw steps, then the click of the switch
    for i in range(8):
        k.bell(buf, 150 + 20 * (i % 2), 0.45 + 0.23 * i, 0.03, 0.10, pan=0.75 - 0.07 * i, partials=((1, 1.0),))
    n = int(0.03 * k.RATE)
    i0 = int(PRESS * k.RATE)
    click = k.lowpass_noise(n, 3000, 4) * np.exp(-k.times(n) / 0.004)
    buf[i0:i0 + n] += (click / abs(click).max() * 0.35)[:, None]
    for i, (o, f) in enumerate(zip(k.JINGLE_AT, k.JINGLE)):
        k.bell(buf, f, T_J + o, 0.9, 0.09, pan=0.35 + 0.15 * (i % 3))
    return k.finish(k.reverb(buf, 2.2, 0.28, seed=8))


def main():
    argv = sys.argv[1:]
    if "--version" in argv:
        i = argv.index("--version")
        argv[i + 1] = re.sub(r"[^A-Za-z0-9 .+_-]", "", argv[i + 1]).strip()[:40]
    k.run(__doc__, DUR, frames, audio, "electrician.mp4", argv)


if __name__ == "__main__":
    main()
