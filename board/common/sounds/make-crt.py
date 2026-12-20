#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the "crt" startup video: a power-on self test.

usage: make-crt.py [--out FILE.mp4]      make the "classic-crt" video
       make-crt.py --still T OUT.png    one frame, T seconds in, to look at

Needs numpy, scipy, Pillow, ffmpeg and DejaVu Sans Mono; run it from anywhere.
board/common/render-video.sh runs it at build time.

A screen switches on (a line of light that opens out), a boot log types itself in orange with
clicks and beeps, a bar fills, then a bright scan line wipes down the screen, glitching, and
leaves the boot logo behind. The picture wobbles and flickers as if a tube is warming up,
and that settles away until it is exactly the logo. The first frame is black and the last
is the logo, like every video here. Nothing is shared with the other video except the logo
itself: the pictures are drawn here, and the sound is synthesised here (clicks, beeps, a
sweep and a small chiptune jingle), with none of make-chime.py. No recording, and no font in
the image (the font is only used here, to draw the pictures).
"""
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from scipy.signal import lfilter

COMMON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # board/common
LOGO = f"{COMMON}/logo-parts/feral-logo.png"
PEAK = 0.60                     # of full scale, like the other sounds: the speaker is small
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
NAME = "classic-crt"
# the feral OS jingle, the same eight notes in every startup video (see vidkit.py)
JINGLE = [587.33, 739.99, 880.00, 1174.66, 1479.98,
          1318.51, 1108.73, 1174.66]
# and when each note comes, in seconds after the first one: the timing of the sunbeam video
JINGLE_AT = [0.0, 0.45, 0.9, 1.4, 1.8, 2.4, 3.2, 4.0]
OUT = f"{NAME}.mp4"
FPS = 30
RATE = 44100
TOTAL = 11.0
T_JINGLE = 6.1                  # the first note of the jingle; the rest follow its timing
T_LAND = 5.55                   # the jingle lands as the wipe finishes
BG = np.array([10, 7, 5.0])
ORANGE = np.array([255, 140, 30.0])
HOT = np.array([255, 224, 150.0])
SIZE = 23
LINE_H = 31
X, Y = 72, 78

POST = [
    ("FERAL // PAW   POWER-ON SELF TEST", None),
    ("", None),
    ("PROCESSOR", "OK"), ("MEMORY", "OK"), ("SCREEN", "OK"), ("KEYBOARD", "OK"),
    ("SPEAKER", "OK"), ("RADIO", "OK"), ("BATTERY", "OK"), ("CAT", "PURRING"),
    ("", None),
    ("LOADING feral OS", "BAR"),
]
WIDTH = 46                      # characters in a line, up to the status word
T_ON = 0.5                      # the screen switches on
T_TEXT = 1.25                   # the first line starts
LINE_GAP = 0.04                 # between one line finishing and the next starting
CPS = 110                       # characters typed a second, and dots much faster
DOTS = 900
T_WIPE = 4.85                   # the wipe starts, and takes this long
WIPE = 0.8


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---- the script of the boot log: what is typed when. Pictures and sound both follow it ----
def schedule():
    """Returns the lines as (text, status, start, [time of each character]) and the beeps."""
    lines, clicks, beeps = [], [], []
    now = T_TEXT
    for k, (label, status) in enumerate(POST):
        start = now
        if status == "BAR":
            text = label
        elif status:
            text = label + " " + "." * (WIDTH - len(label) - 1) + " " + status
        else:
            text = label
        times, t = [], start
        for ch in text:
            times.append(t)
            if ch == ".":
                t += 1 / DOTS
                if len(times) % 4 == 0:
                    clicks.append(t)
            else:
                t += 1 / CPS
                if ch != " ":
                    clicks.append(t)
        if status and status != "BAR":
            beeps.append((t + 0.02, "purr" if status == "PURRING" else "ok"))
        lines.append((text, status, start, times))
        now = t + (0.06 if status else 0.0) + LINE_GAP
    return lines, clicks, beeps


# the bar starts to fill when its label has been typed
T_BAR = schedule()[0][-1][3][-1] + 0.1
assert T_BAR + 0.4 < T_WIPE - 0.1, f"the boot log is too slow for the video: the bar starts at {T_BAR:.2f}"


def font():
    return ImageFont.truetype(FONT, SIZE)


def scene_frame(t, lines, f):
    """The boot log at time t, as float RGB on the dark background."""
    img = Image.new("RGB", (1280, 720), tuple(int(v) for v in BG))
    d = ImageDraw.Draw(img)
    last = None
    for k, (text, status, start, times) in enumerate(lines):
        n = sum(1 for x in times if x <= t)
        if n == 0:
            continue
        last = (k, n)
        y = Y + k * LINE_H
        shown = text[:n]
        if status and status != "BAR" and n == len(text):
            head, word = shown[:-len(status)], shown[-len(status):]
            d.text((X, y), head, font=f, fill=tuple(int(v * 0.85) for v in ORANGE))
            d.text((X + f.getlength(head), y), word, font=f, fill=tuple(int(v) for v in HOT))
        elif status and status != "BAR":
            d.text((X, y), shown, font=f, fill=tuple(int(v * 0.85) for v in ORANGE))
        elif status == "BAR":
            d.text((X, y), shown, font=f, fill=tuple(int(v) for v in ORANGE))
            if n == len(text):
                p = float(np.clip((t - T_BAR) / (T_WIPE - 0.1 - T_BAR), 0, 1))
                cells = 24
                filled = int(round(p * cells))
                bar = "[" + "#" * filled + "-" * (cells - filled) + "]"
                x = X + f.getlength(text + "  ")
                d.text((x, y), bar, font=f, fill=tuple(int(v) for v in ORANGE))
                d.text((x + f.getlength(bar + " "), y), f"{int(p * 100):3d}%", font=f, fill=tuple(int(v) for v in HOT))
        else:
            d.text((X, y), shown, font=f, fill=tuple(int(v) for v in HOT))
    # a block cursor, blinking, after the line being typed
    if last is not None and t < T_WIPE and int(t * 2.2) % 2 == 0:
        k, n = last
        text, status, _, _ = lines[k]
        if n < len(text) or status != "BAR":
            x = X + f.getlength(text[:n]) + 3
            if status == "BAR" and n == len(text):
                x = X + f.getlength(text + "  " + "[" + "-" * 24 + "] 100% ") + 6
            d.rectangle((x, Y + k * LINE_H + 3, x + 12, Y + k * LINE_H + SIZE + 4), fill=tuple(int(v) for v in ORANGE))
    arr = np.asarray(img, float)
    # bloom: the text glows
    small = np.asarray(img.resize((320, 180), Image.BILINEAR), float)
    glow = np.asarray(Image.fromarray(np.clip(ndi.gaussian_filter(small, (2.2, 2.2, 0)), 0, 255).astype(np.uint8)).resize((1280, 720), Image.BILINEAR), float)
    return arr + (glow - BG) * 0.9


def turn_on(t, base):
    """The switch-on: a line of light opens out to fill the screen, then the light dies down."""
    if t < T_ON:
        return np.zeros_like(base) + BG * 0.0
    out = np.zeros_like(base)
    ys = np.arange(720)[:, None, None]
    xs = np.arange(1280)[None, :, None]
    if t < T_ON + 0.22:
        w = 1280 * ease((t - T_ON) / 0.22)
        line = np.exp(-(((ys - 360) / 2.2) ** 2)) * (np.abs(xs - 640) < w / 2)
        glow = np.exp(-(((ys - 360) / 14.0) ** 2)) * (np.abs(xs - 640) < w / 2) * 0.35
        return out + np.array([255, 235, 210.0]) * (line + glow)
    h = 3 + 720 * ease((t - T_ON - 0.22) / 0.34)
    inside = np.clip((h / 2 - np.abs(ys - 360)) / 3 + 0.5, 0, 1)
    flash = np.clip(1 - (t - T_ON - 0.22) / 0.55, 0, 1)
    wash = np.array([255, 235, 210.0]) * inside * flash ** 3
    return np.maximum(base * inside * ease((t - T_ON - 0.3) / 0.4), wash) * 1.0 + wash * 0.0


def crt_look(img, s, rng):
    """Scanlines and a dark edge, as strong as s (0 to 1): gone when s is 0."""
    if s <= 0:
        return img
    rows = np.ones((720, 1, 1))
    rows[1::2] = 1 - 0.28 * s
    r = (np.hypot((np.arange(1280)[None, :] - 640) / 640, (np.arange(720)[:, None] - 360) / 360))[..., None]
    return img * rows * (1 - 0.30 * s * np.clip(r - 0.35, 0, None) ** 1.5)


def wipe(logo, scene, t, rng):
    """A bright scan line runs down the screen, glitching, and leaves the logo behind it."""
    p = (t - T_WIPE) / WIPE
    edge = ease(p) * 760 - 20
    ys = np.arange(720)
    out = np.where((ys < edge)[:, None, None], logo, scene)
    zone = np.abs(ys - edge) < 80
    for y in ys[zone]:
        k = 1 - abs(y - edge) / 80
        dx = int(rng.normal() * 40 * k * k)
        row = out[y]
        out[y, :, 0] = np.roll(row[:, 0], dx + int(8 * k))
        out[y, :, 1] = np.roll(row[:, 1], dx)
        out[y, :, 2] = np.roll(row[:, 2], dx - int(8 * k))
    band = np.exp(-(((ys - edge) / 4.0) ** 2)) + 0.25 * np.exp(-(((ys - edge) / 28.0) ** 2))
    return out + HOT * band[:, None, None] * 1.1


def glitch(scene, t, rng):
    """A few frames of torn rows just before the wipe."""
    if not (T_WIPE - 0.35 < t < T_WIPE):
        return scene
    k = (t - (T_WIPE - 0.35)) / 0.35
    out = scene.copy()
    for _ in range(int(3 + 14 * k)):
        y = int(rng.integers(0, 700))
        h = int(rng.integers(2, 18))
        out[y:y + h] = np.roll(out[y:y + h], int(rng.normal() * 60 * k), axis=1)
    return out


def frames(logo, f):
    lines, _, _ = schedule()
    lg = logo.astype(float)
    rng = np.random.default_rng(11)
    settle = T_WIPE + WIPE
    for i in range(int(TOTAL * FPS)):
        t = i / FPS
        if t < T_ON + 0.8:
            img = turn_on(t, scene_frame(0, lines, f) if t >= T_ON + 0.3 else np.zeros((720, 1280, 3)) + BG)
        elif t < T_WIPE:
            img = glitch(scene_frame(t, lines, f), t, rng)
        elif t < settle:
            img = wipe(lg, scene_frame(T_WIPE, lines, f), t, rng)
        else:
            img = lg
            # the tube warming up: the picture sways sideways and breathes, and it dies away
            k = np.exp(-(t - settle) / 0.45)
            if k > 0.004:
                rows = np.arange(720)
                shift = np.rint(14 * k * np.sin(2 * np.pi * (rows / 150.0 - 3.2 * (t - settle)))).astype(int)
                img = np.stack([np.roll(lg[y], shift[y], axis=0) for y in rows])
                img = img * (1 + 0.12 * k * np.sin(2 * np.pi * 19 * t))
        # scanlines and a dark edge fade away, so the last frames are the logo itself
        s = 1 - ease((t - T_WIPE) / 1.7)
        img = crt_look(img, s if t > T_ON else 0.0, rng)
        out = np.clip(np.rint(img), 0, 255).astype(np.uint8)
        if i == 0:
            out[:] = 0
        yield out


# ---- the sound ----
def chirp(f0, f1, d):
    """A sine sweeping from f0 to f1 Hz over d seconds, the pitch rising evenly in octaves."""
    t = np.arange(int(RATE * d)) / RATE
    r = f1 / f0
    return np.sin(2 * np.pi * f0 * d / np.log(r) * (r ** (t / d) - 1))


def sound():
    n = int(RATE * TOTAL)
    rng = np.random.default_rng(5)
    mix = np.zeros((n, 2))
    lines, clicks, beeps = schedule()

    def put(sig, start, pan=0.0):
        i = int(start * RATE)
        sig = sig[: max(0, n - i)]
        mix[i:i + len(sig), 0] += sig * np.sqrt((1 - pan) / 2)
        mix[i:i + len(sig), 1] += sig * np.sqrt((1 + pan) / 2)

    def tt(d):
        return np.arange(int(RATE * d)) / RATE

    # switch-on: the thump of a degauss coil, a zap rising, then a quiet hum under everything
    t = tt(0.9)
    put(0.7 * np.sin(2 * np.pi * (34 + 70 * np.exp(-t * 9)) * t) * np.exp(-t * 7), T_ON)
    put(0.25 * rng.standard_normal(len(t)) * np.exp(-t * 30), T_ON)
    t = tt(0.24)
    put(0.30 * chirp(140, 3200, 0.24) * np.sin(np.pi * t / 0.24) ** 0.5, T_ON)
    t = tt(T_WIPE + 0.4 - (T_ON + 0.4))
    hum = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.03 * np.sin(2 * np.pi * 100 * t) + 0.012 * np.sin(2 * np.pi * 150 * t)
    put(hum * np.minimum(1, t / 0.4) * np.minimum(1, (t[-1] - t) / 0.5), T_ON + 0.4)
    # the typing: tiny clicks
    for c in clicks:
        d = 0.0035
        t = tt(d)
        click = np.diff(np.concatenate([[0], rng.standard_normal(len(t))])) * np.exp(-t * 900)
        put(click * rng.uniform(0.12, 0.30), c, rng.uniform(-0.3, 0.3))
    # each line's status: a short beep, or a purr
    for when, kind in beeps:
        if kind == "ok":
            t = tt(0.07)
            sq = np.sign(np.sin(2 * np.pi * 1320 * t)) * 0.10 + np.sin(2 * np.pi * 1320 * t) * 0.06
            put(sq * np.exp(-t * 28), when, 0.1)
        else:
            t = tt(0.9)
            rumble = lfilter([0.02], [1, -0.98], rng.standard_normal(len(t)))
            rumble = rumble * (0.55 + 0.45 * np.sin(2 * np.pi * 24 * t)) * np.sin(np.pi * t / 0.9)
            put(rumble * 4.5, when, 0.0)
            put(0.07 * np.sin(2 * np.pi * 1760 * tt(0.07)) * np.exp(-tt(0.07) * 25), when, 0.1)
    # the bar fills: ticks that climb
    k = 0
    tick_t = T_BAR
    while tick_t < T_WIPE - 0.1:
        p = (tick_t - T_BAR) / (T_WIPE - 0.1 - T_BAR)
        f0 = 500 + 1900 * p
        t = tt(0.022)
        put(0.09 * np.sin(2 * np.pi * f0 * t) * np.exp(-t * 90), tick_t, -0.1)
        tick_t += 0.065
    # the wipe: a noisy sweep rising, then a thud as the logo lands
    d = WIPE + 0.1
    t = tt(d)
    sweep = chirp(180, 5200, d)
    noise = lfilter([0.3], [1, -0.7], rng.standard_normal(len(t)))
    put((0.16 * sweep + 0.12 * noise) * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.5, T_WIPE, 0.0)
    t = tt(0.8)
    put(0.55 * np.sin(2 * np.pi * (46 + 60 * np.exp(-t * 14)) * t) * np.exp(-t * 6), T_WIPE + WIPE - 0.02)
    # a quick chiptune run up into the landing
    for j, hz in enumerate([220.0, 293.66, 369.99, 440.0, 587.33, 739.99]):
        t = tt(0.09)
        sq = np.sign(np.sin(2 * np.pi * hz * t)) * 0.07 + np.sin(2 * np.pi * hz * t) * 0.05
        put(sq * np.exp(-t * 16), T_WIPE + WIPE - 0.32 + j * 0.05, (j - 2.5) * 0.12)
    # the landing: a wide chord of detuned saws, D major, that blooms and fades, and the
    # feral OS jingle over it in squares (the notes every startup video plays); only the chord
    # gets the echoes, a plain feedback delay
    jingle = np.zeros((n, 2))
    lead = np.zeros((n, 2))      # the notes, kept dry: no echoes, so the gaps between them stay clear

    def saw(hz, d, detune):
        t = tt(d)
        return sum(np.sin(2 * np.pi * hz * (1 + dt) * t * h) / h for dt in detune for h in (1, 2, 3, 4, 5))

    for hz, pan in ((73.42, 0.0), (146.83, -0.2), (220.0, 0.2), (293.66, -0.3), (369.99, 0.3), (440.0, -0.15), (587.33, 0.15), (739.99, 0.0)):
        d = TOTAL - T_LAND
        sig = saw(hz, d, (-0.004, 0.0, 0.004)) * (1 - np.exp(-tt(d) * 9)) * np.exp(-tt(d) * 1.8)
        i = int(T_LAND * RATE)
        sig = sig[: n - i]
        jingle[i:i + len(sig), 0] += 0.020 * sig * np.sqrt((1 - pan) / 2)
        jingle[i:i + len(sig), 1] += 0.020 * sig * np.sqrt((1 + pan) / 2)
    for j, hz in enumerate(JINGLE):
        when = JINGLE_AT[j]
        t = tt(0.40)
        sq = (np.sign(np.sin(2 * np.pi * hz * t)) * 0.4 + np.sin(2 * np.pi * hz * t)) * np.exp(-t * 7)
        i = int((T_JINGLE + when) * RATE)
        lead[i:i + len(sq), :] += 0.09 * sq[:, None] * np.array([0.8 + 0.1 * (j % 2), 0.9 - 0.1 * (j % 2)])
    for delay, gain, flip in ((0.27, 0.45, 1), (0.54, 0.28, 0), (0.81, 0.16, 1), (1.08, 0.09, 0)):
        k = int(delay * RATE)
        late = jingle[:n - k][:, ::-1] if flip else jingle[:n - k]
        jingle[k:] += gain * late
    mix += jingle + lead
    mix -= mix.mean(axis=0)
    mix *= np.minimum(1.0, (n - np.arange(n)) / (RATE * 0.8))[:, None]
    mix *= PEAK / np.abs(mix).max()
    return (mix * 32767).astype("<i2")


def main():
    args = sys.argv[1:]
    logo = np.array(Image.open(LOGO).convert("RGB"))
    f = font()
    if args[:1] == ["--still"] and len(args) == 3:
        want = int(round(float(args[1]) * FPS))
        for i, fr in enumerate(frames(logo, f)):
            if i == want:
                Image.fromarray(fr).save(args[2])
                print(f"wrote {args[2]}")
                return
        sys.exit("that is past the end")
    global OUT
    if args[:1] == ["--out"] and len(args) == 2:
        OUT, args = args[1], []
    if args:
        sys.exit(__doc__)
    pcm = sound()
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/sound.wav"
        import wave
        with wave.open(wav, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(pcm.tobytes())
        os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "14", "-preset", "slow",
               "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
               "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", f"{TOTAL}", OUT]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        count, last = 0, None
        for fr in frames(logo, f):
            p.stdin.write(fr.tobytes())
            count += 1
            last = fr
        assert np.array_equal(last, logo), "the last frame must be the logo itself"
        while count < int(TOTAL * FPS):
            p.stdin.write(logo.tobytes())
            count += 1
        p.stdin.close()
        if p.wait():
            sys.exit("ffmpeg failed")
    print(f"wrote {OUT}: {count} frames, {count / FPS:.1f} s, {os.path.getsize(OUT) // 1024} KB")


if __name__ == "__main__":
    main()
