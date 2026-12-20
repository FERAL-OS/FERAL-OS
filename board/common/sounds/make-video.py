#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Make the built-in startup video, and the boot logo it starts from.

usage: make-video.py [--out FILE.mp4]   make the "classic-ribbon" video (an .mp4 with its chime)
       make-video.py --logo             write logo-parts/feral-logo.png (the cat, with its tail at rest)
       make-video.py --check            is the logo picture the stage plus the tail at rest?

Needs numpy, scipy, Pillow and ffmpeg; run it from anywhere. board/common/render-video.sh
runs it at build time.

The video starts on the logo picture (board/common/logo-parts/feral-logo.png). Ribbons of
light stream in and pull together into a line through the word feralOS. The letters f e r a l
light up one note at a time, then the O and S light together. A band of light sweeps across
the word and the cat's tail swishes, and then everything settles back to the logo. The first
and last frames are the logo, so nothing jumps when it takes over from the picture the kernel
drew. The sound is the chime from make-chime.py, which is made from sine waves only. The
file is a normal 1280x720 H.264 and AAC .mp4, like any file you could add yourself (see
"boot video add").

The logo is made from board/common/logo-parts/stage.png, which is the picture without the
tail, and the tail drawn here in code, so that it can be drawn in any pose.
"""
import importlib.util
import math
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

COMMON = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))   # board/common
LOGO = f"{COMMON}/logo-parts/feral-logo.png"
STAGE = f"{COMMON}/logo-parts/stage.png"
OUTDIR = "."
NAME = "classic-ribbon"
FPS = 30
HOT = np.array([255, 224, 150.0])     # what a letter flashes to
GLOW = np.array([255, 140, 30.0])     # the light around it
TAIL = 1.6                            # seconds after the last note until it has settled
# the box that animates around the word (the ribbons need room), and when the tail swishes
STYLE = dict(box=(0, 40, 700, 300), ribbons=True, swish_from=3.7, swishes=3)
LEAD = 1.0                            # extra seconds the ribbons take to build up, before the flash
SWISH = 0.5                           # how far the tail swings, in the units of AMP below


# ---- the cat's tail: a ribbon of seven straight pieces, white with a thin orange shade ----
BG = np.array([10, 7, 5.0])            # the dark of the sky
ORANGE = np.array([254, 122, 0.0])
WHITE = np.array([255, 255, 255.0])
SS = 8                                # supersampling for the antialiased edges
RX0,RY0,RX1,RY1=1190,430,1280,606     # tail region (x0,y0,x1,y1)
ROOT=(1196.0,600.0)
SEG=[(24,a) for a in (-20,-38,-56,-72,-84,-92)]+[(14,-98)]
WID=[44,40,35,30,24,17,9,0]
AMP=[0,3,6,10,14,18,20]
def spine(phase):
    pts=[ROOT]; x,y=ROOT
    for k,(l,a) in enumerate(SEG):
        a2=math.radians(a+AMP[k]*phase)
        x+=l*math.cos(a2); y+=l*math.sin(a2); pts.append((x,y))
    return pts
def ribbon(pts):
    # left (towards the cat, -x side) and right edge with mitred joints
    n=len(pts); L=[];R=[]
    dirs=[]
    for i in range(n-1):
        dx=pts[i+1][0]-pts[i][0]; dy=pts[i+1][1]-pts[i][1]; d=math.hypot(dx,dy); dirs.append((dx/d,dy/d))
    for i in range(n):
        if i==0: d=dirs[0]; m=1
        elif i==n-1: d=dirs[-1]; m=1
        else:
            a,b=dirs[i-1],dirs[i]; mx,my=a[0]+b[0],a[1]+b[1]; ml=math.hypot(mx,my); d=(mx/ml,my/ml)
            m=1/max(0.5,(a[0]*d[0]+a[1]*d[1]))
        nx,ny=d[1],-d[0]      # left of direction of travel (up-right travel -> left is up-left)
        hw=WID[i]/2*m
        L.append((pts[i][0]+nx*hw,pts[i][1]+ny*hw)); R.append((pts[i][0]-nx*hw,pts[i][1]-ny*hw))
    return L,R
def cover(polys):
    w,h=(RX1-RX0)*SS,(RY1-RY0)*SS
    out=[]
    for poly in polys:
        im=Image.new("L",(w,h),0); ImageDraw.Draw(im).polygon([((x-RX0)*SS,(y-RY0)*SS) for x,y in poly],fill=255)
        a=np.asarray(im,float)/255
        out.append(a.reshape(RY1-RY0,SS,RX1-RX0,SS).mean((1,3)))
    return out
def draw_tail(stage,phase):
    pts=spine(phase); L,R=ribbon(pts)
    whole=L+R[::-1]; mid=[(l[0]*0.28+r[0]*0.72,l[1]*0.28+r[1]*0.72) for l,r in zip(L,R)]
    white=L+mid[::-1]
    co,cw=cover([whole,white])
    yy,xx=np.mgrid[RY0:RY1,RX0:RX1]
    hx=1180+(yy-420)*(35.0/180.0)
    clip=np.clip(xx+0.5-(hx+0.5),0,1)    # hidden behind the body
    clip*=np.clip(600-yy,0,1)             # and behind the floor
    q=lambda a:np.round(np.clip(a,0,1)*8)/8
    qo=q(co*clip)[...,None]; qw=q(cw*clip)[...,None]
    reg=stage[RY0:RY1,RX0:RX1].astype(float)
    reg=reg*(1-qo)+ORANGE*qo
    reg=reg*(1-qw)+WHITE*qw
    out=stage.astype(float).copy(); out[RY0:RY1,RX0:RX1]=reg
    return np.clip(np.rint(out),0,255).astype(np.uint8)


def load_chime_module():
    spec = importlib.util.spec_from_file_location("make_chime", f"{COMMON}/sounds/make-chime.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def letters(logo, box):
    """The seven letters of feralOS as masks, left to right, cut to the region."""
    r, g, b = (logo[..., i].astype(int) for i in range(3))
    word = np.zeros(r.shape, bool)
    word[110:280, 40:660] = True
    orange = (r > 200) & (g > 90) & (g < 170) & (b < 60)
    white = (r > 200) & (g > 200) & (b > 200)
    lab, n = ndi.label((orange | white) & word, structure=np.ones((3, 3)))
    sizes = ndi.sum(lab > 0, lab, range(1, n + 1))
    found = sorted((ndi.find_objects(lab)[i][1].start, i + 1) for i in range(n) if sizes[i] > 150)
    if len(found) != 7:
        sys.exit(f"expected 7 letters in the logo, found {len(found)}")
    bx, by, bw, bh = box
    return [(lab == i)[by:by + bh, bx:bx + bw] for _, i in found]


def smooth(a, s):
    return ndi.gaussian_filter(a.astype(float), s)


def events(preset):
    """Which letters each note lights: one note each for f e r a l, then the first note of the
    coda lights O and S together, so the OS flashes as one thing."""
    melody = preset["melody"]
    assert len(melody) == 5, "one note for each of the letters f e r a l"
    out = [(start, k) for k, (start, _, _) in enumerate(melody)]
    start = preset["coda"][0][0]
    return out + [(start, 5), (start, 6)]


def last_note(preset):
    """when the last note of the tune (the coda included) starts"""
    return max(s for s, _, _ in preset["melody"] + preset.get("coda", []))


def ribbon_light(t, xs, ys):
    """Ribbons of light that stream in, twist, and gather into a line through the word.
    xs and ys are the screen positions of the pixels. Returns the light to add, as colours."""
    yc = 200.0
    c = np.clip((t - 1.0 - LEAD) / 1.9, 0, 1)
    c = c * c * (3 - 2 * c)                                  # 0 wide and wavy, 1 gathered
    flash = np.exp(-((t - 2.9 - LEAD) / 0.20) ** 2)
    gone = np.clip((t - 3.2 - LEAD) / 1.1, 0, 1)
    gone = gone * gone * (3 - 2 * gone)
    bright = min(1.0, t / 0.6) * (1 + 0.7 * flash) * (1 - gone)
    if bright <= 0:
        return 0.0
    head = t / (1.3 + LEAD) * 800 - 80                                # the ribbons stream in from the left
    left, right = 0 + c * 60, 700 - c * 90
    x = xs[None, :]
    reach = np.clip((head - x) / 160, 0, 1)
    ends = np.clip((x - left) / 50, 0, 1) * np.clip((right - x) / 50, 0, 1)
    light = np.zeros((len(ys), len(xs), 3))
    for k in range(5):
        off = (k - 2) * 38 * (1 - c)
        amp = (38 + 9 * k) * (1 - c) + 3
        lam = 260 + 40 * k
        wave = np.sin(2 * np.pi * x / lam + k * 1.7 - t * (2.4 + 0.5 * k) + c * 3)
        wave2 = 0.45 * np.sin(2 * np.pi * x / (lam * 0.55) - t * 3.1 + k)
        centre = yc + off + amp * (wave + wave2 * (1 - c))
        d = (ys[:, None] - centre) / (1 + 2.2 * flash)
        a = bright * reach * ends * 0.55
        light += (HOT * (np.exp(-(d / 2.4) ** 2) * a)[..., None]
                  + GLOW * (0.5 * np.exp(-(d / 10.0) ** 2) * a)[..., None])
    return light


def word_frames(preset, logo, style):
    """The word's region: a picture for every frame, the first and last being the logo."""
    bx, by, bw, bh = style["box"]
    base = logo[by:by + bh, bx:bx + bw].astype(float)
    masks = letters(logo, style["box"])
    bodies = [np.clip(smooth(m, 0.7), 0, 1)[..., None] for m in masks]
    halos = [smooth(m, 12)[..., None] for m in masks]
    allbody = np.clip(sum(b for b in bodies), 0, 1)
    ev = events(preset)
    end = last_note(preset) + preset.get("tail", TAIL)
    xs = (np.arange(bw) + bx)[None, :, None]
    sweep_start = max(s for s, _ in ev) + 0.15
    for i in range(int(np.ceil(end * FPS)) + 1):
        t = i / FPS
        # fade everything to nothing at the end so the last frame is the logo
        fade = 1.0 if t < end - 0.4 else max(0.0, (end - t) / 0.4)
        fade = np.sin(fade * np.pi / 2) ** 2
        img = base.copy()
        for start, letter in ev:
            dt = t - start
            if dt < 0:
                continue
            e = min(1.0, dt / 0.05) * np.exp(-dt / 0.38) * fade
            img = img * (1 - 0.85 * e * bodies[letter]) + HOT * 0.85 * e * bodies[letter]
            img += GLOW * 0.9 * e * halos[letter] * (1 - allbody)
        # a band of light crosses the word after the last note (twice in the long videos)
        for k, strength in enumerate((0.30, 0.20) if style["ribbons"] else (0.30,)):
            sp = (t - sweep_start - 2.2 * k) / 0.75
            if 0 <= sp <= 1:
                centre = 80 + sp * 540
                band = np.exp(-((xs - centre) / 55.0) ** 2)
                img += np.array([255, 200, 120.0]) * strength * band * allbody * fade * np.sin(sp * np.pi)
        if style["ribbons"]:
            # and the word keeps a slow glow, breathing, until it settles
            b = max(0.0, t - sweep_start - 0.5)
            swell = min(1.0, b / 1.0) * 0.5 * (1 - math.cos(2 * math.pi * b / 2.4))
            img += GLOW * 0.30 * swell * fade * sum(halos) * (1 - allbody)
        if style["ribbons"]:
            img += ribbon_light(t, np.arange(bw) + bx, np.arange(bh) + by)
            # coarse steps, so that it compresses (the light is smooth, so it is hardly seen)
            img = base + np.rint((img - base) / 5) * 5
        yield np.clip(np.rint(img), 0, 255).astype(np.uint8)


def swing(i, n, begin, cycles):
    """How far the tail is swung (0 is at rest) in frame i of n: a few swishes between `begin`
    (a time in seconds) and the end, and still at both ends."""
    m = i - int(begin * FPS)
    if m <= 0 or i >= n - 1:
        return 0.0
    u = m / (n - 1 - int(begin * FPS))
    return SWISH * math.sin(math.pi * u) * math.sin(2 * math.pi * cycles * u)


def tail_frames(stage, n, begin, cycles):
    cache = {}
    for i in range(n):
        ph = round(swing(i, n, begin, cycles), 4)
        if ph not in cache:
            cache[ph] = draw_tail(stage, ph)[RY0:RY1, RX0:RX1]
        yield cache[ph]


def frame_count(preset):
    ev = events(preset)
    return int(np.ceil((last_note(preset) + preset.get("tail", TAIL)) * FPS)) + 1


def all_frames(preset, logo, stage):
    """Every frame as full 1280x720 RGB, the first and last being the logo."""
    n = frame_count(preset)
    bx, by, bw, bh = STYLE["box"]
    tails = tail_frames(stage, n, STYLE["swish_from"], STYLE["swishes"])
    for word, tail in zip(word_frames(preset, logo, STYLE), tails):
        full = logo.copy()
        full[by:by + bh, bx:bx + bw] = word
        full[RY0:RY1, RX0:RX1] = tail
        yield full


def write_video(preset, logo, stage, out):
    mod = load_chime_module()
    with tempfile.TemporaryDirectory() as tmp:
        wav = f"{tmp}/chime.wav"
        mod.write(wav, preset)
        total = preset["total"]
        os.makedirs(os.path.dirname(out), exist_ok=True)
        # H.264 (high profile, level 4.0) and AAC at 44.1 kHz: what a small board can decode
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", str(FPS), "-i", "-", "-i", wav, "-c:v", "libx264", "-crf", "14", "-preset", "slow",
               "-profile:v", "high", "-level", "4.0", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
               "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", f"{total}", out]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        count = 0
        for full in all_frames(preset, logo, stage):
            p.stdin.write(full.tobytes())
            count += 1
        still = logo.tobytes()
        while count < int(total * FPS):
            p.stdin.write(still)
            count += 1
        p.stdin.close()
        if p.wait():
            sys.exit("ffmpeg failed")
    print(f"wrote {out}: {count} frames, {count / FPS:.1f} s, {os.path.getsize(out) // 1024} KB")


def check(logo, stage):
    if not np.array_equal(draw_tail(stage, 0), logo):
        print(f"FAIL: {LOGO} is not the stage with the tail at rest; run make-video.py --logo")
        return 1
    return 0


def main():
    stage = np.array(Image.open(STAGE).convert("RGB"))
    args = sys.argv[1:]
    if args[:1] == ["--logo"]:
        # a palette picture, like the logo always was (there are few enough colours)
        rgb = draw_tail(stage, 0)
        colours, index = np.unique(rgb.reshape(-1, 3), axis=0, return_inverse=True)
        pic = Image.fromarray(index.reshape(rgb.shape[:2]).astype(np.uint8), "P")
        pic.putpalette(colours.astype(np.uint8).tobytes())
        pic.save(LOGO)
        print(f"wrote {LOGO}")
        return
    logo = np.array(Image.open(LOGO).convert("RGB"))
    if args[:1] == ["--check"]:
        sys.exit(check(logo, stage))
    out = f"{OUTDIR}/{NAME}.mp4"
    if args[:1] == ["--out"] and len(args) == 2:
        out, args = args[1], []
    if args:
        sys.exit(__doc__)
    write_video(load_chime_module().PRESETS["ribbon"], logo, stage, out)


if __name__ == "__main__":
    main()
