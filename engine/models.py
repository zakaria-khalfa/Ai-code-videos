"""The train, built from code in metres (Y up, rail top at y=0, runs toward -X)."""
from __future__ import annotations

import math

import numpy as np

from .glb import Scene, box, cylinder, extrude, merge, revolve, taper_box

# paint for the 3D pass; the renderer adds the light
C = {
    "body": (0.250, 0.300, 0.345),
    "body_lo": (0.170, 0.205, 0.235),
    "hood": (0.270, 0.320, 0.360),
    "roof": (0.300, 0.340, 0.370),
    "frame": (0.128, 0.152, 0.175),
    "tyre": (0.300, 0.318, 0.335),
    "wheel": (0.165, 0.185, 0.205),
    "hub": (0.330, 0.350, 0.368),
    "glass": (0.075, 0.110, 0.140),
    "amber": (0.960, 0.700, 0.200),
    "cyan": (0.345, 0.840, 0.900),
    "rail": (0.380, 0.410, 0.440),
    "sleeper": (0.125, 0.138, 0.150),
    "engine": (0.240, 0.255, 0.270),
    "engine_dk": (0.090, 0.100, 0.112),
    "copper": (0.420, 0.250, 0.120),
    "wagon": (0.175, 0.198, 0.216),
    "shoe": (0.130, 0.145, 0.160),
}

GAUGE = 1.435
WHEEL_R = 0.625

TYRE = [(0.02, -0.075), (0.607, -0.075), (0.625, 0.055), (0.660, 0.072),
        (0.660, 0.090), (0.610, 0.096), (0.02, 0.096)]


def _spin(part, rate=0.0, phase=0.0):
    part.anim = {"axis": "z", "rate": rate, "phase": phase}
    return part


def wheel(scene, name, parent, x, z, spin=0.0, seg=12, spokes=5, r=WHEEL_R):
    """A wheel with a 1:20 tread and a flange, spun about Z."""
    v, f = revolve([(rr * r / WHEEL_R, aa) for rr, aa in TYRE], seg=seg,
                   axis="z")
    tyre = scene.add(name, v, f, parent=parent, t=(x, 0.625, z),
                     r=(0, 0, math.pi) if z > 0 else (0, 0, 0),
                     color=C["tyre"], metal=0.45, rough=0.42)
    _spin(tyre, 0.0, spin)
    disc = scene.add(f"{name}_disc", *cylinder(r * 0.80, 0.05, seg=seg,
                                             axis="z"),
                     parent=tyre.name, t=(0, 0, -0.075),
                     color=C["wheel"], metal=0.3, rough=0.6)
    _spin(disc, 0.0, spin)
    hub = scene.add(f"{name}_hub", *cylinder(r * 0.22, 0.16, seg=8, axis="z"),
                    parent=tyre.name, t=(0, 0, -0.12), color=C["hub"],
                    metal=0.5, rough=0.35)
    _spin(hub, 0.0, spin)
    if spokes:
        for i in range(spokes):
            a = i * math.pi / spokes
            sv, sf = box(0.055, r * 1.45, 0.04)
            sp = scene.add(f"{name}_spoke{i}", sv, sf, parent=tyre.name,
                           r=(0, 0, a), t=(0, 0, -0.09), color=C["hub"],
                           metal=0.4, rough=0.5)
            _spin(sp, 0.0, spin)
    return tyre


def bogie(scene, name, parent, x, spin=0.0, seg=12, spokes=5, brake=True):
    """A two-axle bogie: wheels, axleboxes, traction motor, brake shoes."""
    b = scene.add(name, *box(0.001, 0.001, 0.001), parent=parent, t=(x, 0, 0),
                  color=C["frame"])
    scene.add(f"{name}_frame", *box(4.35, 0.40, 1.05), parent=b.name,
              t=(0, 0.66, 0), color=C["frame"], metal=0.25, rough=0.65)

    scene.add(f"{name}_bolster", *box(1.5, 0.30, 1.7), parent=b.name,
              t=(0, 0.94, 0), color=C["body_lo"], metal=0.2)
    for xs in (-1.28, 1.28):
        scene.add(f"{name}_axle{xs:+.0f}", *cylinder(0.09, 1.62, seg=8,
                                                     axis="z"),
                  parent=b.name, t=(xs, 0.625, 0), color=C["frame"], metal=0.4)
        scene.add(f"{name}_abox{xs:+.0f}", *box(0.42, 0.44, 0.56),
                  parent=b.name, t=(xs, 0.625, 0), color=C["frame"], metal=0.3)
        for zs in (-1, 1):
            wheel(scene, f"{name}_w{'l' if zs < 0 else 'r'}{xs:+.0f}", b.name,
                  xs, zs * GAUGE / 2, spin=spin, seg=seg, spokes=spokes)
    # traction motor slung between the axles, pinion at the gearbox
    scene.add(f"{name}_motor", *cylinder(0.36, 1.5, seg=10, axis="z"),
              parent=b.name, t=(0.15, 0.60, 0.1), color=C["engine"], metal=0.35,
              rough=0.5)
    scene.add(f"{name}_gearbox", *box(0.56, 0.56, 0.36), parent=b.name,
              t=(0.15, 0.40, 0.62), color=C["frame"], metal=0.35)
    if brake:
        for xs in (-1.28, 1.28):
            for zs in (-1, 1):
                scene.add(f"{name}_shoe{'l' if zs < 0 else 'r'}{xs:+.0f}",
                          *box(0.26, 0.40, 0.10), parent=b.name,
                          t=(xs + 0.30, 0.44, zs * 0.90), color=C["shoe"],
                          metal=0.15, rough=0.85)
                scene.add(f"{name}_brakehead{'l' if zs < 0 else 'r'}{xs:+.0f}",
                          *box(0.16, 0.26, 0.30), parent=b.name,
                          t=(xs + 0.30, 0.44, zs * 0.66), color=C["frame"],
                          metal=0.3, rough=0.6)
    return b


def diesel_engine(scene, parent, centre=(1.9, 2.30, 0.0), scale=1.0, seg=10):
    """The prime mover: crankcase, two cylinder banks, generator, shaft."""
    cx, cy, cz = centre
    s = scale
    root = scene.add("engine", *box(0.001, 0.001, 0.001), parent=parent,
                     t=centre, color=C["engine"])
    scene.add("engine_crank", *box(8.6 * s, 0.72 * s, 1.15 * s),
              parent=root.name, t=(0, -0.15 * s, 0), color=C["engine"],
              metal=0.4, rough=0.45)
    for side in (-1, 1):
        scene.add(f"engine_bank{'l' if side < 0 else 'r'}",
                  *box(8.2 * s, 0.62 * s, 0.52 * s), parent=root.name,
                  t=(0, 0.16 * s, side * 0.44 * s), color=C["engine_dk"],
                  metal=0.45, rough=0.4)
        for i in range(6):
            scene.add(f"engine_head{side}{i}",
                      *box(0.86 * s, 0.34 * s, 0.46 * s),
                      parent=root.name, t=(-3.2 * s + i * 1.28 * s, 0.46 * s,
                                           side * 0.44 * s),
                      color=C["engine"], metal=0.45, rough=0.4)
            scene.add(f"engine_cap{side}{i}",
                      *cylinder(0.11 * s, 0.10 * s, seg=6, axis="y"),
                      parent=root.name, t=(-3.2 * s + i * 1.28 * s, 0.68 * s,
                                           side * 0.44 * s),
                      color=C["copper"], metal=0.6, rough=0.3)
    # turbo + exhaust manifold
    scene.add("engine_turbo", *cylinder(0.30 * s, 0.34 * s, seg=seg, axis="x"),
              parent=root.name, t=(4.3 * s, 0.34 * s, 0), color=C["copper"],
              metal=0.6, rough=0.3)
    scene.add("engine_exh", *cylinder(0.13 * s, 2.6 * s, seg=8, axis="x"),
              parent=root.name, t=(2.6 * s, 0.62 * s, 0), color=C["copper"],
              metal=0.6, rough=0.35)
    # generator on the cab end, spun by the shaft
    gen = scene.add("engine_gen", *revolve(
        [(0.02, -0.62), (0.52, -0.62), (0.60, -0.50), (0.60, 0.50),
         (0.52, 0.62), (0.02, 0.62)], seg=14, axis="x"),
        parent=root.name, t=(-5.2 * s, 0.02 * s, 0), color=C["body"],
        metal=0.4, rough=0.45)
    gen.anim = {"axis": "x", "rate": 0.0}
    shaft = scene.add("engine_shaft", *cylinder(0.09 * s, 3.6 * s, seg=8,
                                                axis="x"),
                      parent=root.name, t=(-6.9 * s, 0.02 * s, 0),
                      color=C["hub"], metal=0.7, rough=0.25)
    _spin_shaft = shaft.anim = {"axis": "x", "rate": 0.0}
    return root


def locomotive(scene, name="loco", x=0.0, spin=0.0, lod=1, accent=True,
               internals=True):
    seg = 12 if lod else 8
    spokes = 5 if lod else 0
    root = scene.add(name, *box(0.001, 0.001, 0.001), t=(x, 0, 0),
                     color=C["body"], metal=0.25, rough=0.6)

    def add(n, vf, **kw):
        kw.setdefault("metal", 0.22)
        kw.setdefault("rough", 0.62)
        return scene.add(f"{name}_{n}", vf[0], vf[1], parent=root.name, **kw)

    add("deck", box(17.6, 0.42, 3.0), t=(0.2, 1.12, 0), color=C["frame"])
    add("hood", box(11.4, 2.05, 2.66), t=(1.9, 2.34, 0), color=C["body"])
    add("roofcap", box(11.6, 0.16, 2.72), t=(1.9, 3.42, 0), color=C["roof"])
    add("cab", box(3.7, 2.5, 3.02), t=(-5.9, 2.58, 0), color=C["hood"])
    add("cabroof", box(3.9, 0.18, 3.16), t=(-5.9, 3.9, 0), color=C["roof"])
    add("nose", taper_box(3.0, 2.2, 2.1, 2.6, center=(-8.9, 2.05, 0), nose=0.22),
        color=C["body"])
    add("pilot", box(0.34, 0.42, 2.36), t=(-10.05, 1.18, 0), color=C["frame"])
    add("headlight", box(0.16, 0.34, 0.86), t=(-10.28, 3.16, 0),
        color=C["frame"], metal=0.3)
    add("headlamp", box(0.06, 0.20, 0.60), t=(-10.36, 3.16, 0),
        color=C["amber"], emissive=0.75, metal=0.0, rough=0.2)
    add("nboard", box(0.05, 0.30, 0.90), t=(-10.30, 2.52, 0),
        color=C["roof"], metal=0.1, rough=0.45)
    for zs in (-1, 1):
        add(f"nosedoor{'l' if zs < 0 else 'r'}", box(0.04, 1.30, 0.06),
            t=(-10.29, 2.05, zs * 0.95), color=C["body_lo"], metal=0.15)
    for zs in (-1, 1):
        add(f"winframe{'l' if zs < 0 else 'r'}", box(2.34, 1.08, 0.05),
            t=(-5.9, 3.06, zs * 1.512), color=C["roof"], metal=0.2, rough=0.5)
        add(f"cabwin{'l' if zs < 0 else 'r'}", box(2.2, 0.95, 0.06),
            t=(-5.9, 3.06, zs * 1.515), color=C["glass"], metal=0.85,
            rough=0.12, emissive=0.22)
    add("windshield", box(0.06, 1.0, 2.4), t=(-7.77, 3.0, 0),
        color=C["glass"], metal=0.85, rough=0.12, emissive=0.22)
    add("noseglass", box(0.06, 0.75, 1.9), t=(-9.9, 2.9, 0),
        color=C["glass"], metal=0.85, rough=0.12, emissive=0.22)
    for zs in (-1, 1):
        add(f"panel{'l' if zs < 0 else 'r'}", box(7.4, 1.16, 0.05),
            t=(2.0, 2.26, zs * 1.34), color=C["body_lo"], metal=0.3, rough=0.5)
        for i in range(7):
            add(f"louvre{zs}{i}", box(0.09, 1.1, 0.06),
                t=(-1.2 + i * 1.07, 2.26, zs * 1.335), color=C["frame"],
                metal=0.3, rough=0.55)
    # handrails down both sides of the hood
    for zs in (-1, 1):
        add(f"rail{'l' if zs < 0 else 'r'}",
            cylinder(0.028, 11.6, seg=6, axis="x"),
            t=(1.95, 3.02, zs * 1.30), color=C["hub"], metal=0.6, rough=0.3)
        for i in range(5):
            add(f"railpost{zs}{i}", cylinder(0.026, 0.60, seg=6, axis="y"),
                t=(-3.6 + i * 2.8, 2.72, zs * 1.30), color=C["hub"],
                metal=0.6, rough=0.3)
    add("radiator", box(2.6, 0.14, 2.3), t=(6.0, 3.50, 0), color=C["frame"])
    add("beacon", cylinder(0.12, 0.16, seg=8, axis="y"), t=(-6.9, 3.99, 0),
        color=C["amber"], emissive=0.85, metal=0.0, rough=0.2)
    for i, fx in enumerate((0.9, 3.1)):
        add(f"fan{i}", cylinder(0.62, 0.14, seg=10, axis="y"),
            t=(fx, 3.56, 0), color=C["wheel"], metal=0.3)
    add("exhaust", box(0.62, 0.30, 0.62), t=(5.3, 3.60, 0), color=C["frame"])
    add("tank", box(4.8, 0.92, 2.5), t=(0.6, 0.72, 0), color=C["body_lo"],
        metal=0.3)
    for xs in (-1, 1):
        add(f"coupler{'f' if xs < 0 else 'r'}", box(0.9, 0.22, 0.30),
            t=(xs * 9.9, 1.0, 0), color=C["frame"])
    if accent:
        for zs in (-1, 1):
            add(f"stripe{'l' if zs < 0 else 'r'}", box(11.2, 0.10, 0.04),
                t=(1.9, 2.16, zs * 1.46), color=C["amber"], emissive=0.12,
                metal=0.1, rough=0.5)
        for zs in (-1, 1):
            add(f"lamp{'l' if zs < 0 else 'r'}", box(0.10, 0.16, 0.16),
                t=(-10.30, 1.92, zs * 0.62), color=C["amber"], emissive=0.55,
                metal=0.0, rough=0.2)
    if internals:
        diesel_engine(scene, root.name, centre=(1.9, 2.30, 0.0))
    bogie(scene, f"{name}_bogie_f", root.name, -5.3, spin=spin, seg=seg,
          spokes=spokes)
    bogie(scene, f"{name}_bogie_r", root.name, 5.3, spin=spin, seg=seg,
          spokes=spokes)
    return root


def wagon(scene, name, x=0.0, spin=0.0, lod=0, colour=None):
    seg = 10 if lod else 8
    root = scene.add(name, *box(0.001, 0.001, 0.001), t=(x, 0, 0),
                     color=colour or C["wagon"], metal=0.15)
    scene.add(f"{name}_body", *box(14.2, 2.5, 2.9), parent=root.name,
              t=(0, 2.35, 0), color=colour or C["wagon"], metal=0.15, rough=0.7)
    for i in range(9):
        scene.add(f"{name}_rib{i}", *box(0.14, 2.34, 2.94), parent=root.name,
                  t=(-6.2 + i * 1.55, 2.35, 0), color=C["body_lo"], metal=0.15)
    scene.add(f"{name}_deck", *box(14.4, 0.30, 3.0), parent=root.name,
              t=(0, 1.0, 0), color=C["frame"])
    for bx in (-4.6, 4.6):
        bogie(scene, f"{name}_bogie{bx:+.0f}", root.name, bx, spin=spin, seg=seg,
              spokes=0, brake=False)
    return root


RAIL_PROFILE = [(-0.035, 0.0), (0.035, 0.0), (0.035, 0.045), (0.012, 0.06),
                (0.012, 0.13), (0.075, 0.155), (0.075, 0.19), (-0.075, 0.19),
                (-0.075, 0.155), (-0.012, 0.13), (-0.012, 0.06), (-0.035, 0.045)]


def track(scene, name="track", length=90.0, x0=0.0, sleepers_every=0.75):
    """Two rails and their sleepers, running along X, tops at y=0."""
    root = scene.add(name, *box(0.001, 0.001, 0.001), color=C["rail"],
                     metal=0.5)
    for zs in (-1, 1):
        v, f = extrude([(u, v - 0.19) for u, v in RAIL_PROFILE], length,
                       axis="x", center=(x0, 0, zs * GAUGE / 2))
        scene.add(f"{name}_rail{'l' if zs < 0 else 'r'}", v, f,
                  parent=root.name, color=C["rail"], metal=0.75, rough=0.22)
    n = int(length / sleepers_every)
    shapes = [box(0.26, 0.14, 2.6,
                  center=(x0 - length / 2 + i * sleepers_every, -0.26, 0))
              for i in range(n)]
    sleep = scene.add(f"{name}_sleepers", *merge(shapes), parent=root.name,
                      color=C["sleeper"], metal=0.05, rough=0.9)
    sleep.anim = {"axis": "x", "rate": 0.0, "slide": "x"}
    return root, sleep


def train(scene, wagons=2, spacing=15.4, lod=1, x=0.0):
    """A locomotive and its wagons."""
    loco = locomotive(scene, "loco", x=x, lod=lod)
    for i in range(wagons):
        wagon(scene, f"wagon{i}", x=x + spacing * (i + 1), lod=0)
    return loco


def set_speed(scene, metres_per_second, radius=WHEEL_R):
    """Spin every wheel to match the ground speed (about Z)."""
    rate = metres_per_second / radius
    for p in scene.parts:
        if p.anim and p.anim.get("axis") == "z":
            p.anim["rate"] = rate
    for p in scene.parts:      # the prime mover turns a little faster
        if p.anim and p.anim.get("axis") == "x" and p.anim.get("rate") == 0.0 \
                and p.name in ("engine_gen", "engine_shaft"):
            p.anim["rate"] = rate * 1.6
    return rate


def scroll_track(sleepers, metres, spacing=0.75):
    """Move the sleeper mesh backwards and wrap it, so the ground streams past."""
    sleepers.t = (metres % spacing, sleepers.t[1], sleepers.t[2])
