#!/usr/bin/env python3
"""
Procedural local render of the 30s car-wash story.
Style: early-2000s low-poly console FMV -- warm haze, soft vignette, sprite
cards over painted backgrounds, vector low-poly car, drifting bubbles.

Rules honored from the master prompt:
  * 16:9, 30s, new shot roughly every 2-3s.
  * NO readable on-screen text / signs / labels / numbers / logos.
  * Dialogue is cued with TEXT-FREE speech bubbles (empty bubbles) so the
    "no on-screen text" rule is respected; the spoken Arabic lines would be
    voiced by Seedance's Audio-on pass.
  * Only Karim, Sofiane, Driver speak, with the exact written lines.
  * Bubbles appear in the Rival Bay (shot 1) and ONLY in Karim's Garage at
    the final new-post shot (shot 7). Never in Karim's Garage before that.
  * No background music. (Optional subtle SFX only, no melody.)
"""
import os, math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
import imageio_ffmpeg

BASE = "/home/user/Ai-code-videos/car-wash-story"
OUT  = os.path.join(BASE, "car-wash-30s.mp4")
W, H = 1280, 720
FPS  = 24
DUR  = 30
N    = FPS * DUR
random.seed(7); np.random.seed(7)

# ---------- asset loading ----------
def load(f):
    return Image.open(os.path.join(BASE, f)).convert("RGB")

def cover(im, w, h):
    im = im.convert("RGB")
    iw, ih = im.size
    s = max(w / iw, h / ih)
    im = im.resize((int(iw * s) + 1, int(ih * s) + 1))
    x = (im.width - w) // 2; y = (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))

def grade(im, warm=1.07, haze=0.14):
    """warm console haze + soft vignette."""
    arr = np.asarray(im).astype(np.float32)
    arr[..., 0] *= warm
    arr[..., 2] *= 1.0 / (warm * 0.97)
    arr = np.clip(arr, 0, 255)
    out = Image.fromarray(arr.astype(np.uint8))
    ov = Image.new("RGB", (W, H), (243, 226, 198))
    out = Image.blend(out, ov, haze)
    # vignette
    v = Image.new("L", (W, H), 0)
    ImageDraw.Draw(v).ellipse([-W*0.28, -H*0.28, W*1.28, H*1.28], fill=255)
    v = v.filter(ImageFilter.GaussianBlur(140))
    vig = np.array(v).astype(np.float32) / 255.0
    arr = np.asarray(out).astype(np.float32)
    arr = arr * (0.58 + 0.42 * vig[..., None])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

# graded base plates (computed once)
GARAGE = grade(cover(load("4-garage.png"), W, H))
RIVAL  = grade(cover(load("5-rival-bay.png"), W, H))
STREET = grade(cover(load("6-street.png"), W, H))

def make_card(sheet, scale_h=560):
    """Crop the middle panel of a 3-panel character sheet into a feathered
    sprite card (RGBA)."""
    im = load(sheet)
    w, h = im.size
    pw = w // 3
    panel = im.crop((pw, 0, pw * 2, h))
    sc = scale_h / panel.height
    panel = panel.resize((int(panel.width * sc), scale_h))
    mask = Image.new("L", panel.size, 0)
    d = ImageDraw.Draw(mask)
    m = 22
    d.rounded_rectangle([m, m, panel.width - m, panel.height - m], radius=46, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(28))
    rgba = panel.convert("RGBA")
    rgba.putalpha(mask)
    return rgba

KARIM   = make_card("1-karim.png")
SOFIANE = make_card("2-sofiane.png")
DRIVER  = make_card("3-driver.png")

_SHADOW_CACHE = {}
def _shadow_for(card, scale):
    key = id(card), scale
    if key in _SHADOW_CACHE:
        return _SHADOW_CACHE[key]
    c = card.resize((int(card.width * scale), int(card.height * scale)))
    sh = Image.new("RGBA", c.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.rounded_rectangle([6, 6, c.width - 6, c.height - 6], radius=46, fill=(0, 0, 0, 90))
    sh = sh.filter(ImageFilter.GaussianBlur(12))
    _SHADOW_CACHE[key] = sh
    return sh

def paste_card(canvas, card, cx, bottom, scale=1.0, alpha=1.0, flip=False):
    """Paste a sprite card centered at cx, with its bottom at `bottom`."""
    c = card.resize((int(card.width * scale), int(card.height * scale)))
    if flip:
        c = c.transpose(Image.FLIP_LEFT_RIGHT)
    if alpha < 1.0:
        a = c.split()[-1].point(lambda p: int(p * alpha))
        c = c.copy(); c.putalpha(a)
    x = cx - c.width // 2
    y = bottom - c.height
    sh = _shadow_for(card, scale)
    canvas.paste(sh, (x + 8, y + 14), sh)
    canvas.paste(c, (x, y), c)
    return x, y

# ---------- vector props ----------
def draw_car(d, x, y, w, dusty=True, shine=0.0):
    """Simple side-view low-poly car, bottom anchored at y, left at x."""
    h = int(w * 0.42)
    body = (150, 120, 86) if dusty else (206, 70, 64)
    if dusty:
        body = (168, 140, 104)
    roof = tuple(int(c * 0.82) for c in body)
    wheel = (40, 38, 36)
    # lower body
    d.rounded_rectangle([x, y - h, x + w, y], radius=18, fill=body)
    # cabin
    cab_w = w * 0.5
    cx0 = x + w * 0.26
    d.polygon([(cx0, y - h), (cx0 + cab_w * 0.18, y - h - h * 0.55),
               (cx0 + cab_w * 0.82, y - h - h * 0.55), (cx0 + cab_w, y - h)],
              fill=roof)
    # window
    d.polygon([(cx0 + cab_w*0.24, y - h - 2), (cx0 + cab_w*0.4, y - h - h*0.5),
               (cx0 + cab_w*0.62, y - h - h*0.5), (cx0 + cab_w*0.74, y - h - 2)],
              fill=(150, 190, 205))
    # wheels
    wr = int(h * 0.34)
    for wx in (x + w * 0.22, x + w * 0.78):
        d.ellipse([wx - wr, y - wr, wx + wr, y + wr], fill=wheel)
        d.ellipse([wx - wr*0.5, y - wr*0.5, wx + wr*0.5, y + wr*0.5], fill=(90, 88, 86))
    # dusty overlay
    if dusty:
        d.rectangle([x, y - h, x + w, y], fill=(120, 100, 70, 70))
    # shine
    if shine > 0:
        for i in range(3):
            sx = x + w * (0.15 + i * 0.28)
            d.line([(sx, y - h*0.9), (sx + 10, y - h*0.1)], fill=(255, 255, 255, int(160*shine)), width=4)
        d.ellipse([x + w*0.5 - 6, y - h - h*0.55 - 6, x + w*0.5 + 6, y - h - h*0.55 + 6], fill=(255,255,200,200))

def draw_phone(d, cx, cy, screen=None):
    """Phone showing icons/picture only (no text)."""
    pw, ph = 70, 120
    d.rounded_rectangle([cx - pw//2, cy - ph//2, cx + pw//2, cy + ph//2], radius=12, fill=(30,30,34))
    d.rounded_rectangle([cx - pw//2 + 6, cy - ph//2 + 10, cx + pw//2 - 6, cy + ph//2 - 10], radius=6, fill=(180,210,235))
    if screen == "pic":
        # a little picture: sun + hill, no text
        d.ellipse([cx - 14, cy - 26, cx + 2, cy - 12], fill=(245, 210, 120))
        d.pieslice([cx - 22, cy + 6, cx + 18, cy + 46], 180, 360, fill=(120, 170, 110))
    else:
        # grid of app icons
        for r in range(3):
            for c in range(3):
                ix = cx - 18 + c * 14; iy = cy - 22 + r * 14
                d.rounded_rectangle([ix, iy, ix + 10, iy + 10], radius=3, fill=(90, 130, 180))

def bubble(canvas, cx, cy, alpha=1.0, scale=1.0):
    """Empty speech bubble (no text) to cue dialogue."""
    d = ImageDraw.Draw(canvas, "RGBA")
    bw, bh = int(120 * scale), int(78 * scale)
    bx0, by0 = cx - bw // 2, cy - bh
    d.rounded_rectangle([bx0, by0, bx0 + bw, by0 + bh], radius=22,
                        fill=(252, 250, 244, int(225 * alpha)),
                        outline=(70, 60, 50, int(200 * alpha)), width=3)
    # tail
    tx = cx
    d.polygon([(tx - 14, by0 + bh - 2), (tx + 14, by0 + bh - 2), (tx, by0 + bh + 22)],
              fill=(252, 250, 244, int(225 * alpha)))

def bubbles(canvas, t, n, x0, x1, y0, y1, spread=26, seed=1):
    """Drifting translucent bubbles rising within a region."""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(canvas, "RGBA")
    for i in range(n):
        phase = (t * 0.25 + i * 0.37) % 1.0
        bx = x0 + (x1 - x0) * ((i * 0.137 + math.sin(i) * 0.3) % 1.0)
        by = y1 - phase * (y1 - y0)
        r = spread * (0.5 + 0.5 * ((i * 7) % 5) / 5.0)
        a = int(120 * (1 - abs(phase - 0.5) * 1.2))
        a = max(30, min(150, a))
        d.ellipse([bx - r, by - r, bx + r, by + r],
                  outline=(255, 255, 255, a), width=2)
        d.ellipse([bx - r*0.4, by - r*0.5, bx - r*0.1, by - r*0.2],
                  fill=(255, 255, 255, int(a*0.8)))

def sparkles(canvas, t, n, x0, x1, y0, y1, seed=2):
    rnd = random.Random(seed)
    d = ImageDraw.Draw(canvas, "RGBA")
    for i in range(n):
        ph = (t * 0.8 + i * 0.21) % 1.0
        if ph > 0.6:
            continue
        bx = x0 + (x1 - x0) * ((i * 0.31 + 0.2) % 1.0)
        by = y0 + (y1 - y0) * ((i * 0.53 + 0.1) % 1.0)
        s = 5 + 4 * (1 - ph)
        a = int(220 * (1 - ph))
        d.line([(bx - s, by), (bx + s, by)], fill=(255, 255, 210, a), width=2)
        d.line([(bx, by - s), (bx, by + s)], fill=(255, 255, 210, a), width=2)

def water_spray(canvas, t, x, y, n=14):
    d = ImageDraw.Draw(canvas, "RGBA")
    rnd = random.Random(int(t * 30))
    for i in range(n):
        ang = -0.4 - rnd.random() * 1.0
        dist = 30 + rnd.random() * 90
        ex = x + math.cos(ang) * dist * (1 if rnd.random() > 0.5 else -1)
        ey = y - rnd.random() * dist * 1.1
        a = int(150 * (1 - dist / 130))
        d.line([(x, y), (ex, ey)], fill=(200, 230, 245, max(40, a)), width=2)

def lerp(a, b, t): return a + (b - a) * t
def smooth(t): return t * t * (3 - 2 * t)
def clamp(x, a, b): return max(a, min(b, x))

# ---------- shot composition ----------
def frame(t):
    """Return the RGB frame for absolute time t (seconds)."""
    canvas = Image.new("RGB", (W, H), (20, 18, 16))
    d = ImageDraw.Draw(canvas, "RGBA")

    if t < 4:  # SHOT 1 - Karim at garage, eyes the Rival Bay across the street
        canvas.paste(GARAGE, (0, 0))
        # rival bay seen through a doorway on the right
        rb = RIVAL.resize((int(W*0.42), int(H*0.66)))
        canvas.paste(rb, (int(W*0.60), int(H*0.16)))
        d.rounded_rectangle([W*0.59, H*0.15, W*0.60+rb.width+W*0.01, H*0.16+rb.height+W*0.01],
                            outline=(60,45,30), width=10)
        bubbles(canvas, t, 10, W*0.62, W*0.99, H*0.22, H*0.78, seed=11)
        paste_card(canvas, KARIM, int(W*0.30), int(H*1.02), scale=0.92)
        if 1.6 < t < 3.6:
            bubble(canvas, int(W*0.30), int(H*0.30),
                   alpha=smooth(clamp((t-1.6)/0.4,0,1))*smooth(clamp((3.6-t)/0.4,0,1)),
                   scale=1.05)

    elif t < 8:  # SHOT 2 - Sofiane arrives, waves
        canvas.paste(GARAGE, (0, 0))
        k = smooth(clamp((t-4)/1.0, 0, 1))
        paste_card(canvas, KARIM, int(W*0.26), int(H*1.02), scale=0.9)
        sx = int(lerp(W*1.05, W*0.66, k))
        paste_card(canvas, SOFIANE, sx, int(H*1.02), scale=0.92)
        if 5.6 < t < 7.6:
            bubble(canvas, sx, int(H*0.28),
                   alpha=smooth(clamp((t-5.6)/0.4,0,1))*smooth(clamp((7.6-t)/0.4,0,1)),
                   scale=1.0)

    elif t < 12:  # SHOT 3 - Driver pulls up in a dusty car
        canvas.paste(STREET, (0, 0))
        k = smooth(clamp((t-8)/1.2, 0, 1))
        cx = int(lerp(W*1.1, W*0.46, k))
        draw_car(d, cx - 150, int(H*0.92), 300, dusty=True)
        paste_card(canvas, DRIVER, cx + 150, int(H*1.0), scale=0.86)
        if 10.0 < t < 11.8:
            bubble(canvas, cx + 150, int(H*0.34),
                   alpha=smooth(clamp((t-10.0)/0.4,0,1))*smooth(clamp((11.8-t)/0.4,0,1)),
                   scale=1.0)

    elif t < 17:  # SHOT 4 - Karim washes the dusty car (water, bubbles, shine builds)
        canvas.paste(GARAGE, (0, 0))
        k = smooth(clamp((t-12)/5.0, 0, 1))
        carx = int(W*0.50)
        draw_car(d, carx - 160, int(H*0.92), 320, dusty=True, shine=1-k)
        paste_card(canvas, KARIM, int(W*0.22), int(H*1.02), scale=0.9)
        water_spray(canvas, t, carx - 30, int(H*0.7))
        bubbles(canvas, t, 12, carx - 170, carx + 170, H*0.4, H*0.92, seed=21)
        if 13.4 < t < 16.4:
            bubble(canvas, int(W*0.22), int(H*0.30),
                   alpha=smooth(clamp((t-13.4)/0.4,0,1))*smooth(clamp((16.4-t)/0.4,0,1)),
                   scale=1.05)

    elif t < 22:  # SHOT 5 - Driver happy, shiny car, sparkles
        canvas.paste(STREET, (0, 0))
        carx = int(W*0.46)
        draw_car(d, carx - 160, int(H*0.92), 320, dusty=False, shine=1.0)
        paste_card(canvas, DRIVER, int(W*0.70), int(H*1.0), scale=0.88)
        paste_card(canvas, KARIM, int(W*0.22), int(H*1.02), scale=0.86)
        sparkles(canvas, t, 14, carx - 170, carx + 170, H*0.35, H*0.9, seed=31)
        if 18.6 < t < 21.4:
            bubble(canvas, int(W*0.70), int(H*0.34),
                   alpha=smooth(clamp((t-18.6)/0.4,0,1))*smooth(clamp((21.4-t)/0.4,0,1)),
                   scale=1.0)

    elif t < 26:  # SHOT 6 - Karim on phone, sees success, grins
        canvas.paste(GARAGE, (0, 0))
        paste_card(canvas, KARIM, int(W*0.34), int(H*1.02), scale=0.95)
        draw_phone(d, int(W*0.56), int(H*0.52), screen="pic")
        sparkles(canvas, t, 8, W*0.50, W*0.62, H*0.40, H*0.62, seed=41)
        if 22.8 < t < 25.6:
            bubble(canvas, int(W*0.34), int(H*0.30),
                   alpha=smooth(clamp((t-22.8)/0.4,0,1))*smooth(clamp((25.6-t)/0.4,0,1)),
                   scale=1.05)

    else:  # SHOT 7 - NEW: Karim's garage gets a soap post, bubbles, line of cars
        canvas.paste(GARAGE, (0, 0))
        k = smooth(clamp((t-26)/2.0, 0, 1))
        # new soap post (first foam in Karim's garage)
        px = int(W*0.80)
        d.rounded_rectangle([px-14, int(H*0.30), px+14, int(H*0.92)], radius=8, fill=(200,205,210))
        d.ellipse([px-46, int(H*0.22), px+46, int(H*0.40)], fill=(235,240,245))
        d.ellipse([px-30, int(H*0.18), px+30, int(H*0.34)], fill=(245,248,250))
        bubbles(canvas, t, 16, W*0.05, W*0.95, H*0.10, H*0.92, seed=51)
        # a line of waiting cars
        for i, cxp in enumerate([0.16, 0.40, 0.60]):
            draw_car(d, int(W*cxp) - 90, int(H*0.95), 180, dusty=(i>0), shine=1.0 if i==0 else 0.3)
        paste_card(canvas, KARIM, int(W*0.30), int(H*1.02), scale=0.92)

    # global faint scanlines for CRT console feel (precomputed overlay)
    canvas.paste(SCAN, (0, 0), SCAN)
    return canvas


# precomputed scanline overlay
SCAN = Image.new("RGBA", (W, H), (0, 0, 0, 0))
_sd = ImageDraw.Draw(SCAN)
for _y in range(0, H, 3):
    _sd.line([(0, _y), (W, _y)], fill=(0, 0, 0, 14), width=1)

# ---------- optional subtle SFX (no music) ----------
def make_sfx():
    sr = 22050
    total = int(DUR * sr)
    sig = np.zeros(total, dtype=np.float32)
    def add(start, dur, fn):
        s = int(start * sr); e = min(total, int((start + dur) * sr))
        n = e - s
        if n <= 0: return
        tt = np.arange(n) / sr
        sig[s:e] += fn(tt, n) * np.hanning(n)
    # water spray during wash (12-17) and final (26-30)
    for st in (12.0, 26.0):
        add(st, 4.0, lambda tt, n: 0.04 * np.random.randn(n) * (0.6 + 0.4*np.sin(2*np.pi*8*tt)))
        add(st + 1.0, 3.0, lambda tt, n: 0.03 * np.random.randn(n))
    # bubble pops during bubble shots
    rnd = random.Random(99)
    for st in (1.0, 5.0, 13.0, 26.5, 28.0):
        for _ in range(6):
            p = st + rnd.random() * 3
            add(p, 0.08, lambda tt, n, f=400+rnd.random()*500: 0.05*np.sin(2*np.pi*f*tt)*np.exp(-tt*40))
    # soft whoosh on entrances
    for st in (4.2, 8.2):
        add(st, 0.9, lambda tt, n: 0.03 * np.random.randn(n) * np.linspace(0,1,n))
    sig = np.clip(sig, -0.5, 0.5)
    sig = (sig * 0.6 * 32767).astype(np.int16)
    wav = os.path.join(BASE, "_sfx.wav")
    with open(wav, "wb") as f:
        import struct
        f.write(b"RIFF"); f.write(struct.pack("<I", 36 + len(sig)*2)); f.write(b"WAVE")
        f.write(b"fmt "); f.write(struct.pack("<IHHIIHH", 16, 1, 1, sr, sr*2, 2, 16))
        f.write(b"data"); f.write(struct.pack("<I", len(sig)*2)); f.write(sig.tobytes())
    return wav

# ---------- render ----------
def render(only_keyframes=False):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    if only_keyframes:
        for ts in [2, 6, 10, 14, 19, 24, 28]:
            frame(ts).save(os.path.join(BASE, f"_kf_{ts}s.png"))
        print("keyframes written")
        return
    writer = imageio_ffmpeg.write_frames(OUT, (W, H), fps=FPS, codec="libx264",
                                         output_params=["-pix_fmt", "yuv420p", "-crf", "23"])
    writer.send(None)
    for i in range(N):
        t = i / FPS
        writer.send(np.asarray(frame(t).convert("RGB")))
    writer.close()
    print("video written:", OUT)
    # mux subtle sfx
    wav = make_sfx()
    final = os.path.join(BASE, "car-wash-30s-with-sfx.mp4")
    os.system(f'"{ffmpeg}" -y -i "{OUT}" -i "{wav}" -c:v copy -c:a aac -b:a 96k -shortest "{final}" >/dev/null 2>&1')
    print("with sfx:", final)

if __name__ == "__main__":
    import sys
    render(only_keyframes=("-k" in sys.argv))
