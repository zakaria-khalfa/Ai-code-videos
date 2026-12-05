#!/usr/bin/env python3
"""
Render the character turnaround previews with the MODEL VIEWER HUD.

Produces:
  assets/previews/model_viewer.png  — FRONT / LEFT / RIGHT / BACK panels
  assets/previews/rig_view.png      — same panels + bone/widget overlay
                                       (mirrors the Blender rig screenshot)

Run:  python blender/render_previews.py   (requires character.blend)
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import bpy  # noqa: E402
from bpy_extras.object_utils import world_to_camera_view  # noqa: E402
from mathutils import Vector  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

BLEND_PATH = os.path.join(ROOT, "assets", "character.blend")
OUT_DIR = os.path.join(ROOT, "assets", "previews")

# panel layout
PW, PH = 400, 780          # rendered panel size
COLS = 4
GAP = 0
MARGIN_X = 8
TOP = 56                   # header band height
BOT = 116                  # footer band height (labels + status bar)
W = MARGIN_X * 2 + COLS * PW
H = TOP + PH + BOT

BG = (10, 22, 44)
GRID = (17, 40, 74)
GRID_MAJOR = (28, 66, 118)
HDR = (92, 156, 245)
LBL = (245, 233, 200)

BONE_DEF = (216, 224, 74)      # yellow-green deform bones
BONE_CTRL = (245, 216, 0)      # yellow widgets / controls
BONE_IK = (74, 144, 226)       # blue poles / IK
JOINT = (250, 250, 230)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

VIEWS = [
    # label, camera location,  (model faces -Y)
    ("FRONT", (0.0, -6.0, 0.90)),
    ("LEFT",  (-6.0, 0.0, 0.90)),    # face points screen-right
    ("RIGHT", (6.0, 0.0, 0.90)),     # face points screen-left
    ("BACK",  (0.0, 6.0, 0.90)),
]


def _look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def _setup_scene():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 32
    scene.cycles.use_denoising = True
    scene.render.resolution_x = PW
    scene.render.resolution_y = PH
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'

    # key light + fill + ambient
    for o in list(bpy.data.objects):
        if o.type in ('LIGHT', 'CAMERA'):
            bpy.data.objects.remove(o, do_unlink=True)
    sun_d = bpy.data.lights.new("Sun", 'SUN')
    sun_d.energy = 3.2
    sun_d.angle = math.radians(12)
    sun = bpy.data.objects.new("Sun", sun_d)
    bpy.context.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(55), 0, math.radians(-35))

    fill_d = bpy.data.lights.new("Fill", 'SUN')
    fill_d.energy = 1.0
    fill_d.angle = math.radians(30)
    fill = bpy.data.objects.new("Fill", fill_d)
    bpy.context.collection.objects.link(fill)
    fill.rotation_euler = (math.radians(65), 0, math.radians(140))

    world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.85, 0.9, 1.0, 1.0)
    bg.inputs[1].default_value = 0.45

    cam_d = bpy.data.cameras.new("ViewCam")
    cam_d.type = 'ORTHO'
    cam_d.ortho_scale = 2.16
    cam = bpy.data.objects.new("ViewCam", cam_d)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam


def _render_views(scene, cam, tmp_dir):
    os.makedirs(tmp_dir, exist_ok=True)
    paths = []
    for i, (label, loc) in enumerate(VIEWS):
        cam.location = loc
        _look_at(cam, (0, 0, 0.90))
        bpy.context.view_layer.update()
        fp = os.path.join(tmp_dir, f"view_{i}_{label}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        paths.append(fp)
        print(f"[preview] rendered {label}")
    return paths


# ---------------------------------------------------------------- overlay

def _proj(co, cam, scene):
    uv = world_to_camera_view(scene, cam, Vector(co))
    return (uv.x * PW, (1.0 - uv.y) * PH)


def _draw_bone(d, scene, cam, head, tail, color, w_head=9, w_tail=4):
    a = _proj(head, cam, scene)
    b = _proj(tail, cam, scene)
    dx, dy = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / ln, dx / ln
    # tapered quad + tip
    quad = [
        (a[0] + nx * w_head, a[1] + ny * w_head),
        (a[0] - nx * w_head, a[1] - ny * w_head),
        (b[0] - nx * w_tail, b[1] - ny * w_tail),
        (b[0] + nx * w_tail, b[1] + ny * w_tail),
    ]
    d.polygon(quad, fill=color)
    r = w_head * 0.75
    d.ellipse([a[0] - r, a[1] - r, a[0] + r, a[1] + r], fill=JOINT)


def _draw_overlay(img, scene, cam, arm):
    d = ImageDraw.Draw(img, "RGBA")
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm.evaluated_get(dg)

    # deform bones (evaluated pose)
    for pb in ev.pose.bones:
        bone = arm.data.bones.get(pb.name)
        if bone and bone.use_deform:
            _draw_bone(d, scene, cam, pb.head, pb.tail, BONE_DEF)

    # IK controls + poles
    for pb in ev.pose.bones:
        bone = arm.data.bones.get(pb.name)
        if bone is None or bone.use_deform:
            continue
        if pb.name.startswith("Pole_"):
            _draw_bone(d, scene, cam, pb.head, pb.tail, BONE_IK, 5, 3)
        elif pb.name.startswith("IK_"):
            _draw_bone(d, scene, cam, pb.head, pb.tail, BONE_IK, 7, 4)

    # widget shapes (custom shape curves drawn at pose bone matrices)
    for pb in ev.pose.bones:
        shape = pb.custom_shape
        if shape is None or shape.type != 'CURVE':
            continue
        mat = pb.matrix
        for sp in shape.data.splines:
            pts = []
            if sp.type == 'POLY':
                for p in sp.points:
                    w = mat @ Vector(p.co[:3])
                    pts.append(_proj(w, cam, scene))
            if len(pts) > 1:
                d.line(pts + [pts[0]], fill=BONE_CTRL, width=3, joint="curve")
    return img


# ------------------------------------------------------------------- HUD

def _tracked_text(d, xy, text, font, fill, spacing=6, anchor_center=None,
                  align="left"):
    widths = [d.textlength(c, font=font) for c in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x, y = xy
    if anchor_center is not None:
        x = anchor_center - total / 2
    elif align == "right":
        x = x - total
    for c, w in zip(text, widths):
        d.text((x, y), c, font=font, fill=fill)
        x += w + spacing
    return total


def _make_hud(with_bones):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # blueprint grid
    step = 40
    for x in range(0, W, step):
        d.line([(x, 0), (x, H)], fill=GRID if x % (step * 4) else GRID_MAJOR)
    for y in range(0, H, step):
        d.line([(0, y), (W, y)], fill=GRID if y % (step * 4) else GRID_MAJOR)

    f_hdr = ImageFont.truetype(FONT_PATH, 34)
    f_lbl = ImageFont.truetype(FONT_PATH, 40)
    right = W - MARGIN_X - 6
    _tracked_text(d, (MARGIN_X + 6, 10), "MODEL VIEWER", f_hdr, HDR, 8)
    _tracked_text(d, (right, 10), "VIEW: 360", f_hdr, HDR, 8, align="right")
    _tracked_text(d, (MARGIN_X + 6, H - 50), "MODEL VIEWER", f_hdr, HDR, 8)
    _tracked_text(d, (right, H - 50), "VIEW: 360", f_hdr, HDR, 8,
                  align="right")
    if with_bones:
        _tracked_text(d, (0, 10), "RIG VIEW", f_hdr, BONE_CTRL, 8,
                      anchor_center=W // 2)
    return img, d, f_lbl


def composite(view_paths, out_path, with_bones, arm, scene, cam):
    img, d, f_lbl = _make_hud(with_bones)
    for i, ((label, _), vp) in enumerate(zip(VIEWS, view_paths)):
        x0 = MARGIN_X + i * PW
        panel = Image.open(vp).convert("RGBA")
        if with_bones:
            cam.location = VIEWS[i][1]
            _look_at(cam, (0, 0, 0.90))
            bpy.context.view_layer.update()
            _draw_overlay(panel, scene, cam, arm)
        img.paste(panel, (x0, TOP), panel)
        # column separators
        if i:
            d.line([(x0, TOP), (x0, TOP + PH)], fill=GRID_MAJOR, width=2)
        _tracked_text(d, (0, TOP + PH + 12), label, f_lbl, LBL, 10,
                      anchor_center=x0 + PW // 2)
    img.save(out_path, optimize=True)
    print(f"[preview] wrote {out_path}")


def main():
    if not os.path.exists(BLEND_PATH):
        print(f"missing {BLEND_PATH} — run build_character.py first")
        sys.exit(1)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

    # defensive: make sure we render the rest pose, not leftover keyframes
    arm = bpy.data.objects["PS2_Rig"]
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.pose.transforms_clear()
    bpy.ops.object.mode_set(mode='OBJECT')

    scene, cam = _setup_scene()
    tmp = "/tmp/ps2_preview_views"
    paths = _render_views(scene, cam, tmp)

    os.makedirs(OUT_DIR, exist_ok=True)
    composite(paths, os.path.join(OUT_DIR, "model_viewer.png"), False,
              arm, scene, cam)
    composite(paths, os.path.join(OUT_DIR, "rig_view.png"), True,
              arm, scene, cam)
    print("PREVIEWS OK")


if __name__ == "__main__":
    main()
