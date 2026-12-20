#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make a startup chime.

usage: board/common/videos/make-chime.py            write every chime here, as NAME.wav, to hear them
       board/common/videos/make-chime.py PRESET [OUTFILE]   write one
       board/common/videos/make-chime.py list

Needs numpy and scipy; run from the repo root. The chime is not shipped on its own: make-video.py
makes it the sound track of the startup video. The sound is made from nothing but sine waves and
a synthetic room, so there is no recording behind it and nothing to license. To make another
chime for a video of your own, add a preset.

A preset is: the bells (start in seconds, Hz, pan from -1 left to +1 right), the pad
chord in Hz and when it comes in, how fast the bells fade, how loud the pad and the
room are, and the length. Bells and pad are sines; that is the whole instrument.
"""
import os
import sys
import wave

import numpy as np
from scipy.signal import fftconvolve

# 44.1 kHz because the codec clock only runs in that family (see the device tree), so
# nothing has to be resampled on the way to the speaker
RATE = 44100
PEAK = 0.60          # of full scale; the speaker is small and a clipped chime is a rude one

PRESETS = {
    # the swell: a long pad rising out of nothing, then bells running up into a bright landing
    # as the light gathers into the word. Wide and airy, in the spirit of a console starting up
    "ribbon": dict(
        about="a long airy swell, then bells run up as light gathers into the word (9 s)",
        total=11.3, bell_decay=1.15, pad_gain=0.42, pad_in=0.0, pad_swell=3.9,
        dry=0.55, wet=0.80, room=3.6, room_decay=1.9, sparkle=0.50, tail=2.0,
        # D5 F#5 A5 D6 F#6 (these light the letters of feralOS) then E6 C#6 D6 to settle:
        # the feral OS jingle, the same notes as JINGLE in vidkit.py, which every other
        # startup video plays in its own voice
        melody=[(5.10, 587.33, -0.30), (5.55, 739.99, 0.25), (6.00, 880.00, -0.20),
                (6.50, 1174.66, 0.30), (6.90, 1479.98, -0.25)],
        coda=[(7.50, 1318.51, 0.20), (8.30, 1108.73, -0.20), (9.10, 1174.66, 0.00)],
        chord=[73.42, 146.83, 220.00, 369.99, 659.25],   # D2 D3 A3 F#4 E5
    ),
}


def bell(freq, length, p):
    """A soft bell: the note, a quiet octave, and a bright overtone that dies fast."""
    t = np.arange(int(RATE * length)) / RATE
    tone = (np.sin(2 * np.pi * freq * t)
            + 0.30 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-3.0 * t)
            + p["sparkle"] * np.sin(2 * np.pi * 2.76 * freq * t) * np.exp(-9.0 * t))
    attack = np.minimum(1.0, t / 0.008)
    return tone * attack * np.exp(-p["bell_decay"] * t)


def pad(freq, length, p):
    """A slow warm swell: the note and a slightly detuned copy, so it shimmers."""
    t = np.arange(int(RATE * length)) / RATE
    tone = (np.sin(2 * np.pi * freq * t)
            + np.sin(2 * np.pi * freq * 1.0035 * t + 1.3)
            + 0.35 * np.sin(2 * np.pi * 2 * freq * t))
    swell = max(p["pad_swell"], 0.05)
    env = np.minimum(1.0, t / swell) * np.exp(-1.0 * np.maximum(0.0, t - swell))
    return tone * env


def place(mix, sig, start, pan):
    """Add a mono signal into the stereo mix at a time and a pan position."""
    i = int(start * RATE)
    sig = sig[: mix.shape[0] - i]
    left, right = np.sqrt((1 - pan) / 2), np.sqrt((1 + pan) / 2)
    mix[i:i + len(sig), 0] += sig * left
    mix[i:i + len(sig), 1] += sig * right


def make(p):
    n = int(RATE * p["total"])
    dry = np.zeros((n, 2))
    for start, freq, pan in p["melody"] + p["coda"]:
        place(dry, bell(freq, p["total"], p), start, pan)
    count = len(p["chord"])
    for k, freq in enumerate(p["chord"]):
        place(dry, p["pad_gain"] * pad(freq, p["total"] - p["pad_in"], p),
              p["pad_in"], (k - (count - 1) / 2) * 0.25)

    # a synthetic room: decaying noise, a different one for each ear, so it sounds wide
    rng = np.random.default_rng(7)   # fixed, so the file is the same every time
    ir_n = int(RATE * p["room"])
    decay = np.exp(-p["room_decay"] * np.arange(ir_n) / RATE)
    wet = np.zeros_like(dry)
    for ch in range(2):
        ir = rng.standard_normal(ir_n) * decay
        ir[0] = 0.0
        ir /= np.sqrt(np.sum(ir ** 2))
        wet[:, ch] = fftconvolve(dry[:, ch], ir)[:n]
    mix = p["dry"] * dry + p["wet"] * wet

    # no DC offset, then end on exact silence
    mix -= mix.mean(axis=0)
    mix *= np.minimum(1.0, (n - np.arange(n)) / (RATE * 0.8))[:, None]
    mix *= PEAK / np.abs(mix).max()
    return (mix * 32767).astype("<i2")


def write(path, p):
    pcm = make(p)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(pcm.tobytes())
    print(f"wrote {path}: {len(pcm) / RATE:.2f} s, {pcm.nbytes} bytes of sound")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["list"]:
        for name, p in PRESETS.items():
            print(f"{name:6} {p['about']}")
    elif not args:
        for name, p in PRESETS.items():
            write(f"{name}.wav", p)
    elif args[0] in PRESETS:
        write(args[1] if len(args) > 1 else f"{args[0]}.wav", PRESETS[args[0]])
    else:
        sys.exit(f"no preset called {args[0]}; try: {sys.argv[0]} list")
