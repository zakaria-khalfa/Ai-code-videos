#!/usr/bin/env python3
"""PIXO — an 8-bit x low-poly character, drawn entirely with code (Pillow).

The character is authored on a small integer grid (like a real 8-bit sprite).
Every shape is a flat polygon / rectangle snapped to that grid:

* snapped chunky edges  -> the 8-bit feel
* flat triangular facets in 2-3 tones per surface -> the low-poly feel

Two body plans share one palette and costume:
  * FRONT  - for talking / presenting / celebrating
  * SIDE   - for running / jumping / travelling (facing right)

Poses are plain dicts, so the pose sheet and the video drive the exact
same renderer:

    draw_pixo_front(draw, cx, bottom, u, pose)
    draw_pixo_side (draw, cx, bottom, u, pose)

cx, bottom : screen position of the character's ground centre (pixels)
u          : size of one grid unit in pixels (chunkiness knob)
pose       : dict, see FRONT_POSES / SIDE_POSES below

Run `python make_sheets.py` to render the character + pose sheets.
"""
from __future__ import annotations

import math

# ---------------------------------------------------------------- palette
# Limited 16-colour palette: every colour in the film comes from here.
PAL = {
    "navy":      (27, 35, 64),      # ink / outline-dark
    "night":     (24, 28, 58),      # sky deep
    "sky1":      (38, 46, 92),
    "sky2":      (64, 74, 138),
    "sky3":      (112, 126, 184),
    "cream":     (255, 243, 214),
    "skin":      (247, 201, 139),
    "skin_sh":   (232, 172, 106),   # skin shadow facet
    "cap":       (242, 84, 74),     # coral hood
    "cap_sh":    (205, 56, 62),     # coral shadow facet
    "cap_in":    (255, 227, 179),   # inner ear
    "hair":      (255, 179, 71),    # amber fringe
    "hair_sh":   (240, 146, 32),
    "scarf":     (255, 201, 60),    # gold scarf
    "scarf_sh":  (235, 166, 36),
    "teal":      (31, 168, 160),    # tunic
    "teal_sh":   (22, 132, 128),
    "teal_lt":   (63, 199, 186),
    "cape":      (92, 71, 168),     # violet cape
    "cape_sh":   (62, 45, 122),
    "cape_lt":   (124, 99, 207),
    "brown":     (122, 74, 33),     # belt / boots
    "brown_sh":  (92, 53, 22),
    "gold":      (255, 201, 60),
    "gold_sh":   (224, 164, 32),
    "shorts":    (38, 52, 96),
    "shorts_sh": (28, 38, 74),
    "blade":     (220, 230, 242),
    "blade_sh":  (169, 188, 214),
    "white":     (255, 255, 255),
    "pink":      (255, 158, 158),
    "mouth":     (92, 44, 44),
    "tongue":    (255, 120, 140),
    "eye":       (24, 28, 48),
    "crystal":   (110, 231, 255),
    "crystal_sh": (52, 183, 224),
    "crystal_lt": (205, 248, 255),
    "coin":      (255, 209, 71),
    "coin_sh":   (230, 164, 32),
    "heart":     (255, 92, 122),
    "heart_sh":  (224, 62, 96),
    "star":      (255, 221, 92),
    "grass":     (74, 196, 110),
    "grass_sh":  (52, 158, 86),
    "dirt":      (150, 105, 63),
    "dirt_sh":   (116, 78, 45),
    "rock1":     (96, 110, 168),
    "rock2":     (72, 84, 138),
    "rock3":     (54, 64, 112),
    "hill1":     (52, 66, 124),
    "hill2":     (38, 50, 100),
}


# ---------------------------------------------------------------- helpers
class Grid:
    """Maps character-grid coords to screen pixels, with squash & stretch."""

    def __init__(self, cx, bottom, u, box_w, box_h, squash=1.0):
        self.cx, self.bottom, self.u = cx, bottom, u
        self.cw, self.ch = box_w, box_h
        self.squash = squash
        self.widen = 1.0 + (1.0 - squash) * 0.55

    def __call__(self, x, y):
        sx = self.cx + (x - self.cw / 2) * self.u * self.widen
        sy = self.bottom - (self.ch - y) * self.u * self.squash
        return (sx, sy)

    def poly(self, draw, pts, color):
        draw.polygon([self(x, y) for x, y in pts], fill=color)

    def rect(self, draw, x, y, w, h, color):
        x0, y0 = self(x, y)
        x1, y1 = self(x + w, y + h)
        draw.rectangle([x0, y0, x1, y1], fill=color)

    def limb(self, draw, a, b, width, color):
        """Thick blocky segment a->b (a limb segment, snapped at the ends)."""
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        n = math.hypot(dx, dy) or 1.0
        px, py = -dy / n * width / 2, dx / n * width / 2
        self.poly(draw, [(ax + px, ay + py), (ax - px, ay - py),
                         (bx - px, by - py), (bx + px, by + py)], color)


def _hand(draw, g: Grid, at, color=PAL["skin"], fist=False):
    x, y = at
    g.poly(draw, [(x - 1.1, y - 1), (x + 1.1, y - 1), (x + 1.3, y + 0.9),
                  (x, y + 1.4), (x - 1.3, y + 0.9)], color)
    if not fist:  # two finger nubs = readable open hand at tiny sizes
        g.rect(draw, x - 0.8, y - 1.9, 0.7, 1.1, color)
        g.rect(draw, x + 0.1, y - 1.9, 0.7, 1.1, color)


def _boot_front(draw, g: Grid, cx, top, h=3.4, flip=1):
    """Chunky front-facing boot pointing slightly outward."""
    x0, x1 = cx - 1.5, cx + 1.5
    toe = flip * 0.9
    g.poly(draw, [(x0, top), (x1, top), (x1 + toe * 0.4, top + h - 0.9),
                  (x1 + toe, top + h), (x0 - 0.4, top + h),
                  (x0 - toe * 0.3, top + h - 0.9)], PAL["brown"])
    g.poly(draw, [(cx, top), (x1, top), (x1 + toe * 0.4, top + h - 0.9),
                  (cx + toe * 0.5, top + h), (cx, top + h)], PAL["brown_sh"])
    g.rect(draw, x0 - 0.4, top + h - 0.9, (x1 - x0) + 0.8 + toe * 0.4, 0.9, PAL["brown_sh"])


def _eyes_front(draw, g: Grid, mode, look=(0, 0)):
    lx, ly = look
    if mode == "happy":      # ^^ closed happy arcs
        for cx in (6.4, 13.6):
            g.poly(draw, [(cx - 1.5, 13.6), (cx - 0.4, 12.2), (cx + 0.3, 12.0),
                          (cx + 1.5, 13.4), (cx + 1.4, 14.6), (cx + 0.2, 13.4),
                          (cx - 0.5, 13.6), (cx - 1.4, 14.8)], PAL["eye"])
        return
    if mode == "dizzy":      # X X  (two clean diagonal bars per eye)
        for cx in (6.4, 13.6):
            g.poly(draw, [(cx - 1.05, 12.1), (cx - 0.35, 12.0), (cx + 1.05, 14.5),
                          (cx + 0.35, 14.6)], PAL["eye"])
            g.poly(draw, [(cx + 1.05, 12.1), (cx + 0.35, 12.0), (cx - 1.05, 14.5),
                          (cx - 0.35, 14.6)], PAL["eye"])
        return
    if mode == "sleep":      # gentle closed curves
        for cx in (6.4, 13.6):
            g.poly(draw, [(cx - 1.5, 13.2), (cx + 1.5, 13.2), (cx + 1.2, 14.4),
                          (cx - 1.2, 14.4)], PAL["eye"])
        return
    # open / blink / look  (blink = thin line)
    for cx in (6.4, 13.6):
        if mode == "blink":
            g.rect(draw, cx - 1.3, 13.4, 2.6, 0.8, PAL["eye"])
        else:
            g.poly(draw, [(cx - 1.2, 11.8), (cx + 1.2, 11.8), (cx + 1.4, 14.2),
                          (cx + 0.7, 15.4), (cx - 0.7, 15.4), (cx - 1.4, 14.2)], PAL["eye"])
            g.rect(draw, cx - 0.75 + lx, 12.4 + ly, 0.85, 1.15, PAL["white"])
            g.rect(draw, cx + 0.35 + lx, 14.0 + ly, 0.55, 0.7, PAL["white"])


def _mouth_front(draw, g: Grid, mode):
    cx, cy = 10, 16.6
    if mode == "smile":
        g.poly(draw, [(cx - 1.7, cy - 0.4), (cx - 0.6, cy + 0.7), (cx + 0.6, cy + 0.7),
                      (cx + 1.7, cy - 0.4), (cx + 1.5, cy + 0.5), (cx, cy + 1.5),
                      (cx - 1.5, cy + 0.5)], PAL["mouth"])
    elif mode == "open":     # talking / wow
        g.poly(draw, [(cx - 1.3, cy - 0.8), (cx + 1.3, cy - 0.8), (cx + 1.0, cy + 1.5),
                      (cx - 1.0, cy + 1.5)], PAL["mouth"])
        g.poly(draw, [(cx - 0.8, cy + 0.7), (cx + 0.8, cy + 0.7), (cx + 0.6, cy + 1.5),
                      (cx - 0.6, cy + 1.5)], PAL["tongue"])
    elif mode == "grin":     # excited open grin: wide dark smile, teeth band on top
        g.poly(draw, [(cx - 2.3, cy - 0.9), (cx + 2.3, cy - 0.9), (cx + 1.6, cy + 1.3),
                      (cx - 1.6, cy + 1.3)], PAL["mouth"])
        g.poly(draw, [(cx - 2.3, cy - 0.9), (cx + 2.3, cy - 0.9), (cx + 2.0, cy - 0.05),
                      (cx - 2.0, cy - 0.05)], PAL["white"])
        g.poly(draw, [(cx - 1.3, cy + 0.75), (cx + 1.3, cy + 0.75), (cx + 1.5, cy + 1.3),
                      (cx - 1.5, cy + 1.3)], PAL["tongue"])
    elif mode == "wow":
        g.poly(draw, [(cx - 0.9, cy - 0.9), (cx + 0.9, cy - 0.9), (cx + 0.9, cy + 1.1),
                      (cx - 0.9, cy + 1.1)], PAL["mouth"])
    elif mode == "sad":
        g.poly(draw, [(cx - 1.6, cy + 0.9), (cx + 1.6, cy + 0.9), (cx + 0.8, cy + 0.1),
                      (cx - 0.8, cy + 0.1)], PAL["mouth"])
    elif mode == "flat":
        g.rect(draw, cx - 1.3, cy, 2.6, 0.7, PAL["mouth"])
    elif mode == "sleep":    # tiny o
        g.rect(draw, cx - 0.6, cy - 0.4, 1.2, 1.2, PAL["mouth"])


def _brows_front(draw, g: Grid, mode):
    if mode == "raised":
        g.rect(draw, 5.0, 10.2, 2.8, 0.8, PAL["hair_sh"])
        g.rect(draw, 12.2, 10.2, 2.8, 0.8, PAL["hair_sh"])
    elif mode == "flat":
        g.rect(draw, 5.0, 10.9, 2.8, 0.8, PAL["hair_sh"])
        g.rect(draw, 12.2, 10.9, 2.8, 0.8, PAL["hair_sh"])
    elif mode == "sad":      # inner ends up
        g.poly(draw, [(5.0, 11.4), (7.8, 10.4), (7.8, 11.3), (5.0, 12.2)], PAL["hair_sh"])
        g.poly(draw, [(15.0, 11.4), (12.2, 10.4), (12.2, 11.3), (15.0, 12.2)], PAL["hair_sh"])


def draw_sword(draw, g: Grid, hand, angle_deg, scale=1.0):
    """Pixel sword held at `hand` (grid coords). angle 0 = pointing up."""
    hx, hy = hand
    a = math.radians(angle_deg)
    ux, uy = math.sin(a), -math.cos(a)          # blade direction
    px, py = math.cos(a), math.sin(a)           # guard direction
    L = 10.5 * scale

    def pt(along, side):
        return (hx + ux * along + px * side, hy + uy * along + py * side)

    # handle + pommel (behind hand line)
    g.poly(draw, [pt(-2.4, -0.55), pt(-2.4, 0.55), pt(0, 0.55), pt(0, -0.55)], PAL["brown"])
    g.poly(draw, [pt(-3.2, -0.8), pt(-3.2, 0.8), pt(-2.4, 0.55), pt(-2.4, -0.55)], PAL["teal"])
    # guard
    g.poly(draw, [pt(0, -2.0), pt(0.9, -2.0), pt(0.9, 2.0), pt(0, 2.0)], PAL["gold"])
    # blade : two facets + bright edge
    g.poly(draw, [pt(0.9, -0.95), pt(L - 2.2, -0.8), pt(L, 0), pt(0.9, 0)], PAL["blade"])
    g.poly(draw, [pt(0.9, 0), pt(L, 0), pt(L - 2.2, 0.8), pt(0.9, 0.95)], PAL["blade_sh"])
    g.poly(draw, [pt(1.4, -0.35), pt(L - 2.8, -0.3), pt(L - 2.8, 0.05), pt(1.4, 0.05)], PAL["white"])


# ---------------------------------------------------------------- FRONT
# Arm targets are (elbow, hand) in grid coords. Shoulders: L(5.2,22) R(14.8,22)
FRONT_ARMS = {
    "down":   {"L": ((3.4, 25.2), (3.2, 28.4)), "R": ((16.6, 25.2), (16.8, 28.4))},
    "wave":   {"L": ((3.4, 25.2), (3.2, 28.4)), "R": ((17.2, 20.5), (18.6, 16.4))},
    "point":  {"L": ((3.6, 25.4), (4.6, 27.8)), "R": ((17.4, 22.2), (20.6, 22.0))},
    "think":  {"L": ((3.6, 25.4), (4.6, 27.8)), "R": ((17.0, 24.6), (11.9, 19.4))},
    "cheer":  {"L": ((2.8, 19.6), (1.6, 15.6)), "R": ((17.2, 19.6), (18.4, 15.6))},
    "sword":  {"L": ((3.2, 25.0), (5.2, 27.6)), "R": ((17.2, 24.4), (18.4, 26.2))},   # L hand on hip
    "jog_a":  {"L": ((3.8, 24.6), (5.6, 26.0)), "R": ((16.4, 24.6), (15.2, 27.2))},
    "jog_b":  {"L": ((3.8, 24.6), (4.8, 27.2)), "R": ((16.2, 24.6), (14.4, 26.0))},
    "present": {"L": ((3.4, 25.2), (3.2, 28.4)), "R": ((17.6, 23.6), (20.4, 22.2))},
    "tired":  {"L": ((3.6, 25.6), (4.4, 28.6)), "R": ((16.4, 25.6), (15.6, 28.6))},
}

FRONT_LEGS = {  # (hip, knee, foot_center_x, foot_top_y, boot_h)
    "stand": {"L": ((8.0, 29.5), (7.4, 31.4), 7.2, 31.6, 2.4),
              "R": ((12.0, 29.5), (12.6, 31.4), 12.8, 31.6, 2.4)},
    "jog_a": {"L": ((8.0, 29.5), (6.6, 30.6), 6.8, 30.4, 2.2),
              "R": ((12.0, 29.5), (13.4, 31.6), 13.2, 31.8, 2.2)},
    "jog_b": {"L": ((8.0, 29.5), (6.8, 31.6), 7.0, 31.8, 2.2),
              "R": ((12.0, 29.5), (13.2, 30.6), 13.4, 30.4, 2.2)},
    "jump":  {"L": ((8.0, 29.5), (6.2, 30.8), 6.0, 31.0, 2.2),
              "R": ((12.0, 29.5), (13.8, 30.8), 14.0, 31.0, 2.2)},
    "land":  {"L": ((8.0, 29.5), (5.8, 31.0), 5.6, 31.6, 2.4),
              "R": ((12.0, 29.5), (14.2, 31.0), 14.4, 31.6, 2.4)},
    "cheer": {"L": ((8.0, 29.5), (7.2, 31.4), 7.0, 31.6, 2.4),
              "R": ((12.0, 29.5), (12.8, 31.4), 13.0, 31.6, 2.4)},
}


def draw_pixo_front(draw, cx, bottom, u, pose=None):
    """Front-facing PIXO. pose keys:
    eyes, look, mouth, brows, arms, legs, sword_angle (deg, None=hidden),
    sword_side ('R' default), cape (sway -1..1), scarf (sway), squash.
    """
    p = {"eyes": "open", "look": (0, 0), "mouth": "smile", "brows": "raised",
         "arms": "down", "legs": "stand", "sword_angle": None, "sword_side": "R",
         "cape": 0.0, "scarf": 0.0, "squash": 1.0}
    if pose:
        p.update(pose)
    g = Grid(cx, bottom, u, 20, 34, p["squash"])
    sway = p["cape"]

    # --- cape (behind everything), wide low-poly flow, jagged hem
    hem = [(0.4, 31.2), (3.0, 29.6), (5.5, 33.2), (8.0, 30.8), (10.0, 33.6),
           (12.0, 30.8), (14.5, 33.2), (17.0, 29.6), (19.6, 31.2)]
    g.poly(draw, [(4.4, 17.2), (15.6, 17.2)] + [(x + sway * 1.6, y) for x, y in reversed(hem)], PAL["cape_sh"])
    g.poly(draw, [(4.4, 17.2), (10.0, 18.6), (5.5, 33.2), (3.0, 29.6), (0.4, 31.2)], PAL["cape"])
    g.poly(draw, [(15.6, 17.2), (10.0, 18.6), (14.5, 33.2), (17.0, 29.6), (19.6, 31.2)], PAL["cape_lt"])
    g.poly(draw, [(10.0, 18.6), (8.0, 30.8), (10.0, 33.6), (12.0, 30.8)], PAL["cape"])
    # cape neck clasp
    g.rect(draw, 8.4, 19.4, 3.2, 1.4, PAL["gold"])
    g.rect(draw, 9.4, 19.9, 1.2, 0.6, PAL["cap"])

    # --- legs + boots (behind tunic hem)
    legs = FRONT_LEGS[p["legs"]]
    for side, shade in (("L", PAL["skin_sh"]), ("R", PAL["skin"])):
        hip, knee, fx, fy, bh = legs[side]
        g.limb(draw, hip, knee, 2.3, shade)
        g.limb(draw, knee, (fx, fy + 0.6), 2.0, shade)
        _boot_front(draw, g, fx, fy, bh, flip=-1 if side == "L" else 1)
    # shorts
    g.poly(draw, [(5.6, 27.6), (14.4, 27.6), (14.0, 30.2), (11.2, 30.2),
                  (10.0, 28.8), (8.8, 30.2), (6.0, 30.2)], PAL["shorts"])
    g.poly(draw, [(10.0, 27.6), (14.4, 27.6), (14.0, 30.2), (11.2, 30.2), (10.0, 28.8)], PAL["shorts_sh"])

    # --- arms behind torso? No: sleeves in front of cape, hands over torso edge.
    arms = FRONT_ARMS[p["arms"]]
    shoulders = {"L": (5.2, 22.0), "R": (14.8, 22.0)}
    for side in ("R", "L"):  # far-side first
        elbow, hand = arms[side]
        sh = shoulders[side]
        skin = PAL["skin_sh"] if side == "L" else PAL["skin"]
        g.limb(draw, sh, elbow, 2.5, PAL["teal_sh"] if side == "L" else PAL["teal"])
        g.limb(draw, elbow, hand, 2.0, skin)
        fist = (side == "R" and p["sword_angle"] is not None)
        _hand(draw, g, hand, skin, fist=fist)

    # --- torso / tunic with facets
    g.poly(draw, [(5.2, 21.0), (14.8, 21.0), (15.8, 28.6), (4.2, 28.6)], PAL["teal"])
    g.poly(draw, [(10.0, 21.0), (14.8, 21.0), (15.8, 28.6), (10.0, 28.6)], PAL["teal_sh"])
    g.poly(draw, [(7.0, 21.4), (10.0, 24.0), (8.2, 28.4), (5.4, 28.4)], PAL["teal_lt"])
    # cream collar V
    g.poly(draw, [(8.0, 21.0), (12.0, 21.0), (10.0, 23.2)], PAL["cream"])
    # cartridge emblem on chest (his brand mark)
    g.rect(draw, 8.5, 23.4, 3.0, 2.6, PAL["gold"])
    g.rect(draw, 9.1, 24.0, 1.8, 1.4, PAL["cream"])
    g.rect(draw, 9.5, 24.4, 1.0, 0.6, PAL["cap"])
    # belt
    g.rect(draw, 4.4, 27.0, 11.2, 1.7, PAL["brown"])
    g.rect(draw, 4.4, 27.0, 11.2, 0.55, PAL["brown_sh"])
    g.rect(draw, 8.9, 27.2, 2.2, 1.3, PAL["gold"])
    g.rect(draw, 9.4, 27.55, 1.2, 0.6, PAL["brown_sh"])
    # side pouch
    g.rect(draw, 4.0, 24.8, 2.2, 2.6, PAL["brown"])
    g.rect(draw, 4.0, 24.8, 2.2, 0.9, PAL["brown_sh"])

    # --- head
    # ears first (behind head top edge)
    for sgn, cx0 in ((-1, 5.4), (1, 14.6)):
        g.poly(draw, [(cx0 - 3.0 * sgn * sgn, 7.2), (cx0 - 1.6 * sgn, 0.6),
                      (cx0 + 2.6 * sgn, 6.4)], PAL["cap"])
        g.poly(draw, [(cx0 - 1.2 * sgn, 0.6), (cx0 + 2.6 * sgn, 6.4), (cx0 + 0.4, 6.8)], PAL["cap_sh"])
        g.poly(draw, [(cx0 - 1.0 * sgn, 5.2), (cx0 - 0.7 * sgn, 3.1), (cx0 + 0.9 * sgn, 5.0)], PAL["cap_in"])
    # face block (octagon-ish, chunky)
    g.poly(draw, [(3.2, 6.2), (16.8, 6.2), (18.0, 9.5), (17.6, 15.5), (15.2, 19.0),
                  (4.8, 19.0), (2.4, 15.5), (2.0, 9.5)], PAL["skin"])
    g.poly(draw, [(10.0, 6.2), (16.8, 6.2), (18.0, 9.5), (17.6, 15.5), (15.2, 19.0), (10.0, 19.0)], PAL["skin_sh"])
    # jaw facet
    g.poly(draw, [(8.2, 19.0), (11.8, 19.0), (11.0, 17.9), (9.0, 17.9)], PAL["skin_sh"])
    # amber fringe triangles
    fringe = [(3.6, 6.2, 6.8, 6.2, 5.2, 9.4), (6.8, 6.2, 10.0, 6.2, 8.4, 10.2),
              (10.0, 6.2, 13.2, 6.2, 11.6, 9.4), (13.2, 6.2, 16.4, 6.2, 14.8, 9.6)]
    for i, (ax, ay, bx, by, cx2, cy2) in enumerate(fringe):
        g.poly(draw, [(ax, ay), (bx, by), (cx2, cy2)], PAL["hair"] if i % 2 == 0 else PAL["hair_sh"])
    # hood rim band over fringe
    g.poly(draw, [(3.2, 6.2), (16.8, 6.2), (16.6, 7.8), (3.4, 7.8)], PAL["cap"])
    g.poly(draw, [(10.0, 6.2), (16.8, 6.2), (16.6, 7.8), (10.0, 7.8)], PAL["cap_sh"])
    g.rect(draw, 9.3, 6.6, 1.4, 1.0, PAL["gold"])  # hood badge pixel

    _brows_front(draw, g, p["brows"])
    _eyes_front(draw, g, p["eyes"], p["look"])
    g.rect(draw, 9.65, 14.9, 0.7, 0.9, PAL["skin_sh"])          # nose pixel
    _mouth_front(draw, g, p["mouth"])
    # blush
    for bx in (3.4, 14.8):
        g.rect(draw, bx, 15.2, 1.8, 0.8, PAL["pink"])
        g.rect(draw, bx + 0.4, 15.95, 1.0, 0.6, PAL["pink"])

    # --- scarf: band + flying tail (right side)
    g.poly(draw, [(4.6, 18.6), (15.4, 18.6), (15.0, 21.2), (5.0, 21.2)], PAL["scarf"])
    g.poly(draw, [(10.0, 18.6), (15.4, 18.6), (15.0, 21.2), (10.0, 21.2)], PAL["scarf_sh"])
    g.rect(draw, 8.9, 19.3, 2.2, 1.5, PAL["scarf_sh"])
    sw = p["scarf"]
    g.poly(draw, [(14.6, 20.0), (16.9, 21.0 + sw), (16.6, 24.8 + sw * 1.6), (15.2, 23.4)], PAL["scarf"])
    g.poly(draw, [(15.2, 23.4), (16.6, 24.8 + sw * 1.6), (15.8, 26.4 + sw * 1.6), (14.8, 24.8)], PAL["scarf_sh"])
    # think pose: fist rests ON the chin — redraw forearm/hand over head+scarf
    if p["arms"] == "think":
        elbow, hand = arms["R"]
        g.limb(draw, elbow, hand, 2.0, PAL["skin"])
        _hand(draw, g, hand, PAL["skin"], fist=True)

    # --- sword (front-most)
    if p["sword_angle"] is not None:
        hand = arms[p["sword_side"]][1]
        draw_sword(draw, g, hand, p["sword_angle"])
    return g


# ---------------------------------------------------------------- SIDE
# Run cycle: (hip->knee->foot) joint chains, hip at (11, 29.5).
# feet targets are boot centres; boots point in travel direction.
SIDE_RUN = {
    # phase: (front leg (knee, foot), back leg (knee, foot))
    0: (((15.5, 31.0), (18.5, 33.2)), ((8.5, 31.6), (6.0, 33.4))),    # contact stride
    1: (((14.6, 31.2), (16.8, 33.5)), ((10.4, 30.2), (12.2, 30.4))),  # passing: front plants, back swings
    2: (((15.0, 29.8), (17.5, 30.4)), ((8.0, 30.4), (7.5, 31.8))),    # air extension
    3: (((12.8, 31.0), (12.6, 33.7)), ((12.6, 29.6), (15.8, 30.6))),  # opposite passing: front plants
}
SIDE_POSES_STATIC = {
    "stand": (((12.8, 31.6), (12.6, 33.4)), ((9.6, 31.6), (9.4, 33.4))),
    "jump":  (((14.5, 30.6), (13.8, 32.0)), ((8.8, 30.8), (9.6, 32.2))),
    "land":  (((14.8, 31.2), (15.2, 33.4)), ((8.2, 31.2), (7.6, 33.4))),
    "point": (((12.8, 31.6), (12.6, 33.4)), ((9.6, 31.6), (9.4, 33.4))),
}


def _boot_side(draw, g: Grid, foot, toe=(1, 0.25), dark=False):
    fx, fy = foot
    brown = PAL["brown_sh"] if dark else PAL["brown"]
    tx, ty = toe
    g.poly(draw, [(fx - 1.2, fy - 1.4), (fx + 1.0, fy - 1.4),
                  (fx + 1.0 + tx * 2.1, fy + ty * 2.1), (fx + 1.0 + tx * 2.1, fy + 1.0),
                  (fx - 1.2, fy + 0.9)], brown)


def draw_pixo_side(draw, cx, bottom, u, pose=None):
    """Side-facing PIXO (runs to the right). pose keys:
    legs: 'run0'..'run3' | 'stand' | 'jump' | 'land' | 'point'
    lean (0..2), cape_wave (0/1), scarf_wave (0/1), eyes, mouth,
    arm: 'swing' (auto from run phase) | 'point' | 'sword' | 'down'
    sword_back: bool (sword sheathed on back, blade up-back)
    squash.
    """
    p = {"legs": "stand", "lean": 0.0, "cape_wave": 0, "scarf_wave": 0,
         "eyes": "open", "mouth": "smile", "arm": "swing",
         "sword_back": True, "squash": 1.0, "look": (0, 0)}
    if pose:
        p.update(pose)
    g = Grid(cx, bottom, u, 22, 34, p["squash"])
    ln = p["lean"]
    hip = (11.0, 29.5)
    if p["legs"].startswith("run"):
        phase = int(p["legs"][3:])
        (fk, ff), (bk, bf) = SIDE_RUN[phase]
    else:
        (fk, ff), (bk, bf) = SIDE_POSES_STATIC[p["legs"]]
        phase = None
    cw = p["cape_wave"]
    sw = p["scarf_wave"]

    # --- cape trailing behind (left), compact two-frame flap, hem above feet
    g.poly(draw, [(9.5 + ln, 18.0), (12.5 + ln, 19.2), (10.2, 27.5),
                  (7.4, 30.4 + cw * 1.2), (4.6, 28.8 + cw * 1.8), (5.8, 23.8 + cw * 1.0)], PAL["cape_sh"])
    g.poly(draw, [(10.2 + ln, 18.6), (7.4, 30.4 + cw * 1.2), (8.8, 24.2)], PAL["cape"])
    g.poly(draw, [(10.2 + ln, 18.6), (5.8, 23.8 + cw * 1.0), (4.6, 28.8 + cw * 1.8),
                  (7.4, 30.4 + cw * 1.2)], PAL["cape_lt"])

    # --- back leg (dark) then front leg
    for knee, foot, dark, main in ((bk, bf, True, False), (fk, ff, False, True)):
        skin = PAL["skin_sh"] if dark else PAL["skin"]
        g.limb(draw, hip, knee, 2.7, PAL["shorts_sh"] if dark else PAL["shorts"])
        g.limb(draw, knee, foot, 2.2, skin)
        toe = (1, 0.5) if foot[1] > 32.6 else (1, -0.15)
        _boot_side(draw, g, foot, toe, dark)

    # --- back arm (dark, swings opposite to front leg)
    if p["arm"] == "swing" and phase is not None:
        elb_b = (9.5 + ln, 25.0 + (1 if phase in (0, 2) else -1))
        hand_b = (8.0 + ln + (1 if phase in (0, 2) else -1.5), 27.0)
        arm_f = (((13.5 + ln, 25.0 + (-1 if phase in (0, 2) else 1)),
                  (14.5 + ln + (-1 if phase in (0, 2) else 1.5), 27.0))) if phase is not None else None
    else:
        elb_b, hand_b = (9.5 + ln, 25.2), (9.8 + ln, 28.0)
        arm_f = ((13.0 + ln, 25.2), (13.4 + ln, 28.0))
    g.limb(draw, (10.0 + ln, 22.0), elb_b, 2.2, PAL["teal_sh"])
    g.limb(draw, elb_b, hand_b, 1.8, PAL["skin_sh"])

    # --- sword on back (behind torso, blade up-back beside the head)
    if p["sword_back"]:
        draw_sword(draw, g, (8.2 + ln, 24.2), -24, scale=0.72)

    # --- cartridge backpack on the back (sticks out behind the torso line)
    g.poly(draw, [(5.9 + ln, 20.8), (9.6 + ln, 21.3), (9.4 + ln, 28.0), (5.8 + ln, 27.2)], PAL["gold"])
    g.poly(draw, [(6.5 + ln, 22.0), (9.0 + ln, 22.4), (8.9 + ln, 26.8), (6.4 + ln, 26.2)], PAL["cream"])
    g.rect(draw, 6.9 + ln, 23.0, 1.6, 1.5, PAL["cap"])

    # --- torso leaning into motion
    g.poly(draw, [(8.6 + ln, 20.5), (13.8 + ln, 21.2), (13.4, 28.8), (8.2, 28.2)], PAL["teal"])
    g.poly(draw, [(11.2 + ln, 20.9), (13.8 + ln, 21.2), (13.4, 28.8), (11.2, 28.5)], PAL["teal_sh"])
    g.poly(draw, [(9.4 + ln, 21.2), (11.0 + ln, 24.0), (9.6, 28.2), (8.6, 28.2)], PAL["teal_lt"])
    g.rect(draw, 8.4, 27.2, 5.0, 1.6, PAL["brown"])
    g.rect(draw, 10.2, 27.5, 1.8, 1.0, PAL["gold"])
    # shorts block over hips
    g.poly(draw, [(8.2, 27.8), (13.4, 28.2), (13.2, 30.6), (8.4, 30.2)], PAL["shorts"])

    # --- front arm
    if p["arm"] == "point":
        elb_f, hand_f = (15.5 + ln, 22.2), (19.2 + ln, 22.0)
    elif p["arm"] == "sword":
        elb_f, hand_f = (14.8 + ln, 24.6), (17.0 + ln, 22.6)
    elif arm_f:
        elb_f, hand_f = arm_f
    else:
        elb_f, hand_f = (13.0 + ln, 25.2), (13.4 + ln, 28.0)
    g.limb(draw, (12.6 + ln, 22.2), elb_f, 2.4, PAL["teal"])
    g.limb(draw, elb_f, hand_f, 1.9, PAL["skin"])
    _hand(draw, g, hand_f, PAL["skin"], fist=(p["arm"] == "sword"))
    if p["arm"] == "sword":
        draw_sword(draw, g, hand_f, 55, scale=0.95)

    # --- head in profile: short wide chibi head, hood ear, amber hair back
    hx = ln  # head shifts with lean
    # hood ear (fox-ear cap), shorter than before
    g.poly(draw, [(8.6 + hx, 7.6), (11.2 + hx, 1.8), (13.8 + hx, 7.2)], PAL["cap"])
    g.poly(draw, [(11.2 + hx, 1.8), (13.8 + hx, 7.2), (12.4 + hx, 7.9)], PAL["cap_sh"])
    g.poly(draw, [(10.4 + hx, 6.2), (11.3 + hx, 3.6), (12.6 + hx, 6.0)], PAL["cap_in"])
    # skull / face profile (wider, less tall)
    g.poly(draw, [(7.6 + hx, 7.4), (15.8 + hx, 7.2), (17.4 + hx, 10.8), (17.0 + hx, 14.8),
                  (15.6 + hx, 17.6), (11.2 + hx, 18.8), (8.2 + hx, 17.6), (7.2 + hx, 12.4)], PAL["skin"])
    # hair mass at back + fringe facet (face keeps a wide skin area on the right)
    g.poly(draw, [(7.6 + hx, 7.4), (11.0 + hx, 7.2), (10.4 + hx, 13.6), (9.2 + hx, 16.6),
                  (8.2 + hx, 17.6), (7.2 + hx, 12.4)], PAL["hair"])
    g.poly(draw, [(11.0 + hx, 7.2), (13.2 + hx, 7.3), (12.2 + hx, 10.2), (10.4 + hx, 13.6)], PAL["hair_sh"])
    # hood rim
    g.poly(draw, [(7.6 + hx, 7.4), (15.8 + hx, 7.2), (16.2 + hx, 8.8), (7.8 + hx, 9.0)], PAL["cap"])
    g.rect(draw, 11.4 + hx, 7.5, 1.3, 1.0, PAL["gold"])
    # eye (one, big) / closed variants
    ex, ey = 14.6 + hx, 12.2
    if p["eyes"] == "happy":
        g.poly(draw, [(ex - 1.4, ey + 0.6), (ex - 0.2, ey - 1.0), (ex + 1.2, ey + 0.4),
                      (ex + 1.1, ey + 1.4), (ex - 0.2, ey + 0.4), (ex - 1.3, ey + 1.7)], PAL["eye"])
    elif p["eyes"] in ("blink", "sleep"):
        g.rect(draw, ex - 1.3, ey + 0.4, 2.6, 0.8, PAL["eye"])
    else:
        g.poly(draw, [(ex - 1.2, ey - 1.6), (ex + 1.2, ey - 1.6), (ex + 1.4, ey + 1.2),
                      (ex + 0.6, ey + 2.4), (ex - 0.7, ey + 2.4), (ex - 1.4, ey + 1.2)], PAL["eye"])
        g.rect(draw, ex - 0.7, ey - 1.1, 0.85, 1.15, PAL["white"])
        g.rect(draw, ex + 0.35, ey + 0.6, 0.55, 0.7, PAL["white"])
    g.rect(draw, ex - 1.2, ey - 2.7, 2.6, 0.75, PAL["hair_sh"])     # brow
    g.rect(draw, ex - 1.0, ey + 3.2, 1.7, 0.8, PAL["pink"])          # blush
    # nose + mouth at profile edge (kept inside the jaw slope)
    g.rect(draw, 16.3 + hx, ey + 1.9, 0.7, 0.9, PAL["skin_sh"])
    if p["mouth"] == "open":
        g.poly(draw, [(15.2 + hx, 15.9), (16.4 + hx, 16.1), (16.1 + hx, 17.7), (15.3 + hx, 17.5)], PAL["mouth"])
        g.poly(draw, [(15.5 + hx, 17.0), (16.1 + hx, 17.1), (16.0 + hx, 17.6), (15.6 + hx, 17.5)], PAL["tongue"])
    elif p["mouth"] == "grin":
        g.rect(draw, 14.8 + hx, 15.6, 0.95, 1.2, PAL["white"])
        g.rect(draw, 14.8 + hx, 15.6, 0.95, 0.4, PAL["mouth"])
    else:  # smile tick
        g.poly(draw, [(14.9 + hx, 15.9), (16.0 + hx, 16.2), (15.9 + hx, 17.0), (15.0 + hx, 16.8)], PAL["mouth"])

    # --- scarf band + drooping trailing tail (streams behind when running)
    g.poly(draw, [(8.8 + hx, 17.8), (15.0 + hx, 17.6), (14.6 + hx, 20.0), (9.2 + hx, 20.2)], PAL["scarf"])
    g.poly(draw, [(11.8 + hx, 17.7), (15.0 + hx, 17.6), (14.6 + hx, 20.0), (11.6 + hx, 20.1)], PAL["scarf_sh"])
    t = float(sw)  # 0 = drooping tail, 1 = fluttering up
    g.poly(draw, [(9.4 + hx, 19.2), (5.8, 21.0 - t * 1.2), (5.4, 22.6 - t * 1.2), (8.9 + hx, 21.0)], PAL["scarf"])
    g.poly(draw, [(5.8, 21.0 - t * 1.2), (3.9, 23.4 - t * 2.6), (5.4, 22.6 - t * 1.2)], PAL["scarf_sh"])
    g.rect(draw, 10.8 + hx, 18.6, 1.8, 1.4, PAL["scarf_sh"])
    return g


# ------------------------------------------------------------------ FX bits
def draw_coin(draw, cx, cy, r, flip=1.0):
    """Pixel coin (ellipse squashed by flip for spin effect)."""
    w = max(1, int(r * abs(flip)))
    draw.ellipse([cx - w, cy - r, cx + w, cy + r], fill=PAL["coin"], outline=PAL["coin_sh"], width=max(1, r // 4))
    if abs(flip) > 0.45:
        draw.rectangle([cx - w // 3, cy - r // 2, cx + w // 3, cy + r // 2], fill=PAL["coin_sh"])


def draw_sparkle(draw, cx, cy, r, color=PAL["star"]):
    """4-point pixel sparkle."""
    pts = [(cx, cy - r), (cx + r * 0.32, cy - r * 0.32), (cx + r, cy),
           (cx + r * 0.32, cy + r * 0.32), (cx, cy + r), (cx - r * 0.32, cy + r * 0.32),
           (cx - r, cy), (cx - r * 0.32, cy - r * 0.32)]
    draw.polygon(pts, fill=color)


def draw_heart(draw, cx, cy, s):
    """Chunky pixel heart, s = half-width."""
    u = s / 3.0
    rows = [(0.7, -2.2), (1.8, -2.2)]
    draw.polygon([(cx - 3 * u, cy - 1.2 * u), (cx - 3 * u, cy - 2.6 * u),
                  (cx - 1.6 * u, cy - 3.2 * u), (cx, cy - 1.8 * u),
                  (cx + 1.6 * u, cy - 3.2 * u), (cx + 3 * u, cy - 2.6 * u),
                  (cx + 3 * u, cy - 1.2 * u), (cx, cy + 3 * u)], fill=PAL["heart"])
    draw.polygon([(cx, cy - 1.8 * u), (cx + 1.6 * u, cy - 3.2 * u),
                  (cx + 3 * u, cy - 2.6 * u), (cx + 3 * u, cy - 1.2 * u),
                  (cx, cy + 3 * u)], fill=PAL["heart_sh"])
    draw.rectangle([cx - 2.2 * u, cy - 2.2 * u, cx - 1.4 * u, cy - 1.4 * u], fill=PAL["white"])


def draw_crystal(draw, cx, cy, w, h):
    """Faceted low-poly save-point crystal."""
    top = (cx, cy - h / 2)
    mid_ty = cy - h * 0.18
    draw.polygon([(cx - w / 2, cy + h / 2), (cx - w * 0.18, mid_ty), top,
                  (cx + w * 0.18, mid_ty), (cx + w / 2, cy + h / 2)], PAL["crystal_sh"])
    draw.polygon([(cx, cy - h / 2), (cx + w * 0.18, mid_ty), (cx, cy + h * 0.1),
                  (cx - w * 0.18, mid_ty)], PAL["crystal_lt"])
    draw.polygon([(cx - w * 0.18, mid_ty), (cx, cy + h * 0.1), (cx, cy + h / 2),
                  (cx - w / 2, cy + h / 2)], PAL["crystal"])
    draw_line = draw.line
    draw_line([(cx, cy - h / 2), (cx, cy + h / 2)], fill=PAL["crystal_sh"], width=max(1, w // 18))
