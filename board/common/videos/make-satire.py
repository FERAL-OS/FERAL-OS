#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the "satire" startup video: the galaxy as an over the top film trailer for feral OS, played
by strings. A rating card, hyperspace, a record scratch, two explosions, a dog in a space helmet,
critic quotes and a meow. It is about 23 seconds long, so it is not the default.

usage: make-satire.py [--version "0.1.1.1 Ferax"] [--out FILE.mp4]
       make-satire.py --still T OUT.png [--version TEXT]    one frame, T seconds in

The version is the first line of the VERSION file. board/common/render-video.sh passes it in
when the image is built. The cat and the dog are the ones drawn in make-electrician.py.
Needs numpy, Pillow, ffmpeg and DejaVu Sans Mono. Run it from anywhere.
"""
import importlib.util
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from vidkit import (CREAM, FONT, JINGLE_AT, clean, JINGLE, ORANGE, H, RATE, W, Glow, Sprite, bell, ease_out, finish,  # noqa: E402
                    fit_text, grain, lowpass_noise, pad, reverb, run, smooth, text_layer,
                    times, wide, wordmark)

HERE = os.path.dirname(os.path.abspath(__file__))
BOLD = FONT.replace("SansMono", "Sans-Bold")
DUR = 15.0            # the galaxy part
T_REST = 6.2          # everything has settled by now
T_JINGLE = 4.0         # the first note of the jingle, after the word has arrived
T_WORD = 3.2          # the word starts to arrive
INTRO, FREEZE_AT, FREEZE, OUTRO = 2.2, 1.45, 2.4, 3.2
TOTAL = INTRO + DUR + FREEZE + OUTRO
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


def _electrician():
    """the script with the pixel art cat and dog in it"""
    spec = importlib.util.spec_from_file_location("electrician", os.path.join(HERE, "make-electrician.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def floating_cat():
    """the calico, five times the size"""
    img = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    _electrician().cat(img, 2, 0.0)
    img = img.crop(img.getbbox())
    img = img.resize((img.width * 5, img.height * 5), Image.NEAREST)
    room = Image.new("RGBA", (img.width + 80, img.height + 80), (0, 0, 0, 0))    # room to turn
    room.paste(img, (40, 40))
    return room


def space_dog():
    """the dog, in a helmet"""
    img = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    _electrician().dog(ImageDraw.Draw(img), 2.35)
    # no collar in space: the helmet's ring is there, so paint the red line out in the coat colour
    pix = np.array(img)
    pix[(pix[..., :3] == (214, 60, 60)).all(axis=-1)] = (190, 128, 74, 255)
    img = Image.fromarray(pix)
    # a round bubble about the head, cut off at the neck, where the ring sits square to the neck
    glass = Image.new("RGBA", img.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(glass)
    g.ellipse([35, 113, 61, 139], fill=(150, 200, 255, 60), outline=(235, 240, 250, 255))
    g.polygon([(68, 119), (41, 146), (68, 146)], fill=(0, 0, 0, 0))       # nothing past the ring
    g.line([(39, 122), (43, 117)], fill=(255, 255, 255, 220))
    g.line([(61, 126), (48, 139)], fill=(200, 205, 220, 255), width=3)    # the ring, on the slant
    img.alpha_composite(glass)
    img = img.crop(img.getbbox())
    return img.resize((img.width * 5, img.height * 5), Image.NEAREST)


def quote(line, who):
    img = Image.new("RGBA", (W, 100), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((W // 2, 24), "\u2605" * 5, font=ImageFont.truetype(FONT, 32), fill=(255, 200, 70, 255), anchor="mm")
    d.text((W // 2, 70), f'"{line}"  ({who})', font=ImageFont.truetype(FONT, 24), fill=(255, 255, 255, 255),
           anchor="mm", stroke_width=3, stroke_fill=(0, 0, 0, 255))
    return img


def card(text):
    img = text_layer(wide(text), 34, CREAM)
    return Sprite(img)


def galaxy_frames(version):
    gal_img, _ = galaxy()
    final = np.asarray(gal_img.crop(((CW - W) // 2, (CH - H) // 2, (CW + W) // 2, (CH + H) // 2)), dtype=np.float32)
    rng = np.random.default_rng(11)
    # the disc: a smooth glow, sampled at half size, plus stars that really orbit in it
    yy, xx = np.mgrid[0:H // 2, 0:W // 2].astype(np.float32)
    xx, yy = xx * 2 - W / 2, yy * 2 - H / 2
    N = 70000
    pr = np.clip(rng.gamma(2.0, 105.0, N), 4, 900).astype(np.float32)
    arm = rng.integers(0, 2, N) * math.pi
    pth = (arm + 1.7 * np.log(pr / 40) + rng.normal(0, 0.28, N)).astype(np.float32)
    loose = rng.random(N) < 0.3
    pth[loose] = rng.uniform(0, 6.28, int(loose.sum()))
    ph = (rng.normal(0, 9, N) * np.exp(-pr / 300)).astype(np.float32)        # thickness of the disc
    pb = (rng.uniform(20, 120, N) * (0.35 + np.exp(-pr / 260))).astype(np.float32)
    tint = np.where(rng.random(N)[:, None] < 0.18, (0.7, 0.8, 1.0), (1.0, 0.78, 0.52)).astype(np.float32)
    # two depths of background stars
    deep = [(rng.uniform(0, W, k_), rng.uniform(0, H, k_), rng.uniform(70, 255, k_), rng.uniform(0, 6.28, k_), speed)
            for k_, speed in ((650, 5.0), (140, 17.0))]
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

    hs = np.random.default_rng(7)
    h_ang, h_r = hs.uniform(0, 6.28, 650), hs.uniform(0, 1, 650)
    h_lum = hs.uniform(90, 255, 650)

    cat_img = floating_cat()
    cards = [(0.25, 1.35, card("IN A WORLD...")), (1.55, 2.65, card("ONE OPERATING SYSTEM"))]

    dog_img = space_dog()
    quotes = [(9.2, quote("it exploded twice", "a cat")),
              (10.5, quote("there was no need for any of this", "a dog")),
              (11.8, quote("i only wanted to boot", "a uConsole"))]

    def extras(out, t):
        if not (4.6 <= t < 8.5 or 9.2 <= t < 13.1):
            return out
        base = Image.fromarray(np.ascontiguousarray(out)).convert("RGBA")
        if 4.6 <= t < 8.5:
            p_ = (t - 4.6) / 3.9
            turned = dog_img.rotate(14 * math.sin(p_ * 5) - 6, expand=True, resample=Image.NEAREST)
            x = int(1300 - p_ * (1340 + turned.width))
            y = int(470 + 30 * math.sin(p_ * 7))
            base.paste(turned, (x, y), turned)
        for at_, q in quotes:
            a_ = min(smooth((t - at_) / 0.2), 1 - smooth((t - at_ - 1.05) / 0.2))
            if a_ > 0:
                q2 = q.copy(); q2.putalpha(q.getchannel("A").point(lambda v: int(v * a_)))
                base.paste(q2, (0, 565), q2)
        return np.asarray(base.convert("RGB")).copy()

    def frame_at(t):
        m = 1 - ease_out(t / 10.0)                          # 1 at the start, 0 once settled
        spin = 2 * math.pi * (1 - m)                        # a whole turn, so the arms end where they began
        flat = 0.33 + 0.23 * m                              # the camera tips down toward the disc
        ang = math.radians(-24 - 34 * m)
        zoom = 1 + 0.55 * m
        home = smooth((t - 6.0) / 4.0)                      # hand over to the original galaxy
        ca, sa = math.cos(ang), math.sin(ang)
        star_fade = smooth((t - 1.4) / 1.2)
        gal_fade = smooth((t - 0.8) / 1.9) ** 1.2
        u = (xx * ca + yy * sa) / zoom
        v = (-xx * sa + yy * ca) / (zoom * flat)
        r = np.hypot(u, v) + 1
        arms = 0.5 + 0.5 * np.cos(2 * (np.arctan2(v, u) - 1.7 * np.log(r / 40) - spin))
        dens = ((np.exp(-r / (210 + 20 * home)) * (0.08 + 0.27 * home + (0.92 - 0.27 * home) * arms ** (3 - 2 * home))
                 + 1.6 * np.exp(-((r / 60) ** 2))) * (2.0 + 0.5 * home))
        core = np.exp(-((r / 90) ** 2))[..., None]
        col = np.array([1.0, 0.56, 0.23], np.float32) * (1 - core) + np.array([1.0, 0.9, 0.78], np.float32) * core
        small = np.clip(dens[..., None] * col * (190 - 40 * home) * gal_fade, 0, 255).astype(np.uint8)
        frame = np.array(Image.fromarray(small).resize((W, H), Image.BILINEAR), dtype=np.float32)

        frame = frame * (1 - home) + final * (home * gal_fade)

        frame = 255 * np.clip(frame / 255, 0, 1) ** 0.72 * (1 + 0.12 * gal_fade)

        def dots(px, py, rgb):
            ix, iy = px.astype(np.int32), py.astype(np.int32)
            ok = (ix >= 0) & (ix < W - 1) & (iy >= 0) & (iy < H - 1)
            np.add.at(frame, (iy[ok], ix[ok]), rgb[ok])

        # orbiting stars: the inner ones go round faster than the outer ones
        th = pth + spin + t * (0.11 / (1 + pr / 120) - 0.03)
        du = pr * np.cos(th) * zoom
        dv = (pr * np.sin(th) * flat + ph) * zoom
        px, py = W / 2 + du * ca - dv * sa, H / 2 + du * sa + dv * ca
        rgb = tint * (pb * gal_fade * (1 - home))[:, None]
        dots(px, py, rgb)
        dots(px + 1, py, rgb * 0.5)
        for sx, sy, sb, sp, speed in deep:
            bx = (sx - t * speed - W / 2) * (1 + t * speed * 0.0006) + W / 2
            by = (sy - H / 2) * (1 + t * speed * 0.0006) + H / 2
            b = sb * star_fade * (0.75 + 0.25 * np.sin(t * 3 + sp))
            rgb = np.repeat(b[:, None], 3, axis=1).astype(np.float32)
            dots(bx, by, rgb)
            if speed > 10:
                for ox, oy in ((1, 0), (0, 1), (1, 1)):
                    dots(bx + ox, by + oy, rgb)
        # a shockwave through the disc as the logo lands
        if 3.2 <= t < 6.0:
            u2 = (np.arange(4000) / 4000 * 2 * math.pi)
            rad = 60 + 520 * ease_out((t - 3.2) / 2.8)
            du, dv = rad * np.cos(u2) * zoom, rad * np.sin(u2) * flat * zoom
            ring = np.tile(np.array([255, 190, 120], np.float32) * 0.45 * (1 - (t - 3.2) / 2.8), (4000, 1))
            for o in range(6):
                dots(W / 2 + du * ca - dv * sa, H / 2 + du * sa + dv * ca + o, ring)
        # hyperspace: stars stream out from the middle and brake as the galaxy appears
        if t < 2.6:
            gone = (1 - ease_out(t / 2.4))
            travel = 5.2 * ease_out(t / 2.4)
            depth = (h_r + travel) % 1.0
            length = 0.004 + 0.22 * gone ** 1.2
            for step in np.linspace(0, 1, 40):
                d_ = np.clip(depth - length * step, 0, 1)
                rad = 14 + 860 * d_ ** 2.2
                lum = h_lum * (1 - step) * (0.25 + 0.75 * depth) * (1 - smooth((t - 1.7) / 0.9))
                rgb = np.outer(lum, (0.85, 0.9, 1.0)).astype(np.float32) * 0.8
                dots(W / 2 + rad * np.cos(h_ang), H / 2 + rad * np.sin(h_ang), rgb)
        for hit_at, power in ((3.2, 1.0), (8.8, 0.6)):
            age = t - hit_at
            if 0 <= age < 2.2:
                out_ = ease_out(age / 2.2)
                fade_ = (1 - age / 2.2) ** 1.5 * power
                for step in np.linspace(0, 1, 60):
                    rad = 30 + 900 * h_r[:450] * np.clip(out_ - 0.09 * step * (1 - out_), 0, 1)
                    rgb = np.outer(h_lum[:450] * fade_ * (1 - step) * 0.45, (1.0, 0.72, 0.42)).astype(np.float32)
                    px_, py_ = W / 2 + rad * np.cos(h_ang[:450]), H / 2 + rad * 0.62 * np.sin(h_ang[:450])
                    dots(px_, py_, rgb)
                    dots(px_ + 1, py_, rgb)
        # the held breath: the picture dims in the silence
        frame *= 1 - 0.6 * smooth((t - 2.68) / 0.1) * (t < 3.2)
        np.minimum(frame, 255, out=frame)
        # the word
        w_in = smooth((t - T_WORD) / 0.12)
        frame *= 1 - dim * 0.28 * w_in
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
        # a calico drifts past, unbothered
        if 0.3 < t < 2.1:
            spun = Sprite(cat_img.rotate(18 - 14 * t, Image.NEAREST))
            spun.over(frame, int(-240 + 190 * t), int(440 - 55 * t), 1 - smooth((t - 1.8) / 0.3))
        # the trailer cards
        for on, off, c_ in cards:
            a_ = smooth((t - on) / 0.3) * (1 - smooth((t - off + 0.25) / 0.25))
            if a_ > 0:
                c_.over(frame, W // 2 - c_.w // 2, 110, a_)
        if t >= 3.2:
            frame += 235 * math.exp(-(t - 3.2) / 0.13)            # white flash
        for hit_at, power in ((3.2, 1.0), (8.8, 0.55)):
            age = t - hit_at
            if age >= 0:
                fy = np.arange(H, dtype=np.float32)[:, None] - (H / 2 - 10)
                fx = np.arange(W, dtype=np.float32)[None, :] - W / 2
                streak = np.exp(-(fy / 5) ** 2) * np.exp(-(fx / 520) ** 2) * math.exp(-age / 0.7) * power
                frame += streak[..., None] * np.array([120, 175, 255], np.float32)
        if t >= 8.8:
            frame += 110 * math.exp(-(t - 8.8) / 0.15)
        kx = ky = zoom_in = 0.0
        for hit_at, size_ in ((3.2, 16), (8.8, 10)):
            age = t - hit_at
            if age >= 0:
                k_ = size_ * math.exp(-age / 0.22)
                kx += k_ * math.sin(age * 34)
                ky += k_ * math.sin(age * 27 + 1.3)
                zoom_in += k_
        if zoom_in > 0.5:
            g_ = 1 + 2.4 * zoom_in / H                   # big enough that no edge ever shows
            pic = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8))
            pic = pic.transform((W, H), Image.AFFINE, (1 / g_, 0, W / 2 * (1 - 1 / g_) + kx / g_,
                                                       0, 1 / g_, H / 2 * (1 - 1 / g_) + ky / g_), Image.BILINEAR)
            frame = np.array(pic, dtype=np.float32)
        frame += speckle
        bar = int(88 * smooth(t / 0.4) * (1 - ease_out((t - 3.2) / 0.5)))   # cinema bars, blown open by the hit
        if bar > 0:
            frame[:bar] = 0
            frame[-bar:] = 0
        return extras(np.clip(frame, 0, 255).astype(np.uint8), t)

    return frame_at


def bowed(buf, freq, t0, dur, amp, pan=0.5, players=1, attack=0.12, release=0.3,
          bright=3500, tremolo=0.0, seed=1):
    """bowed string: every harmonic, vibrato that comes in late, a wooden body, a little bow noise"""
    i0 = int(t0 * RATE)
    n = min(int((dur + release) * RATE), len(buf) - i0)
    if n <= 0:
        return
    t = times(n)
    rng = np.random.default_rng(seed + int(freq))
    env = smooth(t / attack) * (1 - smooth((t - dur) / release))
    if tremolo:
        env = env * (0.62 + 0.38 * np.abs(np.sin(math.pi * tremolo * t)))
    for p in range(players):
        vib = 0.0045 * smooth((t - 0.15) / 0.5) * np.sin(2 * math.pi * rng.uniform(4.9, 6.1) * t + rng.uniform(0, 6.28))
        f = freq * (1 + (rng.uniform(-0.0025, 0.0025) if players > 1 else 0.0) + vib)
        phase = 2 * math.pi * np.cumsum(f) / RATE + rng.uniform(0, 6.28)
        sig = np.zeros(n)
        for h in range(1, 40):
            fh = freq * h
            if fh > 9000:
                break
            body = 1 + 0.9 * math.exp(-((fh - 500) / 220) ** 2) + 0.7 * math.exp(-((fh - 2600) / 900) ** 2)
            sig += np.sin(h * phase) * body / h / (1 + (fh / bright) ** 3)
        sig = (sig + lowpass_noise(n, 3000, seed + p) * 0.02) * env / math.sqrt(players)
        where = pan if players == 1 else min(1, max(0, pan + rng.uniform(-0.3, 0.3)))
        buf[i0:i0 + n, 0] += sig * amp * (1 - where) * 1.4
        buf[i0:i0 + n, 1] += sig * amp * where * 1.4


def plucked(buf, freq, t0, amp, pan=0.5, ring=1.2, soft=0.45):
    """a plucked string (Karplus-Strong): harp when it rings long, pizzicato when short"""
    i0 = int(t0 * RATE)
    n = min(int(ring * 2 * RATE), len(buf) - i0)
    if n <= 0:
        return
    period = RATE / freq - 0.5
    size = int(period)
    frac = period - size
    line = np.random.default_rng(int(freq * 7)).uniform(-1, 1, size + 1)
    for _ in range(2):                                   # a fingertip, not a plectrum
        line = (1 - soft) * line + soft * np.roll(line, 1)
    line -= line.mean()
    sig = np.zeros(n + size + 2)
    sig[:size + 1] = line
    keep = 0.001 ** (1 / (freq * ring * 2))
    for i in range(size + 1, len(sig)):
        a = sig[i - size] * (1 - frac) + sig[i - size - 1] * frac
        b = sig[i - size - 1] * (1 - frac) + sig[i - size - 2] * frac
        sig[i] = keep * 0.5 * (a + b)
    sig = sig[:n] * np.minimum(1.0, times(n) * 500)
    buf[i0:i0 + n, 0] += sig * amp * (1 - pan) * 1.4
    buf[i0:i0 + n, 1] += sig * amp * pan * 1.4


def galaxy_audio():
    buf = np.zeros((int(DUR * RATE), 2))
    # cellos and violas swelling out of nothing, a double bass under them
    for f, pan in [(110.0, 0.65), (164.81, 0.55), (220.0, 0.35), (329.63, 0.25)]:
        bowed(buf, f, 0.4, 6.0, 0.032, pan=pan, players=5, attack=3.6, release=2.0, bright=2200)
    bowed(buf, 73.42, 0.2, 6.4, 0.055, pan=0.6, players=3, attack=3.0, release=1.8, bright=900)
    # violins, very quiet and high, as the galaxy comes up
    bowed(buf, 659.26, 0.8, 2.6, 0.006, pan=0.3, players=4, attack=1.6, release=1.0, tremolo=9)
    # stars appearing, as violin pizzicato
    for when, freq, amp, pan in [
            (1.00, 1108.73, 0.018, 0.28), (1.06, 1479.98, 0.029, 0.39), (1.25, 2217.46, 0.024, 0.46),
            (1.28, 1318.51, 0.014, 0.33), (1.77, 1760.00, 0.026, 0.57), (2.19, 1318.51, 0.021, 0.28),
            (2.25, 880.00, 0.017, 0.66), (2.35, 1760.00, 0.022, 0.54), (2.35, 1318.51, 0.017, 0.27),
            (2.43, 1108.73, 0.024, 0.34), (2.60, 987.77, 0.017, 0.79), (2.76, 880.00, 0.025, 0.56),
            (3.00, 2217.46, 0.027, 0.33), (3.06, 1108.73, 0.024, 0.16), (3.08, 880.00, 0.030, 0.65)]:
        plucked(buf, freq, when, amp * 2.6, pan=pan, ring=0.6, soft=0.6)
        plucked(buf, freq / 2, when, amp * 2.0, pan=pan, ring=0.6, soft=0.7)
    # a tremolo swell into the word
    for f, pan in [(440.0, 0.3), (587.33, 0.7)]:
        bowed(buf, f, 2.0, 1.15, 0.026, pan=pan, players=4, attack=1.1, release=0.2, tremolo=12)
    # the word arriving: the whole section bows one warm chord and lets it fade
    bowed(buf, 73.42, 3.2, 1.4, 0.06, pan=0.55, players=3, attack=0.08, release=1.4, bright=1200)
    for f, a, pan in [(146.83, 0.040, 0.65), (220.0, 0.034, 0.55), (293.66, 0.030, 0.40), (369.99, 0.024, 0.30)]:
        bowed(buf, f, 3.2, 1.2, a, pan=pan, players=5, attack=0.12, release=1.8, bright=2600)
    # the feral OS jingle on a solo violin, each note held until the next
    for j, f in enumerate(JINGLE):
        held = (JINGLE_AT[j + 1] - JINGLE_AT[j]) if j + 1 < len(JINGLE) else 1.3
        # a violin section, doubled an octave down by violas and two down by cellos
        for ratio, level, pan, bright in [(1.0, 1.0, 0.35, 4200), (0.5, 0.85, 0.65, 3000), (0.25, 0.5, 0.55, 1800)]:
            bowed(buf, f * ratio, T_JINGLE + JINGLE_AT[j], held * 1.05, (0.036 + 0.003 * j) * level, pan=pan,
                  players=6, attack=0.09, release=0.35 if j + 1 < len(JINGLE) else 0.8, bright=bright, seed=j)
    # going ham
    # spiccato violas and cellos, a D figure that quickens and climbs into the logo
    for i, when in enumerate(np.arange(1.0, 2.7, 0.25)):
        f = [146.83, 220.0, 293.66, 220.0, 369.99, 293.66, 440.0, 369.99][i % 8]
        g = 0.012 + 0.030 * ((when - 1.0) / 1.7) ** 1.5
        for ratio, pan in [(1.0, 0.3), (0.5, 0.7)]:
            bowed(buf, f * ratio, when, 0.09, g, pan=pan, players=4, attack=0.015, release=0.08, bright=3200, seed=i)
    # the whole orchestra lands with the logo and holds under the jingle: D major, five octaves
    for f, a in [(36.71, .030), (73.42, .050), (110.0, .030), (146.83, .034), (220.0, .026), (293.66, .022),
                 (369.99, .018), (440.0, .014), (587.33, .012), (880.0, .006)]:
        for pan in (0.12, 0.88):
            bowed(buf, f, 3.2, 1.0, a, pan=pan, players=4, attack=0.05, release=1.2, bright=3000, seed=int(pan * 10))
            bowed(buf, f, 4.0, 6.6, a * 0.6, pan=pan, players=3, attack=0.8, release=2.4, bright=2200,
                  seed=20 + int(pan * 10))
    # cellos climbing underneath the tune
    for when, f, held in [(4.0, 146.83, 0.9), (4.9, 185.0, 0.9), (5.8, 196.0, 0.6), (6.4, 220.0, 1.6), (8.0, 146.83, 1.4)]:
        bowed(buf, f, when, held, 0.040, pan=0.7, players=5, attack=0.15, release=0.5, bright=2400)
    # high tremolo violins shimmering at the top
    for f, pan in [(1174.66, 0.1), (1479.98, 0.9), (1760.0, 0.5)]:
        bowed(buf, f, 5.8, 2.8, 0.007, pan=pan, players=4, attack=1.8, release=1.4, bright=5000, tremolo=13)
    # full interstellar: layer on layer, building to one big swell at 9 s
    t = times(len(buf))
    swell = lambda on, top, off, end: smooth((t - on) / (top - on)) * (1 - smooth((t - off) / (end - off)))
    # a clock ticking once a half second, muted pizzicato
    for i, when in enumerate(np.arange(0.5, 11.0, 0.5)):
        plucked(buf, 1760.0 if i % 2 else 1318.51, when, 0.030, pan=0.25 + 0.5 * (i % 2), ring=0.12, soft=0.3)
    # a turning violin figure that never stops, getting louder, then doubled an octave up
    figure = [440.0, 587.33, 739.99, 587.33, 493.88, 587.33]
    for i, when in enumerate(np.arange(3.5, 11.4, 1 / 6)):
        g = 0.004 + 0.016 * smooth((when - 2.4) / 6.6) * (1 - smooth((when - 9.6) / 1.8))
        bowed(buf, figure[i % 6], when, 0.14, g, pan=0.15, players=3, attack=0.02, release=0.12, bright=3800, seed=i)
        if when > 6.4:
            bowed(buf, figure[i % 6] * 2, when, 0.14, g * 0.6, pan=0.85, players=3, attack=0.02, release=0.12,
                  bright=5000, seed=i + 1)
    # chords moving underneath, each one wider and louder than the last: D, B minor, G, D
    for when, held, gain, chord in [(3.2, 2.0, 0.55, [146.83, 220.0, 369.99]), (5.2, 1.8, 0.75, [123.47, 246.94, 369.99]),
                                    (7.0, 1.8, 1.0, [98.0, 196.0, 493.88]), (8.8, 2.6, 1.35, [73.42, 220.0, 739.99])]:
        for f in chord:
            for ratio, pan, a in [(1, 0.2, 0.018), (2, 0.8, 0.012), (0.5, 0.5, 0.018)]:
                bowed(buf, f * ratio, when, held, a * gain, pan=pan, players=5, attack=0.7, release=1.6,
                      bright=2800, seed=int(when))
    # a pipe organ under all of it
    env = swell(1.0, 9.2, 10.6, 14.0)
    for f, a in [(36.71, 0.05), (73.42, 0.05), (146.83, 0.028), (220.0, 0.020), (293.66, 0.016), (440.0, 0.010)]:
        for h, level in [(1, 1.0), (2, 0.5), (3, 0.25), (4, 0.3), (8, 0.12)]:
            for ch, det in enumerate((0.999, 1.001)):
                buf[:, ch] += np.sin(2 * math.pi * f * h * det * t) * env * a * level
    # a heartbeat in the basses
    for i, when in enumerate(np.arange(5.0, 11.0, 1.0)):
        for off, a in ((0.0, 0.07), (0.22, 0.045)):
            bowed(buf, 73.42, when + off, 0.10, a, players=4, attack=0.02, release=0.18, bright=800, seed=i)
    # a slow high line over the top of the climax
    for when, f, held in [(7.0, 880.0, 1.7), (8.8, 1174.66, 2.4)]:
        for ratio, pan in ((1.0, 0.25), (0.5, 0.75)):
            bowed(buf, f * ratio, when, held, 0.016, pan=pan, players=8, attack=0.9, release=1.8, bright=4000)
    # everything leans into the peak
    buf *= (0.6 + 0.4 * smooth((t - 3.0) / 6.0))[:, None]
    # the hit as the logo lands: a falling boom, and every section at once
    after = np.maximum(t - 3.2, 0)
    boom = np.sin(2 * math.pi * np.cumsum(36.71 + 90 * np.exp(-after / 0.12)) / RATE)
    buf += (boom * np.exp(-after / 0.7) * np.minimum(1, after * 300) * 0.34)[:, None]
    crash = lowpass_noise(len(buf), 2500, 21) * np.exp(-after / 0.25) * (t >= 3.2) * 0.10
    buf += crash[:, None]
    for i, f in enumerate([73.42, 146.83, 220.0, 293.66, 440.0, 587.33, 880.0, 1174.66]):
        bowed(buf, f, 3.2, 0.35, 0.055 / (1 + i * 0.22), pan=0.2 + 0.6 * (i % 2), players=6, attack=0.02,
              release=1.2, bright=4500, seed=40 + i)
    # the second impact, on the last big chord
    after2 = np.maximum(t - 8.8, 0)
    boom2 = np.sin(2 * math.pi * np.cumsum(36.71 + 70 * np.exp(-after2 / 0.14)) / RATE)
    buf += (boom2 * np.exp(-after2 / 0.9) * np.minimum(1, after2 * 300) * (t >= 8.8) * 0.30)[:, None]
    for i, f in enumerate([146.83, 293.66, 587.33, 1174.66]):
        bowed(buf, f, 8.8, 0.4, 0.045 / (1 + i * 0.25), pan=0.2 + 0.6 * (i % 2), players=8, attack=0.02,
              release=1.6, bright=4500, seed=60 + i)
    out = reverb(buf, 4.5, 0.55)
    # half a second of nothing before it, reverb and all
    out *= (1 - smooth((t - 2.68) / 0.06) * (t < 3.2))[:, None]
    return finish(out, fade_out=3.2, peak=0.85)


def rating_card(t):
    img = Image.new("RGB", (W, H), (18, 92, 48))
    d = ImageDraw.Draw(img)
    d.rectangle([180, 130, 1100, 590], outline=(255, 255, 255), width=6)
    f = lambda size: ImageFont.truetype(BOLD, size)
    d.text((640, 230), "THE FOLLOWING TRAILER HAS BEEN APPROVED FOR", font=f(28), fill="white", anchor="mm")
    d.text((640, 360), "ALL AGES", font=f(110), fill="white", anchor="mm")
    d.text((640, 490), "contains galaxies, strings and unnecessary explosions", font=f(26), fill="white", anchor="mm")
    a = min(1.0, t / 0.25, max(0.0, (INTRO - t) / 0.3))
    return (np.asarray(img) * a).astype(np.uint8)


def meow_card(t):
    img = Image.new("RGB", (W, H), (0, 0, 0))
    d = ImageDraw.Draw(img)
    font = ImageFont.truetype(FONT, 44)
    if t > 0.8:
        text = "paw:~$ " + "meow"[:max(0, int((t - 1.7) * 9))]
        d.text((420, 340), text, font=font, fill=ORANGE)
        if int(t * 2.5) % 2 == 0:
            x = 420 + d.textlength(text, font=font) + 4
            d.rectangle([x, 344, x + 22, 388], fill=ORANGE)
    return np.asarray(img)


def freeze_frames(still):
    """the record scratch: the picture stops, goes sepia, and somebody points at the cat"""
    grey = Image.fromarray(still).convert("L")
    sepia = Image.merge("RGB", [grey.point(lambda v, m=m: min(255, int(v * m))) for m in (1.08, 0.94, 0.74)])
    font = ImageFont.truetype(BOLD, 46)

    def frame_at(t):
        z = 1.0 + 0.05 * ease_out(t / FREEZE)
        w, h = W / z, H / z
        img = sepia.resize((W, H), Image.BICUBIC, box=(640 - w / 2, 360 - h / 2, 640 + w / 2, 360 + h / 2))
        if t > 0.55:
            d = ImageDraw.Draw(img)
            d.text((430, 250), "yep, that's me", font=font, fill="white", anchor="mm",
                   stroke_width=4, stroke_fill="black")
            d.line([(345, 290), (232, 368)], fill="white", width=7)
            d.polygon([(206, 386), (227, 347), (250, 381)], fill="white")
        return np.asarray(img)

    return frame_at


def rating_audio():
    buf = np.zeros((int(INTRO * RATE), 2))
    bell(buf, 392.0, 0.15, 0.7, 0.08)
    bell(buf, 587.33, 0.35, 0.8, 0.07)
    return finish(buf, fade_out=0.3, peak=0.25)


def scratch_audio():
    buf = np.zeros((int(FREEZE * RATE), 2))
    at = 0
    for dur, f0, f1 in [(0.13, 900, 250), (0.11, 300, 1100), (0.22, 1000, 90)]:     # back, forth, stop
        n = int(dur * RATE)
        x = np.linspace(0, 1, n)
        ph = 2 * math.pi * np.cumsum(f0 * (f1 / f0) ** x) / RATE
        noise = lowpass_noise(n, 3500, f0)
        w = sum(np.sin(h * ph) / h for h in range(1, 7)) * (0.6 + 2.0 * noise / np.abs(noise).max())
        w *= np.minimum(1, x / 0.08) * np.minimum(1, (1 - x) / 0.15)
        buf[at:at + n] += (w / np.abs(w).max())[:, None]
        at += n + int(0.015 * RATE)
    return finish(buf, fade_out=0.1, peak=0.5)


def meow_audio():
    buf = np.zeros((int(OUTRO * RATE), 2))
    n = int(0.55 * RATE)
    x = np.linspace(0, 1, n)
    f = np.interp(x, [0, 0.25, 0.6, 1], [620, 860, 760, 500]) * (1 + 0.012 * np.sin(2 * math.pi * 3.85 * x))
    ph = 2 * math.pi * np.cumsum(f) / RATE
    mouth = np.interp(x, [0, 0.3, 1], [1100, 2100, 900])          # the "ee" to "ow" shape
    w = sum(np.sin(h * ph) / h ** 0.6 * np.exp(-((h * f - mouth) / 700) ** 2) for h in range(1, 9))
    w = w * np.minimum(1, x / 0.12) * np.minimum(1, (1 - x) / 0.35)
    i = int(1.7 * RATE)
    buf[i:i + n] += (w / np.abs(w).max() * 0.3)[:, None]
    return finish(buf, fade_out=0.2, peak=0.6)


def make_frames(version):
    main = galaxy_frames(version)
    freeze = freeze_frames(main(FREEZE_AT))

    def frame_at(t):
        t -= INTRO
        if t < 0:
            return rating_card(t + INTRO)
        if t < FREEZE_AT:
            return main(t)
        if t < FREEZE_AT + FREEZE:
            return freeze(t - FREEZE_AT)
        t -= FREEZE
        return main(t) if t < DUR else meow_card(t - DUR)

    return frame_at


def make_audio():
    main = galaxy_audio()
    cut = int(FREEZE_AT * RATE)
    return np.concatenate([rating_audio(), main[:cut], scratch_audio(), main[cut:], meow_audio()])


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--version" in argv:
        i = argv.index("--version")
        argv[i + 1] = clean(argv[i + 1])
    # long, and full of moving stars: capped, or it is four times the size of the others
    run(__doc__, TOTAL, make_frames, make_audio, "satire.mp4", argv, crf=23, maxrate="8M")
