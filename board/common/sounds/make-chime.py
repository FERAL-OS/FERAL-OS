#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make a startup chime.

usage: board/common/sounds/make-chime.py            make every chime for the image
       board/common/sounds/make-chime.py PRESET [OUTFILE]   make one, to hear it
       board/common/sounds/make-chime.py list

Needs numpy and scipy; run from the repo root. With no arguments it writes every preset
as NAME.wav in board/common/rootfs-overlay/usr/share/feral/sounds/, with an index file
of names and descriptions that the boot command reads. The boot command picks between
them (boot sound NAME). The sounds are made from nothing but sine waves and a synthetic
room, so there is no recording behind them and nothing to license. Any 44.1 kHz, 16 bit
stereo wav dropped in that folder is a chime too. To make your own, add a preset.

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
OUTDIR = "board/common/rootfs-overlay/usr/share/feral/sounds"
PEAK = 0.60          # of full scale; the speaker is small and a clipped chime is a rude one

PRESETS = {
    # warm rising bells over a pad, in the spirit of an early 2000s desktop starting up
    "xp": dict(
        about="warm rising bells over a swelling pad, long glowing tail (5 s)",
        total=5.0, bell_decay=1.7, pad_gain=0.30, pad_in=0.4, pad_swell=0.9,
        dry=0.62, wet=0.55, room=1.8, room_decay=3.4, sparkle=0.18,
        # Ab4 Eb5 C5 Bb5 C6 Eb6, landing on Ab5
        melody=[(0.00, 415.30, -0.35), (0.28, 622.25, 0.10), (0.56, 523.25, -0.15),
                (0.84, 932.33, 0.30), (1.10, 1046.50, -0.20), (1.36, 1244.51, 0.35),
                (1.80, 830.61, 0.00)],
        chord=[207.65, 311.13, 523.25, 466.16],      # Ab major, added 9th
    ),
    # bright and short: glassy high notes, almost no pad, a clean airy tail
    "glass": dict(
        about="glassy high bells, fast, airy tail (3 s)",
        total=3.0, bell_decay=2.6, pad_gain=0.10, pad_in=0.2, pad_swell=0.4,
        dry=0.70, wet=0.45, room=1.2, room_decay=4.5, sparkle=0.45,
        # E6 B5 G#6 B6 E7 in E major
        melody=[(0.00, 1318.51, -0.30), (0.10, 987.77, 0.25), (0.20, 1661.22, -0.15),
                (0.30, 1975.53, 0.30), (0.46, 2637.02, 0.00)],
        chord=[329.63, 493.88, 830.61],
    ),
    # low, slow and warm: a few big bells over a deep pad, like a long breath
    "deep": dict(
        about="low slow bells over a deep pad, like a breath (6 s)",
        total=6.0, bell_decay=1.1, pad_gain=0.45, pad_in=0.0, pad_swell=1.8,
        dry=0.60, wet=0.70, room=2.4, room_decay=2.6, sparkle=0.08,
        # D3 A3 D4 F#4 A4, a D major rise
        melody=[(0.00, 146.83, -0.2), (0.55, 220.00, 0.15), (1.10, 293.66, -0.10),
                (1.65, 369.99, 0.20), (2.30, 440.00, 0.00)],
        chord=[73.42, 110.00, 146.83, 220.00, 369.99],
    ),
    # playful: quick pentatonic run with a little tumble at the top, short and dry
    "play": dict(
        about="quick playful pentatonic run, short and dry (2.2 s)",
        total=2.2, bell_decay=3.2, pad_gain=0.12, pad_in=0.3, pad_swell=0.3,
        dry=0.85, wet=0.25, room=0.7, room_decay=6.0, sparkle=0.25,
        # C5 D5 E5 G5 A5 C6 then a tumble A5 G5 and a last C6
        melody=[(0.00, 523.25, -0.4), (0.09, 587.33, -0.25), (0.18, 659.25, -0.1),
                (0.27, 783.99, 0.05), (0.36, 880.00, 0.2), (0.45, 1046.50, 0.35),
                (0.60, 880.00, 0.15), (0.70, 783.99, 0.0), (0.84, 1046.50, -0.1)],
        chord=[261.63, 329.63, 392.00],
    ),
    # minimal: two notes up a fifth and a very soft pad. Polite, almost a whisper
    "calm": dict(
        about="two soft notes and a whisper of pad (3.5 s)",
        total=3.5, bell_decay=1.4, pad_gain=0.20, pad_in=0.3, pad_swell=1.0,
        dry=0.65, wet=0.55, room=1.6, room_decay=3.4, sparkle=0.10,
        # F4 C5, then it just rests
        melody=[(0.00, 349.23, -0.1), (0.45, 523.25, 0.1)],
        chord=[174.61, 261.63, 440.00],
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
    env = np.minimum(1.0, t / swell) * np.exp(-0.55 * np.maximum(0.0, t - swell))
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
    for start, freq, pan in p["melody"]:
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
        os.makedirs(OUTDIR, exist_ok=True)
        for name, p in PRESETS.items():
            write(f"{OUTDIR}/{name}.wav", p)
        with open(f"{OUTDIR}/index", "w") as f:
            for name, p in PRESETS.items():
                f.write(f"{name}\t{p['about']}\n")
    elif args[0] in PRESETS:
        write(args[1] if len(args) > 1 else f"{args[0]}.wav", PRESETS[args[0]])
    else:
        sys.exit(f"no preset called {args[0]}; try: {sys.argv[0]} list")
