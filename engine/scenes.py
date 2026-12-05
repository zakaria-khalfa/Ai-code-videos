"""The shots. Each one draws a moment of the film from code."""
from __future__ import annotations

import math

from .core import (Canvas, arc_points, bezier, clamp, ease_in, ease_io, ease_out,
                   lerp, mix, pop, remap, rounded_path, smooth)
from .look import PAL, action_line, arrow, kicker, tag
from .parts import (bogie, brake_shoe, cross, current, engine_block, gauge,
                    generator, loco_side, rail, railhead_front, sleepers, spring,
                    wagon_side, wheel, wheelset_front)

W, H = 1080, 1920


def _fade(st, t_in=0.0, dur=0.35, t_out=None):
    a = smooth((st - t_in) / dur) if dur > 0 else 1.0
    if t_out is not None:
        a *= 1 - smooth((st - t_out) / 0.3)
    return clamp(a)


# ---------------------------------------------------------------- shot 1

def engine_wheels(c: Canvas, k):
    st, dur = k.st, k.dur
    v = 185.0
    r = 102.0
    ang = st * v / r
    z = 1.09 - 0.09 * smooth(st / dur)

    with c.camera(zoom=z, focus=(540, 900)):
        rail_y = 1165
        sleepers(c, rail_y + 17, -60, 1140, phase=st * v, spacing=54, alpha=1.0)
        rail(c, rail_y, -60, 1140)
        loco_side(c, (20, 560, 1060, 900), wheel_angle=ang, alpha=1.0,
                  accent=PAL["accent"], r=r)
        # the engine, cut open
        t_eng = k.line("v01").start + 0.10
        a_eng = _fade(st, t_eng, 0.45)
        if a_eng > 0:
            c.rrect((170, 580, 630, 885), r=10, fill="#0D171E", alpha=0.95 * a_eng)
            engine_block(c, (186, 596, 614, 872), alpha=a_eng, phase=st * 3.2)
            c.rrect((170, 580, 630, 885), r=10, outline=PAL["accent"], width=2.4,
                    alpha=0.6 * a_eng)
        # the link that isn't there
        t_x = k.word("v01", "never") + 0.12
        a_x = pop(st, t_x, 0.3)
        if a_x > 0:
            cut = clamp((st - t_x) / 0.45)
            c.line([(400, 885), (400, 918 + cut * 8)], width=11,
                   color="#46596A", alpha=a_x, dash=13, gap=9)
            c.glow((400, 952), 78 * a_x, PAL["warn"], 0.32 * a_x)
            cross(c, (400, 952), 29 * a_x, PAL["warn"], alpha=a_x, width=9)
        # labels
        a_l = _fade(st, t_eng + 0.25, 0.4)
        if a_l > 0:
            tag(c, "ENGINE", (150, 546), color=PAL["ink"], alpha=a_l, size=23)
            action_line(c, [(205, 552), (250, 580)], PAL["accent"], 0.8 * a_l, 2.4, 7)
        a_l2 = _fade(st, k.word("v01", "wheels") + 0.05, 0.4)
        if a_l2 > 0:
            tag(c, "WHEELS", (676, 1248), color=PAL["ink"], alpha=a_l2, size=23)
            action_line(c, [(742, 1238), (884, 1140)], PAL["accent2"], 0.8 * a_l2, 2.4, 7)
        # something else does: the long way round
        t_loop = k.word("v01", "something") - 0.2
        a_loop = _fade(st, t_loop, 0.5)
        if a_loop > 0:
            path = rounded_path([(480, 585), (480, 455), (930, 430), (990, 760),
                                 (992, 1040)], radius=52)
            prog = ease_io((st - t_loop) / 1.0)
            cut = max(2, int(len(path) * clamp(prog)))
            current(c, path[:cut], st, alpha=a_loop, accent=PAL["accent2"],
                    speed=0.5, count=6, size=6.0, width=4.2)
            if prog >= 0.98:
                c.glow((992, 1040), 96, PAL["accent2"], 0.5)


# ---------------------------------------------------------------- shot 2

def engine_generator(c: Canvas, k):
    st, dur = k.st, k.dur
    t_start = k.line("v02").start
    t_gen = k.word("v02", "generator")
    t_elec = k.word("v02", "electricity")
    z = 1.06 + 0.09 * smooth(st / dur)
    spin = max(0.0, (st - (t_gen - 0.9))) * 7.0
    power = clamp((st - (t_gen - 0.25)) / 1.5)
    gx, gy, gr = 780, 855, 175

    with c.camera(zoom=z, focus=(540, 850)):
        # still inside the locomotive: its body outline frames the machinery
        for x0, y0, x1, y1 in ((30, 470, 1050, 470), (30, 1250, 1050, 1250),
                               (30, 470, 30, 1250), (1050, 470, 1050, 1250)):
            c.line([(x0, y0), (x1, y1)], width=2, color="#3C5261", alpha=0.55,
                   dash=14, gap=12)
        tag(c, "INSIDE THE LOCOMOTIVE", (54, 502), color=PAL["dim"], alpha=0.75,
            size=17)
        # bench shadow
        c.gradient_band((60, 1010, 1060, 1090), "#182430", "#0B1117", alpha=0.9)
        # the diesel
        c.rrect((100, 700, 460, 1010), r=14, fill="#182530", outline="#4A5E6D",
                width=2.4, alpha=0.95)
        engine_block(c, (118, 718, 442, 992), phase=st * 5.2)
        # output shaft + coupling
        c.line([(460, 855), (592, 855)], width=18, color="#33424E")
        c.line([(460, 855), (592, 855)], width=18, color="#61798C", alpha=0.45)
        for i in range(5):
            a2 = st * 7 + i
            c.line([(474 + i * 26, 855 - math.sin(a2) * 7),
                    (474 + i * 26, 855 + math.sin(a2) * 7)], width=5,
                   color="#93A7B6", alpha=0.8)
        c.circle((596, 855), 30, fill="#22303B", outline="#7E93A3", width=4)
        # the generator
        generator(c, (gx, gy), gr, spin=spin, power=power)
        c.glow((gx, gy), 360, PAL["accent2"], 0.10 + 0.22 * power)
        # cables out of the machine
        a_cab = _fade(st, t_elec - 0.25, 0.5)
        if a_cab > 0:
            path = rounded_path([(gx + gr * 0.86, gy + gr * 0.4), (1000, 1090),
                                 (1000, 1290)], radius=44)
            prog = ease_io((st - (t_elec - 0.25)) / 0.7)
            cut = max(2, int(len(path) * clamp(prog)))
            current(c, path[:cut], st, alpha=a_cab, accent=PAL["accent2"],
                    speed=0.6, count=5, size=6.5, width=6.0)
        # rotation arrow
        if power > 0.04:
            a1 = math.radians(-150 - st * 30)
            p0 = (gx + math.cos(a1) * (gr + 46), gy + math.sin(a1) * (gr + 46))
            p1 = (gx + math.cos(a1 + 1.5) * (gr + 46),
                  gy + math.sin(a1 + 1.5) * (gr + 46))
            arrow(c, p0, p1, PAL["accent2"], 3, 0.55 * power, 13,
                  curve=(gx + math.cos(a1 + 0.75) * (gr + 70),
                         gy + math.sin(a1 + 0.75) * (gr + 70)))
        # labels
        tag(c, "DIESEL ENGINE", (100, 672), color=PAL["ink"],
            alpha=_fade(st, t_start + 0.1, 0.4), size=22)
        a2 = _fade(st, t_gen - 0.1, 0.4)
        if a2 > 0:
            tag(c, "GENERATOR", (gx, 640), color=PAL["ink"], alpha=a2, size=22,
                align="center")
            c.line([(gx, 650), (gx, 640 + gr * 0.9)], width=2,
                   color=PAL["accent2"], alpha=0.35 * a2, dash=7, gap=7)
        tag(c, "ELECTRICITY", (872, 1332), color=PAL["accent2"],
            alpha=_fade(st, t_elec, 0.4), size=22)


# ---------------------------------------------------------------- shot 3

def bogie_motors(c: Canvas, k):
    st, dur = k.st, k.dur
    v = 300.0
    rail_y = 1170
    r = 210.0
    cy = rail_y - r
    ang = st * v / r
    t_bog = k.word("v03", "bogies")
    t_trac = k.word("v04", "traction")
    t_gears = k.word("v04", "gears")
    z = 1.0 + 0.08 * smooth((st - t_trac + 0.4) / 4.0)
    foc = (540, lerp(880, 900, smooth((st - t_trac) / 3.0)))

    with c.camera(zoom=z, focus=foc):
        sleepers(c, rail_y + 16, -80, 1160, phase=st * v, spacing=64, alpha=0.9)
        rail(c, rail_y, -80, 1160)
        cx = 540
        wx = (cx - 300, cx + 300)
        # underframe: where the bogie hangs from
        a_uf = _fade(st, 0.15, 0.5)
        c.poly([(-40, 440), (1120, 440), (1120, 552), (-40, 552)], fill="#1B2731",
               alpha=a_uf)
        c.line([(-40, 552), (1120, 552)], width=4, color="#4A5E6D", alpha=a_uf)
        for i in range(16):
            c.circle((60 + i * 66, 500), 5, fill="#33424E", alpha=a_uf)
        tag(c, "LOCOMOTIVE BODY", (60, 424), color=PAL["dim"],
            alpha=_fade(st, 0.5, 0.4) * 0.9, size=19)
        # bolster + secondary springs
        c.rrect((cx - 120, 552, cx + 120, 640), r=10, fill="#33424E",
                outline="#5C7183", width=2, alpha=a_uf)
        for sx in (cx - 150, cx + 150):
            for i in range(5):
                c.line([(sx - 34, 560 + i * 16), (sx + 34, 560 + i * 16)],
                       width=5, color="#5C7183", alpha=a_uf)
        # bogie side frame
        c.poly([(150, 648), (930, 648), (930, 706), (150, 706)],
               fill="#3B4C5A", alpha=a_uf)
        c.line([(150, 650), (930, 650)], width=3, color="#7E93A3", alpha=0.8 * a_uf)
        for x in wx:
            c.rrect((x - 62, 706, x + 62, 792), r=10, fill="#2B3946",
                    outline="#4A5E6D", width=1.8, alpha=a_uf)
            for i in range(4):
                c.line([(x - 44, 716 + i * 20), (x + 44, 716 + i * 20)],
                       width=4, color="#61798C", alpha=0.85 * a_uf)
        # wheels + axle
        for x in wx:
            wheel(c, x, cy, r, angle=ang, alpha=1.0)
        c.line([wx[0], wx[1]], width=0) if False else None
        c.line([(wx[0], cy), (wx[1], cy)], width=34, color="#1A242D")
        c.line([(wx[0], cy), (wx[1], cy)], width=12, color="#5C7183", alpha=0.55)
        # axle gear on the axle
        a_g = _fade(st, t_gears - 0.45, 0.45)
        gc, gr = (cx, cy), 112
        if a_g > 0:
            gspin = ang * 0.55
            c.circle(gc, gr, fill="#101A22", outline="#7E93A3", width=6, alpha=a_g)
            for i in range(24):
                a2 = gspin + i * 2 * math.pi / 24
                c.line([(gc[0] + math.cos(a2) * gr * 0.97,
                         gc[1] + math.sin(a2) * gr * 0.97),
                        (gc[0] + math.cos(a2) * gr * 1.13,
                         gc[1] + math.sin(a2) * gr * 1.13)],
                       width=7, color=PAL["accent"], alpha=0.9 * a_g)
            c.circle(gc, gr * 0.3, fill="#22303B", outline="#7E93A3", width=4,
                     alpha=a_g)
        # traction motor slung in front of the axle
        a_m = _fade(st, t_trac - 0.6, 0.45)
        if a_m > 0:
            c.rrect((455, 664, 625, 806), r=46, fill="#22303B",
                    outline=PAL["accent"], width=3, alpha=a_m)
            c.circle((540, 735), 36, outline="#4E6474", width=3, alpha=a_m)
            c.circle((540, 735), 12, fill=PAL["accent"], alpha=a_m)
            for i in range(6):
                c.line([(470 + i * 26, 668), (470 + i * 26, 682)], width=3,
                       color="#4E6474", alpha=0.8 * a_m)
        # pinion at the motor's output, meshing the axle gear
        if a_g > 0:
            pin = (cx, 840)
            c.circle(pin, 34, fill="#2B3946", outline="#93A7B6", width=4,
                     alpha=a_g)
            for i in range(10):
                a2 = -ang * 0.9 + i * 2 * math.pi / 10
                c.line([(pin[0] + math.cos(a2) * 32, pin[1] + math.sin(a2) * 32),
                        (pin[0] + math.cos(a2) * 44, pin[1] + math.sin(a2) * 44)],
                       width=5, color="#93A7B6", alpha=0.85 * a_g)
        # cable from the body down to the motor
        a_cab = _fade(st, t_bog + 0.2, 0.5)
        if a_cab > 0:
            path = rounded_path([(cx, 556), (cx, 626), (cx, 660)], radius=16)
            current(c, path, st, alpha=a_cab, accent=PAL["accent2"], speed=0.8,
                    count=4, size=6, width=6)
        # labels
        a1 = _fade(st, t_bog + 0.1, 0.4)
        if a1 > 0:
            tag(c, "BOGIE FRAME", (110, 620), color=PAL["ink"], alpha=a1, size=21)
            action_line(c, [(230, 626), (250, 648)], PAL["accent2"], 0.75 * a1,
                        2.2, 6)
        a2 = _fade(st, t_trac - 0.35, 0.4)
        if a2 > 0:
            tag(c, "TRACTION MOTOR", (540, 638), color=PAL["ink"], alpha=a2,
                size=21, align="center")
        a3 = _fade(st, t_gears - 0.1, 0.4)
        if a3 > 0:
            tag(c, "AXLE GEAR", (742, 1002), color=PAL["ink"], alpha=a3, size=20,
                bg="#0B1117")
            action_line(c, [(730, 992), (664, 942)], PAL["accent"], 0.8 * a3,
                        2.2, 6)
            tag(c, "PINION", (706, 806), color=PAL["dim"], alpha=a3, size=17,
                bg="#0B1117")


# ---------------------------------------------------------------- shot 4

def wheel_rail(c: Canvas, k):
    st, dur = k.st, k.dur
    t_steel = k.line("v05").start
    t_tenth = k.word("v05", "tenth")
    t_coin = k.word("v06", "contact")
    t_tonnes = k.word("v06", "six")

    rr = 252.0
    cy = 782.0
    wx = 336
    rail_y = cy + rr
    z = 1.0 + 0.06 * smooth((st - t_coin) / 4.0)
    # camera tilts toward the magnifier as the contact patch comes up
    with c.camera(zoom=z, focus=(wx, cy)):
        # rail: a proper profile, head / web / foot
        c.poly([(60, rail_y + 22), (1030, rail_y + 22), (1030, rail_y + 40),
                (60, rail_y + 40)], fill="#33424E")
        c.poly([(wx - 26, rail_y + 4), (wx + 26, rail_y + 4), (wx + 30, rail_y + 24),
                (wx - 30, rail_y + 24)], fill="#46596A")
        c.poly([(60, rail_y), (1030, rail_y), (1030, rail_y + 8), (60, rail_y + 8)],
               fill="#7E93A3")
        c.line([(60, rail_y), (1030, rail_y)], width=3, color="#B9C7D2")
        # wheel in section
        c.circle((wx, cy), rr, fill="#16212A", alpha=0.96)
        c.circle((wx, cy), rr, outline="#8FA3B4", width=9)
        c.circle((wx, cy), rr * 0.72, outline="#33424E", width=3, alpha=0.9)
        for i in range(8):
            a = i * math.pi / 4 + st * 0.35
            c.line([(wx + math.cos(a) * rr * 0.2, cy + math.sin(a) * rr * 0.2),
                    (wx + math.cos(a) * rr * 0.66, cy + math.sin(a) * rr * 0.66)],
                   width=5, color="#33424E", alpha=0.9)
        c.circle((wx, cy), rr * 0.2, fill="#46596A", outline="#8FA3B4", width=3)
        # load arrow
        a_load = _fade(st, t_tonnes - 0.2, 0.5)
        if a_load > 0:
            arrow(c, (wx, cy - rr - 130), (wx, cy - rr - 16), PAL["accent"], 7,
                  a_load, 24, progress=ease_out((st - t_tonnes + 0.2) / 0.5))
            c.text("6 t", (wx + 30, cy - rr - 120), size=54, color=PAL["accent"],
                   alpha=a_load, bold=True)
            c.text("on one wheel", (wx + 30, cy - rr - 70), size=22,
                   color=PAL["dim"], alpha=a_load, bold=False)
        # contact patch
        c.glow((wx, rail_y), 60, PAL["accent"], 0.5)
        c.circle((wx, rail_y), 11, fill=PAL["accent"])
        # magnifier
        a_mag = _fade(st, t_coin - 0.4, 0.5)
        if a_mag > 0:
            mcx, mcy, mr = 806, 500, 184
            c.line([(wx + 26, rail_y - 10), (mcx - mr * 0.7, mcy + mr * 0.7)],
                   width=2, color="#7E93A3", alpha=0.45 * a_mag, dash=8, gap=6)

            def mag(sub, R):
                contact = R + 54
                sub.poly([(0, 0), (R * 2, 0), (R * 2, contact), (0, contact)],
                         fill="#16212A")
                # the faint curve of the wheel above the patch
                sub.arc((R, contact - 2600), 2600, 62, 118, width=3,
                        color="#3C5261", alpha=0.9)
                sub.poly([(0, contact), (R * 2, contact), (R * 2, R * 2),
                          (0, R * 2)], fill="#5D7182")
                sub.line([(0, contact), (R * 2, contact)], width=4,
                         color="#C6D4DE")
                sub.glow((R, contact), 62, PAL["accent"], 0.85)
                sub.circle((R, contact), 13, fill=PAL["accent"])
                sub.circle((R + 104, contact - 76), 36, fill="#8A6E32",
                           outline="#E8C878", width=3)
                sub.text("a coin", (R + 104, contact - 22), size=19,
                         color="#E8C878", anchor="ms", bold=True)

            c.inset((mcx, mcy), mr, mag)
            c.circle((mcx, mcy), mr + 12, outline="#7E93A3", width=6,
                     alpha=0.9 * a_mag)
            c.circle((mcx, mcy), mr + 12, outline=PAL["accent"], width=2,
                     alpha=0.35 * a_mag)
        # comparison bars
        a_bar = _fade(st, t_tenth - 0.35, 0.5)
        if a_bar > 0:
            grow = ease_out((st - (t_tenth - 0.35)) / 0.9)
            base_x = 120
            y0 = 1120
            c.text("ENERGY LOST TO ROLLING", (base_x, y0 - 26), size=19,
                   color=PAL["dim"], alpha=a_bar, bold=True, tracking=2.6)
            for i, (name, val, col, wid) in enumerate([
                    ("STEEL WHEEL", 0.1, PAL["accent"], 58),
                    ("RUBBER TIRE", 1.0, "#8296A7", 580)]):
                yy = y0 + 26 + i * 74
                c.text(name, (base_x, yy + 26), size=22, color=PAL["ink"],
                       alpha=a_bar, bold=True, tracking=1.6)
                c.rrect((base_x + 210, yy, base_x + 210 + wid * grow, yy + 40),
                        r=6, fill=col, alpha=0.9 * a_bar)
                c.text(f"{val}%", (base_x + 218 + wid + 14, yy + 30), size=26,
                       color=col, alpha=a_bar, bold=True)


# ---------------------------------------------------------------- shot 5

def taper_wheelset(c: Canvas, k):
    st, dur = k.st, k.dur
    t_cone = k.line("v07").start
    t_curve = k.word("v07", "curve")
    t_seat = k.word("v08", "seatbelt")
    a_top = 1.0 - 0.45 * _fade(st, t_curve + 1.4, 0.8)

    # --- top panel: a section through the wheel, taper exaggerated
    rail_y = 556
    with c.camera(zoom=1.0 + 0.03 * smooth(st / dur), focus=(540, 480)):
        # flange first, so the railhead sits in front of it
        c.poly([(288, rail_y - 46), (322, rail_y - 46), (322, rail_y + 56),
                (288, rail_y + 46)], fill="#B9C7D2", alpha=a_top)
        c.poly([(180, rail_y), (900, rail_y), (900, rail_y + 30), (180, rail_y + 30)],
               fill="#5D7182", alpha=a_top)
        c.line([(180, rail_y), (900, rail_y)], width=4, color="#B9C7D2",
               alpha=a_top)
        # the tread: touching the rail at the flange end, lifting away outward
        tread = [(320, rail_y), (880, rail_y - 46)]
        c.poly([(320, 372), (880, 392), (880, rail_y - 46), (320, rail_y)],
               fill="#1A242D", alpha=a_top)
        c.poly([(320, 372), (880, 392), (880, rail_y - 46), (320, rail_y)],
               outline="#8FA3B4", width=3, alpha=a_top)
        c.line(tread, width=7, color=PAL["accent"], alpha=0.9 * a_top)
        # the wedge of air between tread and rail
        c.poly([(330, rail_y), (880, rail_y), (880, rail_y - 46)],
               fill=PAL["accent"], alpha=0.10 * a_top)
        a_taper = _fade(st, t_cone, 0.5) * a_top
        if a_taper > 0:
            tag(c, "TREAD TAPER 1:20", (596, rail_y - 300), color=PAL["accent"],
                alpha=a_taper, size=21)
            arrow(c, (700, rail_y - 276), (740, rail_y - 96), PAL["accent"], 3,
                  0.8 * a_taper, 13)
            tag(c, "flange side rides lowest", (330, rail_y + 108),
                color=PAL["dim"], alpha=a_taper, size=18)
        a_seat = _fade(st, t_seat - 0.2, 0.4) * a_top
        if a_seat > 0:
            c.glow((304, rail_y + 30), 70, PAL["warn"], 0.55 * a_seat)
            c.line([(288, rail_y + 56), (232, rail_y + 92)], width=2,
                   color=PAL["warn"], alpha=0.8 * a_seat, dash=7, gap=6)
            tag(c, "FLANGE: SAFETY ONLY", (222, rail_y + 118), color=PAL["warn"],
                alpha=a_seat, size=19, align="right")

    # --- bottom panel: plan view of the same wheelset on a curve
    a_plan = 0.34 + 0.66 * _fade(st, t_curve - 0.3, 0.7)
    ccx, ccy = 540.0, 2040.0
    R1, R2 = 1120.0, 1288.0
    a0, a1 = -124.0, -56.0
    with c.camera(zoom=1.0):
        for i in range(11):
            ang = math.radians(lerp(a0 + 3, a1 - 3, i / 10))
            p = (ccx + R1 * math.cos(ang), ccy + R1 * math.sin(ang))
            q = (ccx + R2 * math.cos(ang), ccy + R2 * math.sin(ang))
            dx, dy = q[0] - p[0], q[1] - p[1]
            ln = math.hypot(dx, dy) or 1
            dx, dy = dx / ln, dy / ln
            c.line([(p[0] - dx * 20, p[1] - dy * 20), (q[0] + dx * 20, q[1] + dy * 20)],
                   width=6, color="#243440", alpha=0.9 * a_plan)
        for R in (R1, R2):
            pts = arc_points(ccx, ccy, R, a0, a1, 140)
            c.line(pts, width=10, color="#4E6272", alpha=a_plan)
            c.line([(x, y - 5) for x, y in pts], width=2, color="#A9BCC9",
                   alpha=0.5 * a_plan)
        prog = smooth((st - max(0.0, t_curve - 0.3)) / 7.4)
        a_paths = _fade(st, t_curve, 0.6)
        th = lerp(-112.0, -68.0, prog)
        for R, col in ((R1, PAL["accent"]), (R2, PAL["accent2"])):
            pts = arc_points(ccx, ccy, R, -112.0, th, 90)
            if len(pts) > 2:
                c.line(pts, width=3.0, color=col, alpha=0.9 * a_paths,
                       dash=9, gap=7)
        a_rad = math.radians(th)
        p1 = (ccx + R1 * math.cos(a_rad), ccy + R1 * math.sin(a_rad))
        p2 = (ccx + R2 * math.cos(a_rad), ccy + R2 * math.sin(a_rad))
        for p, col in ((p1, PAL["accent"]), (p2, PAL["accent2"])):
            c.circle(p, 15, fill="#101A22", outline=col, width=4, alpha=a_plan)
        c.line([p1, p2], width=15, color="#22303B", alpha=a_plan)
        c.line([p1, p2], width=6, color="#8FA3B4", alpha=a_plan)
        a_yaw = _fade(st, t_curve + 0.9, 0.6)
        if a_yaw > 0:
            c.circle((104, 1168), 7, fill=PAL["accent2"], alpha=a_yaw)
            tag(c, "outer wheel: longer path", (122, 1175), color=PAL["dim"],
                alpha=a_yaw, size=19)
            c.circle((104, 1214), 7, fill=PAL["accent"], alpha=a_yaw)
            tag(c, "inner wheel: shorter path", (122, 1221), color=PAL["dim"],
                alpha=a_yaw, size=19)
            tag(c, "so the axle turns into the curve", (540, 1286),
                color=PAL["accent"], alpha=a_yaw, size=21, align="center")


# ---------------------------------------------------------------- shot 6

def air_brake(c: Canvas, k):
    st, dur = k.st, k.dur
    t_press = k.line("v09").start
    t_lose = k.word("v09", "losing")
    drop = smooth((st - t_lose) / 1.0)
    press = lerp(0.86, 0.10, drop)

    # brake pipe along the top
    pipe = rounded_path([(-40, 250), (1060, 250)], radius=10)
    c.line(pipe, width=16, color="#33424E")
    c.line(pipe, width=6, color="#5C7183")
    a_flow = 1.0 - drop
    if a_flow > 0.02:
        current(c, pipe, st, alpha=0.55 * a_flow, accent=PAL["accent2"],
                speed=0.35, count=9, size=4, width=7)
    tag(c, "BRAKE PIPE", (70, 236), color=PAL["dim"], alpha=1.0, size=19)

    # gauge
    gauge(c, (150, 470), 76, press, accent=PAL["warn"] if press < 0.35 else PAL["accent2"],
          label="AIR PRESSURE")
    if drop > 0.5:
        c.glow((150, 470), 150, PAL["warn"], 0.25 * (drop - 0.5) * 2)
    c.text(f"{press * 5.4:.1f} bar", (256, 486), size=30,
           color=PAL["warn"] if press < 0.35 else PAL["accent2"],
           alpha=_fade(st, t_press, 0.4), bold=True)

    # reservoir + triple valve
    c.rrect((60, 640, 300, 810), r=26, fill="#1B2731", outline="#5C7183",
            width=2.4)
    tag(c, "RESERVOIR", (180, 850), color=PAL["dim"], size=18, align="center")
    c.line([(300, 740), (380, 740)], width=12, color="#46596A")
    c.rrect((380, 690, 470, 790), r=10, fill="#22303B", outline="#7E93A3",
            width=2)
    tag(c, "VALVE", (425, 812), color=PAL["dim"], size=17, align="center")

    # brake cylinder with a fail-safe spring
    cyy = 960
    c.rrect((480, cyy - 68, 720, cyy + 68), r=30, fill="#1B2731",
            outline="#5C7183", width=2.4)
    c.line([(470, 740), (470, 892)], width=12, color="#46596A")
    piston_x = lerp(566, 648, drop)
    # the spring: squeezed tight while the air holds the piston back
    turns = int(round(lerp(5, 8, drop)))
    pts = []
    n = turns * 8
    for i in range(n):
        f = i / (n - 1)
        pts.append((lerp(492, piston_x - 6, f), cyy + (10 if i % 2 else -10)))
    c.line(pts, width=4, color=PAL["warn"] if drop > 0.2 else "#8296A7",
           alpha=0.9)
    c.rrect((piston_x, cyy - 54, piston_x + 26, cyy + 54), r=6, fill="#8FA3B4")
    c.line([(piston_x + 26, cyy), (728, cyy)], width=12, color="#B9C7D2")
    if drop > 0.05:
        tag(c, "SPRING", (600, cyy + 108), color=PAL["warn"], alpha=drop,
            size=18, align="center")

    # wheel + shoes
    wx, wy, wr = 880, 1010, 150
    c.line([(600, 1170), (1040, 1170)], width=2, color="#33424E")
    wheel(c, wx, wy, wr, angle=st * 0.6, alpha=1.0)
    for i, ang in enumerate((150, 210)):
        off = drop * 12
        brake_shoe(c, (wx - off, wy), ang, wr + 6, thickness=18,
                   alpha=0.9, color=mix("#5C7183", "#E2564A", drop))
    if drop > 0.6:
        for i in (-1, 1):
            c.line([(wx - 12 + i * 26, wy + wr + 16),
                    (wx - 26 + i * 40, wy + wr + 58)], width=3,
                   color=PAL["warn"], alpha=(drop - 0.6) * 1.8)
    tag(c, "BRAKE SHOES", (742, 1216), color=PAL["ink"], size=19, align="left")
    action_line(c, [(736, 1206), (700, 1080)], PAL["accent"], 0.7, 2.2, 6)


# ---------------------------------------------------------------- shot 7

def closing(c: Canvas, k):
    st, dur = k.st, k.dur
    z = 1.32 - 0.34 * smooth(st / dur)
    horizon = 1122
    rail_y = horizon + 22
    with c.camera(zoom=z, focus=(540, 1020)):
        # dusk: the sky reaches the top of the frame so there is no edge
        c.gradient_band((0, 0, 1080, horizon), "#0B1117", "#6B5A3A", alpha=0.92)
        c.glow((540, horizon - 30), 760, "#8A7346", 0.30)
        c.line([(0, horizon), (1080, horizon)], width=2, color="#B49A62",
               alpha=0.5)
        c.gradient_band((0, horizon, 1080, 1920), "#101A22", "#06090C", alpha=0.95)
        v = 60.0
        sleepers(c, rail_y + 16, -120, 1200, phase=st * v, spacing=42, alpha=0.5)
        rail(c, rail_y, -120, 1200, alpha=0.85)
        # the train, easing away
        s = 1.0 - 0.22 * smooth((st - 0.8) / dur)
        tx = 300 - st * 24
        h = 96 * s
        y1 = rail_y - 0.78 * h
        loco_side(c, (tx, y1 - h, tx + 252 * s, y1), wheel_angle=st * 1.3,
                  alpha=0.92, r=0.3 * h)
        wh = 70 * s
        wy1 = rail_y - 0.78 * wh
        for i in range(3):
            wagon_side(c, (tx + 268 * s + i * 152 * s, wy1 - wh,
                           tx + 404 * s + i * 152 * s, wy1), alpha=0.8)
        # three systems drawn into the locomotive
        t_tr = 0.4
        a_tr = _fade(st, t_tr, 0.9)
        hub = (tx + 126 * s, y1 - h * 0.45)
        for i, (col, start, mid) in enumerate([
                (PAL["accent2"], (-60, 300), (250, 700)),
                (PAL["accent"], (-60, 1180), (300, 1000)),
                (PAL["warn"], (1140, 1200), (800, 980))]):
            path = rounded_path([start, mid, hub], radius=90)
            prog = ease_io((st - t_tr - i * 0.15) / 1.3)
            cut = max(2, int(len(path) * clamp(prog)))
            current(c, path[:cut], st + i * 0.4, alpha=0.7 * a_tr, accent=col,
                    speed=0.4, count=5, size=4.5, width=3.2)
        c.glow(hub, 140 * s, PAL["accent"], 0.35 * a_tr)
