#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Draw the "win98" startup video: a retro 90s setup window under a cloudy sky.

    make-win98.py [--version "0.1.1.1 Ferax"] [--out win98.mp4]
    make-win98.py --still T OUT.png [--version "..."]
"""
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vidkit as k

DUR = 10.0
T_J = 3.0     # when the jingle starts
F = "/usr/share/fonts/truetype/dejavu/DejaVuSans%s.ttf"


def reg(size):
    return ImageFont.truetype(F % "", size)


def bold(size):
    return ImageFont.truetype(F % "-Bold", size)


def make_frames(VERSION):
    W,H=1280,720; GREY=(192,192,192); NAVY=(0,0,128)

    def bevel(d,x0,y0,x1,y1,raised=True,fill=GREY):
        a,b=((255,255,255),(64,64,64)) if raised else ((64,64,64),(255,255,255))
        if fill: d.rectangle([x0,y0,x1-1,y1-1],fill=fill)
        for i in range(3):
            d.line([(x0+i,y1-1-i),(x0+i,y0+i),(x1-1-i,y0+i)],fill=a)
            d.line([(x1-1-i,y0+i),(x1-1-i,y1-1-i),(x0+i,y1-1-i)],fill=b)

    sky=Image.new('RGB',(W,H)); d=ImageDraw.Draw(sky)
    for y in range(H):
        t=y/H; d.line([(0,y),(W,y)],fill=tuple(int(a+(b-a)*t) for a,b in zip((22,103,199),(169,216,247))))
    def cloud(s):
        m=Image.new('L',(int(280*s)*2,int(140*s)*2),0); c=ImageDraw.Draw(m)
        for cx,cy,rx,ry in [(0,20,120,34),(-40,0,56,40),(30,-10,66,50)]:
            px,py=(140+cx)*s*2,(70+cy)*s*2
            c.ellipse([px-rx*s*2,py-ry*s*2,px+rx*s*2,py+ry*s*2],fill=217)
        return m.resize((m.width//2,m.height//2),Image.LANCZOS)
    clouds=[(cloud(s),x,y,v,int(140*s),int(70*s)) for x,y,s,v in [(150,120,1.1,9),(1100,90,1.3,6),(1010,520,1.6,12),(220,540,1.4,8),(640,40,.8,5)]]

    # taskbar
    d.rectangle([0,672,W,H],fill=GREY); bevel(d,0,672,W,H)
    bevel(d,7,679,92,713); d.text((49,696),'Start',font=bold(20),fill=0,anchor='mm')
    bevel(d,1120,679,1273,713,False,None); d.text((1196,696),'uconsole-a06',font=reg(20),fill=0,anchor='mm')

    # window, drawn once
    X,Y,WW,WH=293,100,694,490
    win=Image.new('RGB',(WW,WH),GREY); d=ImageDraw.Draw(win); bevel(d,0,0,WW,WH)
    for x in range(6,WW-6):
        t=(x-6)/(WW-12); d.line([(x,6),(x,45)],fill=(int(16*t),int(132*t),int(128+80*t)))
    d.text((18,26),'feral OS Setup',font=bold(20),fill=(255,255,255),anchor='lm')
    for i,g in enumerate(['_','□','×']):
        bx=WW-102+i*32; bevel(d,bx,13,bx+28,39); d.text((bx+14,25),g,font=bold(18),fill=0,anchor='mm')
    # pixel cat
    ox,oy,u=WW//2-64,66,8
    def poly(p,c): d.polygon([(ox+x*u,oy+y*u) for x,y in p],fill=c)
    def path(s):
        pts=[];x=y=0;i=0;tok=s.split()
        while i<len(tok):
            c=tok[i];v=list(map(int,tok[i+1:i+3 if c=='M' else i+2]))
            if c=='M': x,y=v;i+=3
            else:
                if c=='h': x+=v[0]
                if c=='v': y+=v[0]
                if c=='H': x=v[0]
                i+=2
            pts.append((x,y))
        return pts
    poly(path('M 1 0 h 2 v 1 h 1 v 1 h 1 v 1 h 6 V 0'.replace('V 0','v -1 h 1 v -1 h 1 v -1 h 2 v 10 h -1 v 2 h -2 v 1 h -2 v 1 H 6 v -1 H 4 v -1 H 2 v -2 H 1')),(0,0,0))
    poly(path('M 2 2 h 1 v 1 h 1 v 1 h 8 v -1 h 1 v -1 h 1 v 7 h -1 v 2 h -2 v 1 h -2 v 1 H 7 v -1 H 5 v -1 H 3 v -2 H 2'),(255,122,0))
    for x,y,w,h in [(4,6,2,2),(10,6,2,2),(7,9,2,1)]:
        d.rectangle([ox+x*u,oy+y*u,ox+(x+w)*u-1,oy+(y+h)*u-1],fill=0)
    bevel(d,84,200,610,327,False,(0,0,0))
    d.text((WW//2,362),'Starting your Peripheral Access Workstation...',font=reg(22),fill=0,anchor='mm')
    bevel(d,80,390,614,432,False,None)
    # status bar: version box fits whatever the name is
    size=18
    while reg(size).getlength(VERSION)>360 and size>10: size-=1
    vw=int(reg(size).getlength(VERSION))+28
    bevel(d,6,448,WW-10-vw,484,False,None); d.text((17,466),'Please wait while the cat wakes up',font=reg(18),fill=0,anchor='lm')
    bevel(d,WW-6-vw,448,WW-6,484,False,None); d.text((WW-6-vw//2,466),VERSION,font=reg(size),fill=0,anchor='mm')
    word=Image.open(k.WORD).convert('RGBA').resize((400,85),Image.LANCZOS)

    def frame_at(t):
        f=sky.copy()
        for m,x,y,v,hx,hy in clouds:
            f.paste((255,255,255),(int(x+v*(t-5))-hx,y-hy),m)
        if t>=0.6:
            w=win.copy(); wd=ImageDraw.Draw(w)
            if t>=T_J-0.3:
                a=float(np.clip((t-T_J+0.3)/0.8,0,1))
                al=word.getchannel('A').point(lambda p:int(p*a))
                w.paste(word,(147,221),al)
            n=int(np.clip((t-1.2)/7.8,0,1)*24)
            for i in range(n): wd.rectangle([87+i*22,398,104+i*22,423],fill=NAVY)
            s=min(1,(t-0.6)/0.25)
            if s<1:
                sw,sh=max(8,int(WW*s)),max(8,int(WH*s))
                f.paste(w.resize((sw,sh),Image.NEAREST),(X+(WW-sw)//2,Y+(WH-sh)//2))
            else: f.paste(w,(X,Y))
        fade=min(1,t/0.4)
        if fade<1: f=f.point(lambda p:int(p*fade))
        return np.asarray(f)
    return frame_at


def make_audio():
    buf=np.zeros((int(DUR*k.RATE),2))
    box=((1,1.0),(4.0,0.25),(9.0,0.08))
    for i,(o,fq,a) in enumerate(zip(k.JINGLE_AT,k.JINGLE,[.05,.05,.05,.09,.06,.05,.05,.08])):
        k.bell(buf,fq,T_J+o,0.9,a,pan=0.35+0.15*(i%3),partials=box)
    return k.finish(k.reverb(buf,2.2,0.28,seed=8))


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--version" in argv:
        i = argv.index("--version")
        argv[i + 1] = re.sub(r"[^A-Za-z0-9 .+_-]", "", argv[i + 1]).strip()[:40]
    k.run(__doc__, DUR, make_frames, make_audio, "win98.mp4", argv)
