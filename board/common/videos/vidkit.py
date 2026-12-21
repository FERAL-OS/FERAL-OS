# SPDX-License-Identifier: GPL-3.0-or-later
"""Shared helpers for the galaxy and sunbeam startup videos.

Needs numpy, Pillow and ffmpeg (and DejaVu Sans Mono for the small text).
"""
import math
import os
import re
import subprocess
import tempfile
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, RATE = 1280, 720, 30, 44100
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
WORD = os.path.join(HERE, "..", "logo-parts", "wordmark.png")
ORANGE, CREAM, DIM = (255, 122, 0), (255, 236, 214), (150, 84, 26)

# The feral OS jingle, in every startup video: D F# A D F# going up, then E C# D to
# settle. Each video plays it in its own voice and at its own pace, but always these eight notes in this order, and with the same gaps between them. make-chime.py (classic-ribbon) has the
# same notes, and .github/check.sh makes sure the lists agree.
JINGLE = [587.33, 739.99, 880.00, 1174.66, 1479.98,
          1318.51, 1108.73, 1174.66]
# and when each note comes, in seconds after the first one: the timing of the sunbeam video
JINGLE_AT = [0.0, 0.45, 0.9, 1.35, 1.8, 2.4, 3.2, 4.0]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ease_out(x):
    return 1 - (1 - np.clip(x, 0.0, 1.0)) ** 3


def wide(s):
    """'AB CD' -> 'A B   C D', the spaced-out capitals the videos use for small text"""
    return "   ".join(" ".join(w) for w in s.split())


def wordmark(scale):
    w = Image.open(WORD).convert("RGBA")
    return w.resize((round(w.width * scale), round(w.height * scale)), Image.LANCZOS)


def text_layer(text, size, color):
    font = ImageFont.truetype(FONT, size)
    d = ImageDraw.Draw(Image.new("RGBA", (1, 1)))
    width = int(d.textlength(text, font=font)) + 4
    img = Image.new("RGBA", (width, int(size * 1.5)), color + (0,))
    ImageDraw.Draw(img).text((2, 0), text, font=font, fill=color + (255,))
    return img


def fit_text(text, size, color, max_width):
    """the text at that size, or smaller until it is no wider than max_width"""
    while True:
        img = text_layer(text, size, color)
        if img.width <= max_width or size <= 10:
            return img
        size -= 1


class Sprite:
    """a small picture (with transparency) that can be laid over a float frame"""

    def __init__(self, img):
        a = np.asarray(img.convert("RGBA"), dtype=np.float32)
        self.rgb, self.a = a[..., :3], a[..., 3:4] / 255.0
        self.h, self.w = a.shape[:2]

    def _box(self, x, y):
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + self.w, W), min(y + self.h, H)
        if x1 <= x0 or y1 <= y0:
            return None
        return x0, y0, x1, y1, x0 - x, y0 - y

    def over(self, frame, x, y, alpha=1.0):
        box = self._box(x, y)
        if box is None or alpha <= 0:
            return
        x0, y0, x1, y1, sx, sy = box
        a = self.a[sy:sy + y1 - y0, sx:sx + x1 - x0] * alpha
        region = frame[y0:y1, x0:x1]
        region *= 1 - a
        region += self.rgb[sy:sy + y1 - y0, sx:sx + x1 - x0] * a


class Glow:
    """a blurred copy of a picture, added to a frame to make it bloom"""

    def __init__(self, img, radius):
        pad = int(radius * 3)
        a = np.asarray(img.convert("RGBA"), dtype=np.float32)
        prem = np.zeros((a.shape[0] + 2 * pad, a.shape[1] + 2 * pad, 3), np.float32)
        prem[pad:-pad, pad:-pad] = a[..., :3] * a[..., 3:4] / 255.0
        blurred = Image.fromarray(prem.astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius))
        self.rgb = np.asarray(blurred, dtype=np.float32)
        self.h, self.w = self.rgb.shape[:2]
        self.pad = pad

    def add(self, frame, x, y, strength):
        x, y = x - self.pad, y - self.pad
        x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + self.w, W), min(y + self.h, H)
        if x1 <= x0 or y1 <= y0 or strength <= 0:
            return
        frame[y0:y1, x0:x1] += self.rgb[y0 - y:y1 - y, x0 - x:x1 - x] * strength


def grain():
    """a fixed speckle added to every frame, so dark gradients do not band after compression"""
    return ((np.random.default_rng(1).random((H, W, 1)) - 0.5) * 3.0).astype(np.float32)


# ---- sound -----------------------------------------------------------------

def times(n):
    return np.arange(n) / RATE


def lowpass_noise(n, cutoff, seed):
    x = np.random.default_rng(seed).standard_normal(n)
    spec = np.fft.rfft(x)
    spec /= 1 + (np.fft.rfftfreq(n, 1 / RATE) / cutoff) ** 4
    return np.fft.irfft(spec, n)


def pad(buf, freqs, t_on, t_full, t_down, t_end, amp, detune=0.002, partials=6):
    """a soft swelling chord: stacked sines, slightly detuned left and right"""
    t = times(len(buf))
    env = smooth((t - t_on) / (t_full - t_on)) * (1 - smooth((t - t_down) / (t_end - t_down)))
    env = env * (1 + 0.12 * np.sin(2 * math.pi * 0.23 * t))
    rng = np.random.default_rng(5)
    for f in freqs:
        for ch, det in enumerate((1 - detune, 1 + detune)):
            sig = np.zeros(len(buf))
            for h in range(1, partials + 1):
                if f * h < 5000:
                    sig += np.sin(2 * math.pi * f * det * h * t + rng.uniform(0, 6.28)) / h ** 1.6
            buf[:, ch] += sig * env * amp


def bell(buf, freq, t0, tau, amp, pan=0.5, partials=((1, 1.0), (2.0, 0.35), (2.76, 0.22), (5.4, 0.1))):
    """a struck bell or music-box note that rings away"""
    i0 = int(t0 * RATE)
    n = min(int(tau * 6 * RATE), len(buf) - i0)
    if n <= 0:
        return
    t = np.arange(n) / RATE
    sig = np.zeros(n)
    for ratio, level in partials:
        if freq * ratio < 9000:
            sig += level * np.sin(2 * math.pi * freq * ratio * t) * np.exp(-t / (tau / (1 + 0.6 * (ratio - 1))))
    sig *= np.minimum(1.0, t * 800)
    buf[i0:i0 + n, 0] += sig * amp * (1 - pan) * 1.4
    buf[i0:i0 + n, 1] += sig * amp * pan * 1.4


def reverb(x, seconds=2.4, wet=0.3, seed=3):
    """a room around the sound: convolve with decaying noise, using the FFT"""
    n_ir = int(seconds * RATE)
    t = np.arange(n_ir) / RATE
    size = 1
    while size < len(x) + n_ir:
        size *= 2
    out = x.copy()
    for ch in range(2):
        ir = lowpass_noise(n_ir, 4500, seed + ch) * np.exp(-t / (seconds / 5))
        ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        tail = np.fft.irfft(np.fft.rfft(x[:, ch], size) * np.fft.rfft(ir, size), size)[:len(x)]
        out[:, ch] += wet * tail
    return out


def finish(x, fade_out=0.9, peak=0.6):
    """remove any DC, fade in and out, normalise, and make 16-bit"""
    x = x - x.mean(axis=0)
    n = len(x)
    fade = np.ones(n)
    k = int(0.02 * RATE)
    fade[:k] = np.linspace(0, 1, k)
    m = int(fade_out * RATE)
    fade[-m:] = 0.5 + 0.5 * np.cos(np.linspace(0, math.pi, m))
    x = x * fade[:, None]
    x = x / (abs(x).max() + 1e-9) * peak
    return (x * 32767).astype(np.int16)


# ---- encoding --------------------------------------------------------------

def encode(frame_at, seconds, audio, out, crf=16, maxrate=None):
    """make the .mp4: H.264 and AAC, the same kind of file you could drop in yourself"""
    count = round(seconds * FPS)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "sound.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes(audio.tobytes())
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
               "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), *(["-maxrate", maxrate, "-bufsize", maxrate] if maxrate else []), "-profile:v", "high",
               "-level", "4.0", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k",
               "-ar", str(RATE), "-ac", "2", "-movflags", "+faststart",
               "-t", f"{count / FPS:.3f}", out]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        try:
            for i in range(count):
                proc.stdin.write(frame_at(i / FPS).tobytes())
        finally:
            proc.stdin.close()
            code = proc.wait()
    if code:
        raise SystemExit(f"ffmpeg failed ({code})")
    print(f"wrote {out}: {count} frames, {count / FPS:.1f} s, {os.path.getsize(out) // 1024} KB")


def run(doc, seconds, make_frames, make_audio, default_out, argv, **quality):
    """the command line the two videos share"""
    import sys
    args = list(argv)
    version, out = "", default_out
    if "--version" in args:
        i = args.index("--version")
        version = args[i + 1]
        del args[i:i + 2]
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
    if args[:1] == ["--help"] or (args and args[0] not in ("--still",)):
        print(doc)
        sys.exit(0 if args[:1] == ["--help"] else 2)
    frame_at = make_frames(version)
    if args[:1] == ["--still"]:
        Image.fromarray(frame_at(float(args[1]))).save(args[2])
        print(f"wrote {args[2]}")
        return
    encode(frame_at, seconds, make_audio(), out, **quality)


def clean(version):
    """the version as it can go on the screen: capitals, digits and a few marks"""
    return re.sub(r"[^A-Z0-9 .+_-]", "", version.upper()).strip()[:40]
