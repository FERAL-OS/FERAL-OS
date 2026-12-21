#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""The "documentary" startup video: something with orange eyes wakes in the night grass.

    make-documentary.py [--version "0.1.1.1 Ferax"] [--out documentary.mp4]
    make-documentary.py --still T OUT.png [--version "..."]
"""
import math
import os
import random
import re
import sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vidkit as k
O=(255,122,0); K=(8,8,14); DUR=11.0; T_J=3.0
def f(s,b='-Bold'): return ImageFont.truetype(f'/usr/share/fonts/truetype/dejavu/DejaVuSansMono{b}.ttf',s)
def canvas(c):
    i=Image.new('RGB',(320,180),c); d=ImageDraw.Draw(i); d.fontmode='1'; return i,d
def cat(d,x,y,c,eye,open_):
    """open_: 0 shut, 1 half, 2 wide"""
    d.polygon([(x,y),(x+7,y+8),(x+19,y+8),(x+26,y),(x+26,y+22),(x+20,y+27),(x+6,y+27),(x,y+22)],fill=c)
    for ex in (x+5,x+17):
        if open_==0: continue
        d.rectangle([ex,y+(13 if open_==2 else 15),ex+4,y+16],fill=eye)
        if open_==2: d.rectangle([ex+2,y+13,ex+2,y+16],fill=K)
def eyes(t,wake,blinks):
    if t<wake: return 0
    if t<wake+0.25 or any(b<=t<b+0.2 for b in blinks): return 1 if t<wake+0.25 else 0
    return 2
def up(i,t):
    a=np.asarray(i.resize((1280,720),Image.NEAREST))
    fade=min(1.0,t/0.6,max(0.0,(DUR-t)/0.6))
    return a if fade>=1 else (a*fade).astype(np.uint8)
def audio():
    buf=np.zeros((int(DUR*k.RATE),2))
    k.pad(buf,[73.42,146.83,220.0,369.99],0.2,2.5,8.0,10.8,0.040)
    for i,(o,fq) in enumerate(zip(k.JINGLE_AT,k.JINGLE)):
        k.bell(buf,fq,T_J+o,0.9,0.07,pan=0.35+0.15*(i%3),partials=((1,1.0),(4.0,0.25),(9.0,0.08)))
    return k.finish(k.reverb(buf,2.4,0.32,seed=8))
def main(doc,frames,out):
    argv=sys.argv[1:]
    if '--version' in argv:
        i=argv.index('--version')
        argv[i+1]=re.sub(r'[^A-Za-z0-9 .+_-]','',argv[i+1]).strip()[:40]
    k.run(doc,DUR,frames,audio,out,argv)


def wordmark():
    w=np.array(Image.open(k.WORD).convert('RGBA'))
    parts,_=ndimage.label(w[...,3]>40)        # drop the stray specks around the letters
    size=np.bincount(parts.ravel())
    w[(size[parts]<200)&(parts>0),3]=0
    w=Image.fromarray(w)
    return w.crop(w.getbbox()).resize((460,100),Image.LANCZOS)


def frames(version):
    word=wordmark()
    rng=random.Random(3)
    stars=[(rng.randrange(320),rng.randrange(90),rng.choice([(255,255,255),(120,140,220)]),rng.random()*6) for _ in range(90)]
    blades=[(rng.randrange(320),rng.randrange(124,182),rng.randrange(3,13),rng.choice([-2,0,2]),rng.choice([(24,76,58),(36,102,70),(16,56,48)]),rng.random()*6) for _ in range(650)]
    def at(t):
        i,d=canvas((14,16,44))
        for x,y,c,p in stars:
            if math.sin(t*2+p)>-0.8: d.point((x,y),fill=c)
        d.ellipse([244,22,276,54],fill=(230,236,255)); d.ellipse([236,18,264,46],fill=(14,16,44))
        d.polygon([(0,108),(60,86),(130,110),(210,82),(320,106),(320,180),(0,180)],fill=(20,34,52))
        d.rectangle([0,120,320,180],fill=(12,40,36))
        cat(d,147,100,K,O,eyes(t,2.2,[5.4,8.3,8.7]))
        for x,y,h,lean,c,p in blades:
            d.line([(x,y),(x+lean+round(math.sin(t*1.6+p+x/40)),y-h)],fill=c)
        d.rectangle([0,150,320,180],fill=K)
        line="Here, the feral OS wakes."
        d.text((160-f(11).getlength(line)/2,153),line[:max(0,int((t-3.0)*18))],font=f(11),fill=(255,230,90))
        if t>5.8: d.text((160,173),"Do not make eye contact.",font=f(9,''),fill=(170,170,190),anchor='mm')
        if t>0.8:
            d.text((10,9),"PLANET FERAL",font=f(11),fill=(255,255,255)); d.text((10,23),version,font=f(9,''),fill=(150,170,230))
        a=up(i,t)
        shown=min(1.0,(t-7.2)/1.5)*min(1.0,(DUR-t)/0.6)    # the logo arrives at the end
        if shown<=0: return a
        out=Image.fromarray(a).convert('RGBA'); w=word.copy()
        w.putalpha(word.getchannel('A').point(lambda v:int(v*shown)))
        out.alpha_composite(w,(410,200))
        return np.asarray(out.convert('RGB'))
    return at

if __name__ == "__main__":
    main(__doc__, frames, 'documentary.mp4')
