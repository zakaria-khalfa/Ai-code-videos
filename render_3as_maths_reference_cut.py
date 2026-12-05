#!/usr/bin/env python3
"""Render the redesigned reference-matched 3AS derivatives lesson.

The French revision Reel is the visual master; all lesson content remains the
original Arabic/French lesson on f(x)=x²−4x+3. Render with requirements-video.txt.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont
import arabic_reshaper
from bidi.algorithm import get_display
import imageio_ffmpeg

OUT = Path(__file__).with_name("3as-derivative-variations-reference-cut.mp4")
W, H = 720, 1280                  # Master raster; Lanczos-upscaled to 1080×1920.
OUT_W, OUT_H = 1080, 1920
FPS = 30
CROSSFADE = 0.20
REVEAL = 0.78
DURATIONS = [3.8, 5.4, 4.3, 4.9, 5.3, 4.0, 6.2, 4.0]

NAVY = (23, 53, 76)
INK = (31, 45, 58)
BLUE = (44, 113, 165)
ORANGE = (241, 163, 57)
GREEN = (46, 166, 126)
RED = (205, 83, 94)
PALE = (238, 247, 251)
WHITE = (255, 255, 255)
MUTED = (118, 137, 151)
PALE_BLUE = (226, 239, 248)
PALE_ORANGE = (255, 244, 225)
PALE_GREEN = (232, 247, 239)
PALE_RED = (252, 235, 237)
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_MATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def ease_out(v: float) -> float:
    v = clamp(v)
    return 1 - (1 - v) ** 3


def font(size: int, bold: bool = False, math_font: bool = False):
    path = FONT_MATH if math_font else (FONT_BOLD if bold else FONT_REG)
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def ar(text: str) -> str:
    return get_display(arabic_reshaper.reshape(text))


def rgba(color, alpha=255):
    return tuple(color[:3]) + (int(clamp(alpha / 255) * 255),)


def mix(c1, c2, t):
    t = clamp(t)
    return tuple(round(a * (1-t) + b * t) for a, b in zip(c1, c2))


def put_text(draw, xy, text, size, color=INK, bold=False, rtl=False,
             anchor="mm", math_font=False, alpha=255):
    value = ar(text) if rtl else text
    draw.text(xy, value, font=font(size, bold=bold, math_font=math_font),
              fill=rgba(color, alpha), anchor=anchor)


def card(draw, box, radius=20, fill=WHITE, alpha=255, shadow=True,
         outline=None, outline_width=1):
    x1, y1, x2, y2 = box
    if shadow:
        draw.rounded_rectangle((x1, y1+7, x2, y2+7), radius=radius,
                               fill=rgba((30, 64, 83), int(alpha*.09)))
    draw.rounded_rectangle(box, radius=radius, fill=rgba(fill, alpha),
                           outline=rgba(outline, alpha) if outline else None,
                           width=outline_width)


def background():
    img = Image.new("RGB", (W, H))
    px = img.load()
    top = (247, 251, 253)
    bottom = (231, 244, 249)
    for y in range(H):
        t = y / max(1, H-1)
        c = tuple(round(a*(1-t)+b*t) for a,b in zip(top,bottom))
        for x in range(W):
            px[x,y] = c
    glow = Image.new("RGBA", (W,H), (0,0,0,0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((-250, 780, 300, 1450), fill=(255, 225, 191, 82))
    gd.ellipse((460, -260, 930, 340), fill=(207, 230, 250, 90))
    glow = glow.filter(ImageFilter.GaussianBlur(100))
    img = img.convert("RGBA")
    img.alpha_composite(glow)
    return img

BASE = background()


def reveal(t, start, duration=.42):
    return ease_out((t-start)/duration)


def card_pop(draw, box, t, start=0.0, radius=20, fill=WHITE):
    p = reveal(t, start)
    if p <= 0:
        return 0.0
    x1,y1,x2,y2 = box
    lift = round((1-p)*18)
    moved = (x1, y1+lift, x2, y2+lift)
    card(draw, moved, radius, fill, alpha=round(255*p))
    return p


def pill(draw, center, label, fill, text_color=WHITE, size=18,
         rtl=False, t=1.0, start=0.0, horizontal=15):
    p = reveal(t,start)
    if p <= 0:
        return
    x,y=center
    label_value = ar(label) if rtl else label
    f=font(size,bold=True)
    bb=draw.textbbox((0,0),label_value,font=f,anchor="lt")
    w=bb[2]-bb[0]+horizontal*2
    h=bb[3]-bb[1]+18
    lift=round((1-p)*12)
    draw.rounded_rectangle((x-w//2,y-h//2+lift,x+w//2,y+h//2+lift),
                           radius=h//2,fill=rgba(fill,round(255*p)))
    put_text(draw,(x,y+lift),label,size,text_color,bold=True,rtl=rtl,alpha=round(255*p))


def card_title(draw, box, title, t, start, tint=BLUE, rtl=True):
    x1,y1,x2,y2=box
    put_text(draw,((x1+x2)//2,y1+27),title,17,tint,bold=True,rtl=rtl,
             alpha=round(255*reveal(t,start)))


def draw_header(img, section: int, t: float):
    d=ImageDraw.Draw(img)
    # Small series-style wordmark and restrained book mark.
    book_alpha=round(255*reveal(t,0,.22))
    bx,by=306,28
    d.rounded_rectangle((bx-14,by-10,bx-1,by+9),radius=3,
                        fill=rgba(WHITE,book_alpha),outline=rgba(BLUE,book_alpha),width=1)
    d.rounded_rectangle((bx+1,by-10,bx+14,by+9),radius=3,
                        fill=rgba(WHITE,book_alpha),outline=rgba(BLUE,book_alpha),width=1)
    d.line((bx,by-8,bx,by+8),fill=rgba(ORANGE,book_alpha),width=2)
    put_text(d,(329,28),"SmartStudyDZ",13,NAVY,bold=True,anchor="lm",alpha=book_alpha)

    # Eight compact lesson markers; completed nodes fill in, the active node pops.
    y=72
    xs=[185+i*50 for i in range(8)]
    for i,x in enumerate(xs,1):
        d.line((x+12,y,x+38,y),fill=(216,229,236,255),width=3)
        if i < section:
            fill=GREEN; fg=WHITE; r=11
        elif i == section:
            fill=BLUE; fg=WHITE; r=14
        else:
            fill=WHITE; fg=(151,169,181); r=11
        if i==section:
            active=reveal(t,0,.32)
            r=round(10+4*active)
        d.ellipse((x-r,y-r,x+r,y+r),fill=fill,
                  outline=rgba((207,222,231),255) if i>section else None,width=1)
        put_text(d,(x,y),str(i),11 if i!=section else 13,fg,bold=True)

    titles=["مقدمة الدرس","حساب المشتقة","النقطة الحرجة","إشارة المشتقة",
            "جدول التغيّرات","منهجية الحل","التمثيل البياني","الخلاصة"]
    put_text(d,(342,119),titles[section-1],23,NAVY,bold=True,rtl=True,
             alpha=round(255*reveal(t,0,.32)))
    active=reveal(t,0,.36)
    cx,cy=572,117
    bw,bh=34+10*active,36+10*active
    d.rounded_rectangle((cx-bw//2,cy-bh//2,cx+bw//2,cy+bh//2),
                        radius=round(10+3*active),fill=BLUE)
    # The chapter numeral rolls upward from the preceding section, then settles.
    if section>1:
        put_text(d,(cx,cy-round(13*active)),str(section-1),20,WHITE,bold=True,
                 alpha=round(255*(1-active)))
    put_text(d,(cx,cy+round(13*(1-active))),str(section),22,WHITE,bold=True,
             alpha=round(255*active))
    pill(d,(360,166),"Dérivées & Variations",ORANGE,WHITE,16,t=t,start=.08,horizontal=17)
    put_text(d,(360,198),"3AS  •  Mathématiques",13,MUTED,bold=True,alpha=round(255*reveal(t,.14,.3)))


def scene_frame(section: int, progress: float) -> Image.Image:
    # `progress` is elapsed reveal-time in REVEAL units and may exceed 1 during
    # a scene's reading hold; individual reveals clamp themselves when complete.
    t=max(0.0,progress)
    img=BASE.copy()
    layer=Image.new("RGBA",(W,H),(0,0,0,0))
    if section != 8:
        draw_header(layer,section,t)
    d=ImageDraw.Draw(layer)

    if section==1:
        put_text(d,(360,265),"دراسة تغيّرات الدالة",24,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.08,.38)))
        box=(52,321,668,575)
        p=card_pop(d,box,t,.14,radius=24)
        put_text(d,(360,367),"الدالة المدروسة",17,BLUE,bold=True,rtl=True,alpha=round(255*p))
        # Large, clean LTR mathematical focal point with a true superscript glyph.
        put_text(d,(360,443),"f(x) = x² − 4x + 3",40,NAVY,bold=True,math_font=True,
                 alpha=round(255*reveal(t,.4,.45)))
        d.line((222,492,498,492),fill=rgba(ORANGE,round(255*reveal(t,.55,.28))),width=3)
        card_pop(d,(72,625,648,810),t,.62,radius=20)
        put_text(d,(360,675),"المطلوب",17,ORANGE,bold=True,rtl=True,alpha=round(255*reveal(t,.68,.32)))
        put_text(d,(360,725),"تحديد مجالات التناقص والتزايد",22,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.82,.38)))
        pill(d,(360,875),"من إشارة المشتقة إلى جدول التغيّرات",NAVY,WHITE,16,
             rtl=True,t=t,start=1.0,horizontal=18)

    elif section==2:
        put_text(d,(360,255),"نشتقّ كل حدٍّ على حدة",21,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.04,.32)))
        rows=[("(x²)′ = 2x","مشتقة حدّ التربيع",BLUE),
              ("(−4x)′ = −4","مشتقة الحدّ الخطي",ORANGE),
              ("(3)′ = 0","مشتقة الثابت",GREEN)]
        for i,(formula,label,tint) in enumerate(rows):
            box=(58,300+i*132,662,408+i*132)
            p=card_pop(d,box,t,.12+i*.24,radius=18)
            card_title(d,box,label,t,.15+i*.24,tint)
            put_text(d,(360,box[1]+67),formula,28,INK,bold=True,math_font=True,
                     alpha=round(255*reveal(t,.24+i*.24,.40)))
        box=(48,719,672,899)
        p=card_pop(d,box,t,.94,radius=21,fill=(255,255,255))
        put_text(d,(360,758),"النتيجة",16,ORANGE,bold=True,rtl=True,alpha=round(255*p))
        put_text(d,(360,808),"f′(x) = 2x − 4",29,NAVY,bold=True,math_font=True,
                 alpha=round(255*reveal(t,1.03,.42)))
        put_text(d,(360,853),"= 2(x − 2)",27,BLUE,bold=True,math_font=True,
                 alpha=round(255*reveal(t,1.33,.42)))

    elif section==3:
        put_text(d,(360,268),"نبحث عن القيم التي تنعدم عندها المشتقة",19,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.04,.32)))
        box=(58,332,662,672)
        card_pop(d,box,t,.16,radius=22)
        for i,(formula,caption) in enumerate([
            ("f′(x) = 0","نساوي المشتقة بالصفر"),
            ("2(x − 2) = 0","نعوّض بصيغة المشتقة"),
            ("x = 2","النقطة الحرجة")]):
            yy=390+i*82
            if i==2:
                d.rounded_rectangle((123,yy-27,597,yy+30),radius=15,
                                    fill=rgba(PALE_ORANGE,round(255*reveal(t,.9,.35))))
            put_text(d,(360,yy),formula,30 if i!=2 else 32,
                     ORANGE if i==2 else NAVY,bold=True,math_font=True,
                     alpha=round(255*reveal(t,.28+i*.3,.4)))
            if i<2:
                put_text(d,(360,yy+31),caption,13,MUTED,rtl=True,
                         alpha=round(255*reveal(t,.35+i*.3,.38)))
        pill(d,(246,761),"x = 2",WHITE,NAVY,18,t=t,start=1.02,horizontal=18)
        pill(d,(486,761),"القيمة الحرجة",ORANGE,WHITE,17,rtl=True,t=t,start=1.12,horizontal=18)
        put_text(d,(360,840),"عندها تتغيّر إشارة المشتقة",19,BLUE,bold=True,rtl=True,
                 alpha=round(255*reveal(t,1.36,.42)))

    elif section==4:
        put_text(d,(360,252),"ندرس إشارة المشتقة",20,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.04,.32)))
        put_text(d,(360,281),"f′(x) = 2(x − 2)",18,BLUE,bold=True,math_font=True,
                 alpha=round(255*reveal(t,.18,.32)))
        box=(44,324,676,780)
        card_pop(d,box,t,.15,radius=22)
        x_label=118; col=[270,438,594]
        # Soft row bands clarify the negative interval, critical point, and positive interval.
        d.rounded_rectangle((159,397,354,720),radius=13,
                            fill=rgba(PALE_RED,round(255*reveal(t,.42,.3))))
        d.rounded_rectangle((520,397,635,720),radius=13,
                            fill=rgba(PALE_GREEN,round(255*reveal(t,.58,.3))))
        d.rounded_rectangle((389,397,487,720),radius=13,
                            fill=rgba(PALE_ORANGE,round(255*reveal(t,.72,.3))))
        for yy in [510,622]: d.line((78,yy,642,yy),fill=(225,234,239,255),width=2)
        # Horizontal labels and aligned values; columns retain a strict common baseline.
        put_text(d,(x_label,452),"x",22,BLUE,bold=True,math_font=True)
        put_text(d,(x_label,566),"f′(x)",19,BLUE,bold=True,math_font=True)
        put_text(d,(x_label,677),"الإشارة",16,MUTED,bold=True,rtl=True)
        for x,v in zip(col,["−∞","2","+∞"]):
            put_text(d,(x,452),v,24,ORANGE if v=="2" else INK,bold=True,math_font=True)
        put_text(d,(col[0],566),"−",34,RED,bold=True,math_font=True)
        put_text(d,(col[1],566),"0",26,ORANGE,bold=True,math_font=True)
        put_text(d,(col[2],566),"+",34,GREEN,bold=True,math_font=True)
        # Interval strokes grow outward from the critical point.
        q=reveal(t,.84,.48)
        d.line((col[1],620,col[1]-(col[1]-col[0])*q,620),fill=rgba(RED,round(255*q)),width=5)
        d.line((col[1],620,col[1]+(col[2]-col[1])*q,620),fill=rgba(GREEN,round(255*q)),width=5)
        put_text(d,(col[0],678),"−",22,RED,bold=True,math_font=True)
        put_text(d,(col[1],678),"0",20,ORANGE,bold=True,math_font=True)
        put_text(d,(col[2],678),"+",22,GREEN,bold=True,math_font=True)
        pill(d,(220,850),"سالبة",PALE_RED,RED,17,rtl=True,t=t,start=1.1)
        pill(d,(500,850),"موجبة",PALE_GREEN,GREEN,17,rtl=True,t=t,start=1.3)

    elif section==5:
        put_text(d,(360,259),"من إشارة المشتقة نستنتج اتجاه التغيّر",20,INK,bold=True,
                 rtl=True,alpha=round(255*reveal(t,.04,.32)))
        box=(38,315,682,846)
        card_pop(d,box,t,.14,radius=22)
        x0,x1,x2,x3=106,254,432,610
        yx,yp,yf=391,514,676
        for yy in [448,574]: d.line((65,yy,655,yy),fill=(226,235,240,255),width=2)
        for y,label in [(yx,"x"),(yp,"f′(x)"),(yf,"f(x)")]:
            put_text(d,(x0,y),label,21,BLUE,bold=True,math_font=True)
        for x,v in [(x1,"−∞"),(x2,"2"),(x3,"+∞")]:
            put_text(d,(x,yx),v,23,ORANGE if v=="2" else INK,bold=True,math_font=True)
        put_text(d,(x1,yp),"−",31,RED,bold=True,math_font=True)
        put_text(d,(x2,yp),"0",26,ORANGE,bold=True,math_font=True)
        put_text(d,(x3,yp),"+",31,GREEN,bold=True,math_font=True)
        # Increasing and decreasing arrows are revealed left-to-right, then rightward.
        left_p=reveal(t,.60,.75); right_p=reveal(t,1.02,.75)
        put_text(d,(x1+5,yf),"+∞",22,MUTED,bold=True,math_font=True)
        put_text(d,(x2,yf),"−1",25,ORANGE,bold=True,math_font=True)
        put_text(d,(x3-5,yf),"+∞",22,MUTED,bold=True,math_font=True)
        def arrow(start,end,color,p):
            ex=start+(end-start)*p
            d.line((start,yf,ex,yf),fill=rgba(color,round(255*p)),width=4)
            if p>.94:
                direction=1 if end>start else -1
                d.polygon([(end,yf),(end-direction*12,yf-7),(end-direction*12,yf+7)],
                          fill=color)
        arrow(x1+40,x2-39,RED,left_p)
        arrow(x2+39,x3-40,GREEN,right_p)
        card_pop(d,(52,856,668,928),t,1.12,radius=15)
        put_text(d,(360,892),"f(2) = 2² − 4 × 2 + 3 = 4 − 8 + 3 = −1",17,NAVY,
                 bold=True,math_font=True,alpha=round(255*reveal(t,1.24,.4)))
        pill(d,(245,967),"]−∞, 2]",PALE_RED,RED,16,t=t,start=1.38)
        pill(d,(495,967),"متناقصة",PALE_RED,RED,16,rtl=True,t=t,start=1.38)
        pill(d,(245,1026),"[2, +∞[",PALE_GREEN,GREEN,16,t=t,start=1.58)
        pill(d,(495,1026),"متزايدة",PALE_GREEN,GREEN,16,rtl=True,t=t,start=1.58)
        pill(d,(245,1085),"f(2) = −1",PALE_ORANGE,ORANGE,16,t=t,start=1.78)
        pill(d,(495,1085),"القيمة الصغرى",ORANGE,WHITE,16,rtl=True,t=t,start=1.78)

    elif section==6:
        put_text(d,(360,264),"ثلاث خطوات لدراسة التغيّرات",21,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.04,.32)))
        steps=[("1","احسب المشتقة",BLUE),
               ("2","ادرس إشارة المشتقة",ORANGE),
               ("3","أنشئ جدول التغيّرات",GREEN)]
        for i,(num,label,color) in enumerate(steps):
            y=334+i*174
            box=(52,y,668,y+125)
            p=card_pop(d,box,t,.13+i*.38,radius=20)
            d.ellipse((80,y+31,148,y+99),fill=rgba(color,round(255*p)))
            put_text(d,(114,y+65),num,27,WHITE,bold=True,alpha=round(255*p))
            put_text(d,(390,y+65),label,22,INK,bold=True,rtl=True,
                     alpha=round(255*reveal(t,.22+i*.38,.4)))
            # Restrained drawn check, one stroke then the other.
            cp=reveal(t,.60+i*.38,.48)
            d.rounded_rectangle((594,y+45,631,y+82),radius=9,
                                outline=rgba(GREEN,round(255*cp)),width=2)
            if cp>.4:
                d.line((602,y+64,610,y+72),fill=rgba(GREEN,round(255*cp)),width=3)
                d.line((610,y+72,624,y+54),fill=rgba(GREEN,round(255*cp)),width=3)

    elif section==7:
        put_text(d,(360,260),"المنحنى يبيّن نقطة الصغرى واتجاه التغيّر",19,INK,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.04,.32)))
        box=(42,308,678,950)
        card_pop(d,box,t,.14,radius=22)
        left,right,top,bottom=132,627,373,832
        xmin,xmax,ymin,ymax=-1,5,-2,8
        def X(x): return left+(x-xmin)/(xmax-xmin)*(right-left)
        def Y(y): return bottom-(y-ymin)/(ymax-ymin)*(bottom-top)
        # Subtle integer grid, clear zero axes, and well-labeled coordinate system.
        for gx in range(xmin,xmax+1):
            xx=X(gx); col=(228,236,241,255) if gx else (122,145,159,255)
            d.line((xx,top,xx,bottom),fill=col,width=2 if gx==0 else 1)
            put_text(d,(xx,bottom+22),str(gx),14,MUTED,math_font=True)
        for gy in [-2,0,2,4,6,8]:
            yy=Y(gy); col=(140,158,169,255) if gy==0 else (228,236,241,255)
            d.line((left,yy,right,yy),fill=col,width=2 if gy==0 else 1)
            put_text(d,(left-25,yy),str(gy),13,MUTED,math_font=True)
        d.line((left,Y(0),right,Y(0)),fill=NAVY,width=3)
        d.line((X(0),top,X(0),bottom),fill=NAVY,width=3)
        put_text(d,(right-9,Y(0)-22),"x",17,NAVY,bold=True,math_font=True)
        put_text(d,(X(0)+18,top+10),"y",17,NAVY,bold=True,math_font=True)
        # Exact quadratic sampled densely: y=x²−4x+3, roots 1 and 3, vertex (2,−1).
        pts=[]
        for i in range(181):
            xv=xmin+(xmax-xmin)*i/180
            yv=xv*xv-4*xv+3
            pts.append((X(xv),Y(yv)))
        q=reveal(t,.45,.98)
        n=max(2,int(2+(len(pts)-2)*q))
        d.line(pts[:n],fill=BLUE,width=5,joint="curve")
        for xval,yval,label,col,offset in [
            (1,0,"(1, 0)",GREEN,(-3,-30)),
            (2,-1,"(2, −1)",ORANGE,(34,14)),
            (3,0,"(3, 0)",GREEN,(8,-30))]:
            px,py=X(xval),Y(yval)
            d.ellipse((px-7,py-7,px+7,py+7),fill=col,outline=WHITE,width=2)
            put_text(d,(px+offset[0],py+offset[1]),label,13,col,bold=True,math_font=True,
                     alpha=round(255*reveal(t,.82,.35)))
        pill(d,(360,1022),"f(x) = x² − 4x + 3",WHITE,NAVY,18,t=t,start=1.18,horizontal=20)
        pill(d,(242,1084),"(2, −1)",PALE_ORANGE,ORANGE,17,
             t=t,start=1.42,horizontal=17)
        pill(d,(495,1084),"رأس القطع المكافئ",PALE_ORANGE,ORANGE,16,
             rtl=True,t=t,start=1.42,horizontal=17)

    elif section==8:
        # Separate deep-navy closing slate, matching the master Reel's outro language.
        img=Image.new("RGBA",(W,H),(9,36,59,255))
        glow=Image.new("RGBA",(W,H),(0,0,0,0))
        gd=ImageDraw.Draw(glow)
        gd.ellipse((110,80,610,560),fill=(31,104,152,120))
        glow=glow.filter(ImageFilter.GaussianBlur(90))
        img.alpha_composite(glow)
        d=ImageDraw.Draw(layer)
        d.rectangle((70,155,650,160),fill=ORANGE)
        p=reveal(t,.08,.38)
        d.ellipse((300,235,420,355),fill=WHITE,outline=ORANGE,width=3)
        # A simple, original open-book mathematical mark; not a borrowed logo graphic.
        d.rounded_rectangle((329,266,358,315),radius=4,fill=(246,250,252),outline=BLUE,width=2)
        d.rounded_rectangle((360,266,389,315),radius=4,fill=(246,250,252),outline=BLUE,width=2)
        d.line((359,271,359,311),fill=ORANGE,width=2)
        put_text(d,(360,329),"3AS",11,NAVY,bold=True)
        put_text(d,(360,415),"Dérivées & Variations",25,WHITE,bold=True,
                 alpha=round(255*p))
        d.line((248,460,472,460),fill=rgba(ORANGE,round(255*reveal(t,.3,.35))),width=3)
        card(d,(62,510,658,790),radius=21,fill=(19,55,81),alpha=round(245*reveal(t,.42,.4)),
             shadow=False,outline=(79,119,146),outline_width=1)
        put_text(d,(485,562),"متناقصة على",17,WHITE,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.56,.42)))
        put_text(d,(240,562),"]−∞, 2]",19,WHITE,bold=True,math_font=True,
                 alpha=round(255*reveal(t,.56,.42)))
        put_text(d,(485,630),"متزايدة على",17,WHITE,bold=True,rtl=True,
                 alpha=round(255*reveal(t,.72,.42)))
        put_text(d,(240,630),"[2, +∞[",19,WHITE,bold=True,math_font=True,
                 alpha=round(255*reveal(t,.72,.42)))
        put_text(d,(485,710),"القيمة الصغرى",17,(255,199,112),bold=True,rtl=True,
                 alpha=round(255*reveal(t,.88,.42)))
        put_text(d,(240,710),"f(2) = −1",20,(255,199,112),bold=True,math_font=True,
                 alpha=round(255*reveal(t,.88,.42)))
        put_text(d,(360,855),"بالتوفيق في البكالوريا",20,(225,236,244),bold=True,
                 rtl=True,alpha=round(255*reveal(t,1.12,.42)))
        d.ellipse((345,880,375,910),fill=rgba(ORANGE,round(255*reveal(t,1.4,.3))))
    img.alpha_composite(layer)
    return img.convert("RGB")


def render():
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
    command=[ffmpeg,"-hide_banner","-loglevel","error","-y",
             "-f","rawvideo","-pix_fmt","rgb24","-s:v",f"{W}x{H}",
             "-r",str(FPS),"-i","-","-an","-vf",
             f"scale={OUT_W}:{OUT_H}:flags=lanczos","-c:v","libx264",
             "-preset","medium","-crf","15","-pix_fmt","yuv420p",
             "-movflags","+faststart","-metadata",
             "title=3AS Maths — dérivées et variations (French-reference redesign)",
             "-metadata","comment=Silent 1080x1920 educational lesson, 30 fps",
             str(OUT)]
    proc=subprocess.Popen(command,stdin=subprocess.PIPE,stderr=subprocess.PIPE)
    assert proc.stdin is not None
    previous=None
    fade_frames=max(1,round(CROSSFADE*FPS))
    try:
        for scene_no,duration in enumerate(DURATIONS,1):
            count=round(duration*FPS)
            last=None
            for frame_no in range(count):
                elapsed=frame_no/FPS
                # Reveal elements in beats, then preserve a generous reading hold.
                progress=elapsed/REVEAL
                frame=scene_frame(scene_no,progress)
                if previous is not None and frame_no<fade_frames:
                    frame=Image.blend(previous,frame,(frame_no+1)/fade_frames)
                proc.stdin.write(frame.tobytes())
                last=frame
            previous=last.copy() if last is not None else previous
    except BrokenPipeError:
        pass
    finally:
        proc.stdin.close()
    error=proc.stderr.read().decode("utf-8",errors="replace") if proc.stderr else ""
    code=proc.wait()
    if code:
        raise RuntimeError(error[-5000:])
    print(f"Rendered {OUT} ({OUT.stat().st_size:,} bytes; {OUT_W}x{OUT_H}, {FPS} fps)")


if __name__=="__main__":
    render()
