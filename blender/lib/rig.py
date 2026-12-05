"""
Armature, IK control rig, skinning and animations for the PS2 character.

Mirrors the reference Blender screenshot: green deform skeleton, yellow
control rings at waist/hands/feet, blue IK poles, diamond root widget.
Legs + arms run through IK so animations are keyed on control bones.
"""

import math

import bpy
from mathutils import Vector

from .character import (ANKLE, ELBOW, HIP, KNEE, SHOULDER_X, SHOULDER_Z,
                        TOE, WRIST, ARM_DIR)

DEFORM_BONES = [
    # name, head, tail, parent, connected
    ("root",    (0, 0, 0),        (0, 0, 0.15),   None,      False),
    ("hips",    (0, 0, 0.92),     (0, 0, 1.04),   "root",    False),
    ("spine",   (0, 0, 1.04),     (0, 0, 1.18),   "hips",    True),
    ("chest",   (0, 0, 1.18),     (0, 0, 1.36),   "spine",   True),
    ("neck",    (0, 0, 1.36),     (0, 0, 1.47),   "chest",    True),
    ("head",    (0, 0, 1.47),     (0, 0, 1.70),   "neck",    True),
    # jaw pivots below the ear and carries the mouth verts (Talk action)
    ("jaw",     (0, -0.05, 1.53), (0, -0.13, 1.53), "head",  False),
]

SIDE_BONES = [
    # suffix pattern, head, tail, parent, connected
    ("shoulder.{t}",  (0.02, 0, 1.40), (SHOULDER_X, 0, SHOULDER_Z), "chest", False),
    ("upperarm.{t}",  (SHOULDER_X, 0, SHOULDER_Z),
     tuple(Vector((SHOULDER_X, 0.02, SHOULDER_Z)) + ARM_DIR * 0.29),
     "shoulder.{t}", True),
    ("forearm.{t}",   tuple(Vector((SHOULDER_X, 0.02, SHOULDER_Z)) + ARM_DIR * 0.29),
     tuple(WRIST), "upperarm.{t}", True),
    ("hand.{t}",      tuple(WRIST), tuple(WRIST + ARM_DIR * 0.09),
     "forearm.{t}", True),
    ("thigh.{t}",     (0.095, 0, 0.92), (0.10, -0.025, 0.50), "hips", False),
    ("shin.{t}",      (0.10, -0.025, 0.50), tuple(ANKLE), "thigh.{t}", True),
    ("foot.{t}",      tuple(ANKLE), tuple(TOE), "IK_foot.{t}", False),
    ("toe.{t}",       tuple(TOE), (TOE.x, -0.19, 0.03), "foot.{t}", True),
]

CONTROL_BONES = [
    ("IK_foot.{t}",  tuple(ANKLE), tuple(TOE), "root", False),
    ("IK_hand.{t}",  tuple(WRIST), tuple(WRIST + ARM_DIR * 0.09), "root", False),
    ("Pole_knee.{t}", (0.10, -0.42, 0.50), (0.10, -0.42, 0.62), "root", False),
    ("Pole_elbow.{t}", (ELBOW.x, ELBOW.y + 0.30, ELBOW.z),
     (ELBOW.x, ELBOW.y + 0.30, ELBOW.z + 0.12), "root", False),
    ("CTRL_waist",   (0, 0, 0.95), (0, 0, 1.07), "hips", False),
    ("CTRL_hand.{t}", tuple(WRIST), tuple(WRIST + ARM_DIR * 0.09),
     "hand.{t}", False),
    ("CTRL_root",    (0, 0, 0.01), (0, 0, 0.11), "root", False),
]


def _side(tag, sign, template):
    """Fill {t} and mirror X for the right side (sign=-1)."""
    name = template.format(t=tag)
    return name


def build_armature():
    """Create the armature with deform bones, IK controls and widgets."""
    arm_data = bpy.data.armatures.new("PS2_Rig")
    arm_obj = bpy.data.objects.new("PS2_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    arm_obj.show_in_front = True

    # Collect all bone defs first, create them, THEN assign parents —
    # foot bones parent to IK_foot controls and CTRL_hand parents to hand
    # bones, so ordering would otherwise break.
    defs = []   # (name, head, tail, parent_template, connected, deform)

    def collect(name, head, tail, parent, connected, deform=True):
        defs.append((name, head, tail, parent, connected, deform))

    def mirror(v, sign):
        return (v[0] * sign if abs(v[0]) > 1e-9 else v[0], v[1], v[2])

    for name, head, tail, parent, connected in DEFORM_BONES:
        collect(name, head, tail, parent, connected)

    for sign, tag in ((1, "L"), (-1, "R")):
        for template, head, tail, parent, connected in SIDE_BONES:
            collect(template.format(t=tag), mirror(head, sign),
                    mirror(tail, sign),
                    parent.format(t=tag) if parent else None, connected)
        for template, head, tail, parent, connected in CONTROL_BONES:
            if "{t}" in template:
                collect(template.format(t=tag), mirror(head, sign),
                        mirror(tail, sign),
                        parent.format(t=tag) if parent else None,
                        connected, deform=False)

    for template, head, tail, parent, connected in CONTROL_BONES:
        if "{t}" not in template:
            collect(template, head, tail, parent, connected, deform=False)

    bpy.ops.object.mode_set(mode='EDIT')
    for name, head, tail, _parent, _conn, deform in defs:
        b = arm_data.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.use_deform = deform
    for name, _h, _t, parent, connected, _d in defs:
        if parent:
            b = arm_data.edit_bones[name]
            b.parent = arm_data.edit_bones[parent]
            b.use_connect = connected
    bpy.ops.object.mode_set(mode='OBJECT')

    # bone collections (Blender 4+/5) — cosmetic colors like the reference
    try:
        colls = {}
        for cname, color in (("Deform", (0.25, 0.75, 0.35)),
                             ("Controls", (0.95, 0.85, 0.10)),
                             ("IK", (0.25, 0.45, 0.95))):
            c = arm_data.collections.new(cname)
            try:
                c.color_tag = cname.upper() if cname != "Deform" else "NONE"
            except Exception:
                pass
            colls[cname] = c
        for b in arm_data.bones:
            if b.name.startswith(("IK_", "Pole_")):
                colls["IK"].assign(b)
            elif b.name.startswith(("CTRL_",)) or not b.use_deform:
                if b.name not in ("root",):
                    colls["Controls"].assign(b)
                    continue
            if b.use_deform:
                colls["Deform"].assign(b)
    except Exception as exc:                       # pragma: no cover
        print(f"[rig] bone collections skipped: {exc}")

    return arm_obj


# ------------------------------------------------------------- widgets

def _poly_curve(name, pts, cyclic=True):
    cu = bpy.data.curves.new(name, type='CURVE')
    cu.dimensions = '3D'
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for p, co in zip(sp.points, pts):
        p.co = (co[0], co[1], co[2], 1.0)
    sp.use_cyclic_u = cyclic
    obj = bpy.data.objects.new(name, cu)
    bpy.context.collection.objects.link(obj)
    obj.hide_render = True
    return obj


def _circle(name, radius, plane='XY', segments=24):
    pts = []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        if plane == 'XY':
            pts.append((radius * math.cos(a), radius * math.sin(a), 0))
        else:                                       # XZ
            pts.append((radius * math.cos(a), 0, radius * math.sin(a)))
    return _poly_curve(name, pts)


def _add_widgets(arm_obj):
    waist = _circle("WGT_waist", 0.20, 'XZ')
    hand = _circle("WGT_hand", 0.085, 'XY')
    foot = _circle("WGT_foot", 0.12, 'XY')
    diamond = _poly_curve("WGT_root", [
        (0, -0.26, 0), (0.34, 0, 0), (0, 0.26, 0), (-0.34, 0, 0)])

    for pb in arm_obj.pose.bones:
        if pb.name == "CTRL_waist":
            pb.custom_shape = waist
            pb.use_custom_shape_bone_size = False
        elif pb.name.startswith("CTRL_hand"):
            pb.custom_shape = hand
            pb.use_custom_shape_bone_size = False
        elif pb.name.startswith("IK_foot"):
            pb.custom_shape = foot
            pb.use_custom_shape_bone_size = False
        elif pb.name == "CTRL_root":
            pb.custom_shape = diamond
            pb.use_custom_shape_bone_size = False


# ------------------------------------------------------------------ IK

def _segment_distance(p, a, b):
    ab = b - a
    denom = ab.length_squared or 1e-12
    t = max(0.0, min(1.0, (p - a).dot(ab) / denom))
    return (p - (a + ab * t)).length


def _rest_deviation(arm_obj):
    """Max distance between pose bone heads and their rest heads."""
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm_obj.evaluated_get(dg)
    worst = 0.0
    for pb in arm_obj.pose.bones:
        rest = arm_obj.data.bones[pb.name].head_local
        posed = ev.pose.bones[pb.name].head
        worst = max(worst, (Vector(posed) - Vector(rest)).length)
    return worst


def set_world_loc(arm_obj, bone_name, world_delta):
    """Set a pose-bone location offset expressed in world axes."""
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = 'XYZ'
    rest_rot = arm_obj.data.bones[bone_name].matrix_local.to_3x3()
    pb.location = rest_rot.inverted() @ Vector(world_delta)


def _add_ik(arm_obj, pole_angle_leg=0.0, pole_angle_arm=0.0):
    for tag in ("L", "R"):
        shin = arm_obj.pose.bones[f"shin.{tag}"]
        c = shin.constraints.new('IK')
        c.name = f"IK_leg.{tag}"
        c.target = arm_obj
        c.subtarget = f"IK_foot.{tag}"
        c.pole_target = arm_obj
        c.pole_subtarget = f"Pole_knee.{tag}"
        c.chain_count = 2
        c.pole_angle = math.radians(pole_angle_leg)

        fore = arm_obj.pose.bones[f"forearm.{tag}"]
        c = fore.constraints.new('IK')
        c.name = f"IK_arm.{tag}"
        c.target = arm_obj
        c.subtarget = f"IK_hand.{tag}"
        c.pole_target = arm_obj
        c.pole_subtarget = f"Pole_elbow.{tag}"
        c.chain_count = 2
        c.pole_angle = math.radians(pole_angle_arm)


def setup_ik(arm_obj):
    """Add IK, numerically pick pole angles that keep the rest pose clean
    and bend knees/elbows the natural way."""
    best = None
    for leg_angle in (0, 90, -90, 180):
        for arm_angle in (0, 90, -90, 180):
            _add_ik(arm_obj, leg_angle, arm_angle)
            bpy.context.view_layer.update()
            dev = _rest_deviation(arm_obj)

            # knee-forward test: move left foot target forward+up (world)
            pb = arm_obj.pose.bones["IK_foot.L"]
            saved = pb.location.copy()
            set_world_loc(arm_obj, "IK_foot.L", (0, -0.12, 0.06))
            bpy.context.view_layer.update()
            dg = bpy.context.evaluated_depsgraph_get()
            ev = arm_obj.evaluated_get(dg)
            knee = Vector(ev.pose.bones["shin.L"].head)
            knee_ok = knee.y < -0.05                    # knee points forward
            pb.location = saved
            bpy.context.view_layer.update()

            # elbow-back test: rest elbow should stay behind the arm line
            elbow = Vector(arm_obj.pose.bones["forearm.L"].head)
            elbow_ok = elbow.y > 0.0

            score = dev + (0.0 if knee_ok else 10.0) + (0.0 if elbow_ok else 10.0)
            if best is None or score < best[0]:
                best = (score, leg_angle, arm_angle, dev, knee_ok, elbow_ok)

            # clear constraints for next candidate
            for bn in (f"shin.{tag}" for tag in ("L", "R")):
                for con in list(arm_obj.pose.bones[bn].constraints):
                    arm_obj.pose.bones[bn].constraints.remove(con)
            for bn in (f"forearm.{tag}" for tag in ("L", "R")):
                for con in list(arm_obj.pose.bones[bn].constraints):
                    arm_obj.pose.bones[bn].constraints.remove(con)

    _, leg_angle, arm_angle, dev, knee_ok, elbow_ok = best
    print(f"[rig] pole_angle leg={leg_angle} arm={arm_angle} "
          f"rest_dev={dev*1000:.1f}mm knee_fwd={knee_ok} elbow_back={elbow_ok}")
    _add_ik(arm_obj, leg_angle, arm_angle)
    bpy.context.view_layer.update()
    return {"leg": leg_angle, "arm": arm_angle}


# -------------------------------------------------------------- skinning

def _world_bone_segments(arm_obj):
    segs = {}
    mw = arm_obj.matrix_world
    for b in arm_obj.data.bones:
        if not b.use_deform:
            continue
        segs[b.name] = (mw @ b.head_local, mw @ b.tail_local)
    return segs


def skin_part(obj, arm_obj, bone_names):
    """Distance-based skin weights restricted to an explicit bone list.
    Run per part (before joining) so e.g. jersey shoulders stay on the
    chest instead of following the arms."""
    segs = _world_bone_segments(arm_obj)
    groups = {}
    for bn in bone_names:
        if bn not in segs:
            raise KeyError(f"skin_part: unknown deform bone {bn}")
        vg = obj.vertex_groups.get(bn) or obj.vertex_groups.new(name=bn)
        groups[bn] = vg
    mw = obj.matrix_world
    for v in obj.data.vertices:
        wco = mw @ v.co
        dists = sorted(
            (( _segment_distance(wco, *segs[bn]), bn) for bn in bone_names),
            key=lambda t: t[0])[:3]
        weights = []
        for d, bn in dists:
            weights.append((1.0 / (d + 0.01) ** 2, bn))
        total = sum(w for w, _ in weights) or 1.0
        for w, bn in weights:
            groups[bn].add([v.index], w / total, 'REPLACE')


PART_BONES = {
    "Jersey": ["hips", "spine", "chest"],
    "Hips": ["hips", "spine", "thigh.L", "thigh.R"],
    "Collar": ["chest", "neck"],
    "Neck": ["neck", "chest", "head"],
    "Head": ["head", "neck"],
    "Hair": ["head"],
    "Nose": ["head"],
    "Mouth": ["head"],
    "Logo": ["thigh.R"],
    "Wire.Main": ["chest", "spine", "hips"],
    "Wire.L": ["head", "chest"],
    "Wire.R": ["head", "chest"],
}


def part_bone_list(part_name):
    """Allowed deform bones for a part (mirrored for .R parts)."""
    if part_name in PART_BONES:
        return PART_BONES[part_name]
    for base, bones in PART_BONES.items():
        if part_name == base.replace(".L", ".R"):
            return [b.replace(".L", ".R") for b in bones]
    side = ".L" if ".L" in part_name else ".R" if ".R" in part_name else None
    if side:
        s = side[1]
        table = {
            "Leg": [f"thigh.{s}", f"shin.{s}", f"foot.{s}"],
            "Ankle": [f"shin.{s}", f"foot.{s}"],
            "Shoe": [f"foot.{s}", f"toe.{s}"],
            "Sole": [f"foot.{s}", f"toe.{s}"],
            "Toe": [f"foot.{s}", f"toe.{s}"],
            "Sleeve": ["chest", f"shoulder.{s}", f"upperarm.{s}"],
            "Cuff": [f"upperarm.{s}"],
            "ShoulderStripe": ["chest", f"shoulder.{s}", f"upperarm.{s}"],
            "Arm": [f"upperarm.{s}", f"forearm.{s}"],
            "Hand": [f"forearm.{s}", f"hand.{s}"],
            "Thumb": [f"forearm.{s}", f"hand.{s}"],
            "Ear": ["head"],
            "Eye": ["head"],
            "Brow": ["head"],
            "Earbud": ["head"],
        }
        key = part_name.split(".")[0]
        if key in table:
            return table[key]
    raise KeyError(f"no bone map for part {part_name}")


# ------------------------------------------------------------ animations

def _iter_fcurves(action):
    """Blender 5 slotted actions: layers -> strips -> channelbags -> fcurves.
    Falls back to legacy flat fcurves."""
    if hasattr(action, "fcurves") and len(action.fcurves):
        yield from action.fcurves
        return
    for layer in action.layers:
        for strip in layer.strips:
            for cb in strip.channelbags:
                yield from cb.fcurves


def _key_loc(arm_obj, bone_name, frame, world_delta):
    """Key a pose-bone location offset given in WORLD axes."""
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = 'XYZ'
    rest_rot = arm_obj.data.bones[bone_name].matrix_local.to_3x3()
    local = rest_rot.inverted() @ Vector(world_delta)
    pb.location = local
    pb.keyframe_insert(data_path="location", frame=frame)


def _key_rot(arm_obj, bone_name, frame, rx=0.0, ry=0.0, rz=0.0):
    """Key pose euler degrees (bone-local axes; spine/head bones are
    vertical so local X/Y/Z map to global X/Z/Y as expected)."""
    pb = arm_obj.pose.bones[bone_name]
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (math.radians(rx), math.radians(ry), math.radians(rz))
    pb.keyframe_insert(data_path="rotation_euler", frame=frame)


def _new_action(arm_obj, name):
    action = bpy.data.actions.new(name)
    action.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = action
    return action


def make_walk_action(arm_obj):
    """24-frame looping walk (1..25, first key == last). Limbs driven by
    IK control locations, torso/hips by FK rotations."""
    action = _new_action(arm_obj, "Walk")
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    # leg cycle in world deltas (model faces -Y, forward = -Y)
    leg_cycle = [
        (1,  (0, -0.14, 0.00)),   # contact, foot forward
        (4,  (0, -0.07, 0.00)),
        (7,  (0,  0.00, 0.00)),
        (10, (0,  0.07, 0.00)),
        (13, (0,  0.14, 0.00)),   # toe off, foot behind
        (16, (0,  0.08, 0.05)),
        (19, (0,  0.00, 0.085)),  # mid swing
        (22, (0, -0.09, 0.04)),
        (25, (0, -0.14, 0.00)),
    ]
    # arms swing opposite to the same-side leg: L uses phase as-is,
    # R is shifted half a cycle
    arm_cycle = [
        (1,  (0,  0.11, 0.00)),   # left arm back when left leg forward
        (7,  (0,  0.00, 0.012)),
        (13, (0, -0.11, 0.00)),
        (19, (0,  0.00, 0.012)),
        (25, (0,  0.11, 0.00)),
    ]

    def shift(cycle, offset):
        """Shift keys by `offset` frames, wrapping the 1..25 loop."""
        out = {}
        for f, d in cycle:
            nf = f + offset
            while nf > 25:
                nf -= 24
            out.setdefault(nf, d)     # wrap duplicates share the same value
        # keep the loop closed: frame 1 and 25 are the same phase
        if 1 not in out and 25 in out:
            out[1] = out[25]
        if 25 not in out and 1 in out:
            out[25] = out[1]
        return sorted(out.items())

    for tag, leg_off, arm_off in (("L", 0, 0), ("R", 12, 12)):
        for f, d in shift(leg_cycle, leg_off):
            _key_loc(arm_obj, f"IK_foot.{tag}", f, d)
        for f, d in shift(arm_cycle, arm_off):
            _key_loc(arm_obj, f"IK_hand.{tag}", f, d)

    # toe roll (control bone local X == global X for the foot controls),
    # right foot is half a cycle behind the left
    toe_cycle = [(1, -6), (6, 0), (13, 14), (19, 4), (25, -6)]
    for tag, off in (("L", 0), ("R", 12)):
        pb = arm_obj.pose.bones[f"IK_foot.{tag}"]
        pb.rotation_mode = 'XYZ'
        for f, rx in shift(toe_cycle, off):
            pb.rotation_euler = (math.radians(rx), 0, 0)
            pb.keyframe_insert(data_path="rotation_euler", frame=f)

    # hips: bob + weight shift + pelvis twist
    for f, dz in ((1, 0), (7, 0.02), (13, 0), (19, 0.02), (25, 0)):
        _key_loc(arm_obj, "hips", f, (0, 0, dz))
    _key_rot(arm_obj, "hips", 1, ry=4)
    _key_rot(arm_obj, "hips", 13, ry=-4)
    _key_rot(arm_obj, "hips", 25, ry=4)
    # spine lean + counter twist
    _key_rot(arm_obj, "spine", 1, rx=2, ry=-3)
    _key_rot(arm_obj, "spine", 13, rx=2, ry=3)
    _key_rot(arm_obj, "spine", 25, rx=2, ry=-3)
    _key_rot(arm_obj, "chest", 1, ry=-2)
    _key_rot(arm_obj, "chest", 13, ry=2)
    _key_rot(arm_obj, "chest", 25, ry=-2)
    # head stabilises
    _key_rot(arm_obj, "head", 1, rx=-1, ry=-1)
    _key_rot(arm_obj, "head", 13, rx=-1, ry=1)
    _key_rot(arm_obj, "head", 25, rx=-1, ry=-1)

    bpy.ops.object.mode_set(mode='OBJECT')
    _smooth_loop(action)
    print(f"[rig] Walk action: {sum(1 for _ in _iter_fcurves(action))} fcurves")
    return action


def make_idle_action(arm_obj):
    """60-frame looping idle: breathing, slow weight shift, micro sway."""
    action = _new_action(arm_obj, "Idle")
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    # breathing bob (twice per loop)
    for f, dz in ((1, 0), (16, 0.007), (31, 0), (46, 0.007), (61, 0)):
        _key_loc(arm_obj, "hips", f, (0, 0, dz))
    # slow weight shift
    for f, dx in ((1, 0), (31, 0.012), (61, 0)):
        _key_loc(arm_obj, "hips", f, (dx, 0, 0))
    _key_rot(arm_obj, "spine", 1, rx=1.5)
    _key_rot(arm_obj, "spine", 31, rx=2.6)
    _key_rot(arm_obj, "spine", 61, rx=1.5)
    _key_rot(arm_obj, "chest", 1, ry=0)
    _key_rot(arm_obj, "chest", 31, ry=1.4)
    _key_rot(arm_obj, "chest", 61, ry=0)
    _key_rot(arm_obj, "head", 1, ry=0, rx=0)
    _key_rot(arm_obj, "head", 20, ry=-3.5, rx=-1)
    _key_rot(arm_obj, "head", 45, ry=4, rx=-1.5)
    _key_rot(arm_obj, "head", 61, ry=0, rx=0)
    # hand micro sway
    for f, d in ((1, (0, 0, 0)), (31, (0, 0.015, 0.012)), (61, (0, 0, 0))):
        _key_loc(arm_obj, "IK_hand.L", f, d)
    for f, d in ((1, (0, 0, 0)), (31, (0, -0.015, 0.012)), (61, (0, 0, 0))):
        _key_loc(arm_obj, "IK_hand.R", f, d)

    bpy.ops.object.mode_set(mode='OBJECT')
    _smooth_loop(action)
    print(f"[rig] Idle action: {sum(1 for _ in _iter_fcurves(action))} fcurves")
    return action


def make_talk_action(arm_obj):
    """96-frame talking loop (1..97): conversational head gestures plus
    jaw "syllables" — irregular open/close pops with short pauses, keyed
    as world-space location deltas on the jaw bone (mouth verts)."""
    action = _new_action(arm_obj, "Talk")
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    # breathing under the speech
    for f, dz in ((1, 0), (24, 0.005), (48, 0), (72, 0.005), (97, 0)):
        _key_loc(arm_obj, "hips", f, (0, 0, dz))
    _key_rot(arm_obj, "spine", 1, rx=1.5)
    _key_rot(arm_obj, "spine", 48, rx=2.3)
    _key_rot(arm_obj, "spine", 97, rx=1.5)

    # head gestures: turns, nods, a tilt — mid-conversation cadence
    for f, rx, ry, rz in (
        (1, 0, 0, 0),
        (12, -2, -7, 0),
        (26, -1, 4, 1.5),
        (40, -3, -3, -1),
        (55, -1, 7, 0),
        (70, -2.5, -4, 1),
        (84, 1, 3, 0),
        (97, 0, 0, 0),
    ):
        _key_rot(arm_obj, "head", f, rx=rx, ry=ry, rz=rz)
    # neck follows a beat behind the head
    for f, rx, ry in ((1, 0, 0), (14, -1, -3), (42, -1, 2),
                      (70, -1, -2), (97, 0, 0)):
        _key_rot(arm_obj, "neck", f, rx=rx, ry=ry)

    # jaw syllables: dz = mouth drop in metres (0 = lips closed)
    speech = (
        (1, 0), (5, -0.007), (8, -0.002), (11, -0.008), (14, 0),
        (19, -0.006), (22, -0.008), (25, -0.001), (29, 0),
        (34, -0.007), (37, -0.003), (41, -0.008), (44, 0),
        (49, -0.005), (52, -0.008), (55, -0.002), (59, 0),
        (64, -0.007), (67, -0.004), (71, -0.008), (74, 0),
        (79, -0.006), (83, -0.008), (87, -0.002), (91, 0),
        (94, -0.005), (97, 0),
    )
    for f, dz in speech:
        # drop the jaw and ease the lips slightly forward off the face
        _key_loc(arm_obj, "jaw", f,
                 (0, -0.0012 if dz < -0.003 else 0.0, dz))

    bpy.ops.object.mode_set(mode='OBJECT')
    _smooth_loop(action)
    print(f"[rig] Talk action: {sum(1 for _ in _iter_fcurves(action))} fcurves")
    return action


def _smooth_loop(action):
    for fc in _iter_fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = 'BEZIER'
            kp.easing = 'AUTO'
