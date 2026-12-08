#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the calico loaf into package/feral-splash/update.png.

Needs Pillow; run from the repo root. Any PNG can take the place of
update.png, so this is only for editing the loaf.
"""
from PIL import Image, ImageDraw, ImageFont

W, H, S = 960, 540, 3          # final size, and supersampling for smooth edges
ORANGE, DARK, WHITE = (255, 122, 0), (150, 68, 0), (255, 255, 255)

im = Image.new("RGB", (W * S, H * S), "black")
d = ImageDraw.Draw(im)


def box(*v):
    return [n * S for n in v]


def poly(points, fill):
    d.polygon([(x * S, y * S) for x, y in points], fill=fill)


def line(points, fill, width):
    d.line([(x * S, y * S) for x, y in points], fill=fill, width=width * S, joint="curve")


# a calico: white all over first, then orange and black patches
FUR, EDGE = (78, 70, 72), (165, 155, 150)
shape = Image.new("L", im.size, 0)
m = ImageDraw.Draw(shape)
m.rounded_rectangle(box(300, 200, 690, 345), radius=70 * S, fill=255)
m.ellipse(box(295, 120, 485, 285), fill=255)
for ear in ([(318, 170), (322, 92), (385, 140)], [(462, 170), (458, 92), (395, 140)]):
    m.polygon([(x * S, y * S) for x, y in ear], fill=255)

coat = Image.new("RGB", im.size, WHITE)
c = ImageDraw.Draw(coat)
c.ellipse(box(255, 55, 378, 214), fill=ORANGE)             # left ear and eye
c.ellipse(box(408, 55, 505, 168), fill=FUR)                # right ear
c.ellipse(box(488, 165, 612, 272), fill=ORANGE)            # saddle
c.ellipse(box(575, 190, 735, 305), fill=FUR)               # hip
c.ellipse(box(272, 290, 352, 372), fill=ORANGE)            # chest
im.paste(coat, (0, 0), shape)

poly([(331, 145), (333, 112), (360, 135)], DARK)           # inner ears
poly([(449, 145), (447, 112), (420, 135)], (190, 130, 135))
for x in (345, 405):                                       # closed eyes
    d.arc(box(x, 180, x + 30, 205), 20, 160, fill="black", width=6 * S)
poly([(382, 218), (398, 218), (390, 228)], (230, 120, 130))  # nose
d.arc(box(372, 218, 391, 244), 20, 150, fill="black", width=4 * S)
d.arc(box(389, 218, 408, 244), 30, 160, fill="black", width=4 * S)
for side, x in ((-1, 335), (1, 445)):                      # whiskers
    for dy in (-8, 8):
        line([(x, 228 + dy // 2), (x + side * 55, 228 + dy)], EDGE, 3)
for x in (355, 435):                                       # tucked paws
    d.rounded_rectangle(box(x, 318, x + 62, 352), radius=17 * S, fill=WHITE,
                        outline=EDGE, width=3 * S)
for i in range(201):                                       # tail, curled round
    t = i / 200
    x = (1 - t) ** 2 * 672 + 2 * (1 - t) * t * 722 + t ** 2 * 545
    y = (1 - t) ** 2 * 290 + 2 * (1 - t) * t * 372 + t ** 2 * 340
    r = 17 - 3 * t
    d.ellipse(box(x - r, y - r, x + r, y + r), fill=FUR if t < 0.6 else ORANGE)


def centred(text, y, size, fill):
    f = ImageFont.truetype("DejaVuSans-Bold.ttf", size * S)
    d.text((W * S / 2, y * S), text, font=f, fill=fill, anchor="mm")


centred("Updating", 395, 46, ORANGE)
centred("Do not unplug", 440, 28, WHITE)
# the progress bar is drawn by feral-splash at y 478 to 500

im.resize((W, H), Image.LANCZOS).save("package/feral-splash/update.png", optimize=True)
