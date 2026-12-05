"""
PS2-style character assembly.

Reference: young male, short curly dark hair, green/white striped jersey
with three white shoulder stripes, dark track pants with side stripe,
chunky grey sneakers, wired earphones. A-pose, facing -Y (Blender front).

Proportions in meters (~1.75 m tall), tuned to the turnaround reference.
"""

import math

import bpy
from mathutils import Matrix, Vector

from . import geometry as g

# ------------------------------------------------------------------ rig map
# Joint positions shared between mesh building and the armature.
SHOULDER_Z = 1.42
ARM_DIR = Vector((0.5, 0.0, -math.cos(math.radians(30))))  # 30 deg A-pose
ARM_DIR.normalize()
SHOULDER_X = 0.20
ELBOW = Vector((SHOULDER_X, 0, SHOULDER_Z)) + ARM_DIR * 0.29
WRIST = ELBOW + ARM_DIR * 0.26
HIP = Vector((0.095, 0.0, 0.92))
KNEE = Vector((0.10, 0.0, 0.50))
ANKLE = Vector((0.098, 0.0, 0.09))
TOE = Vector((0.098, -0.14, 0.035))
HEAD_C = Vector((0.0, -0.005, 1.605))


def _side(sign):
    """Mirror an X-coordinate for the right side (sign=-1) or left (+1)."""
    return sign


def build_character(mats):
    """Build all body parts. Returns a list of mesh/curve objects."""
    parts = []
    add = parts.append
    S, L = -1.0, 1.0          # right side, left side (model faces -Y)

    # ---------------------------------------------------------------- torso
    jersey = g.tapered_box("Jersey", (0.36, 0.19), (0.44, 0.22),
                           0.96, 1.46, material=mats["jersey"])
    g.box_uv_project(jersey.data)          # vertical stripes stay vertical
    add(jersey)

    # hips / pelvis (track pants) — narrow enough to hide under the jersey
    # hem; a straight box keeps faces planar (no triangulation seam)
    hips = g.box("Hips", (0.33, 0.185, 0.16),
                 origin=(0, 0, 0.885), material=mats["pants"])
    # constant UV -> stripe-free region of the pants texture
    if hips.data.uv_layers:
        hips.data.uv_layers.remove(hips.data.uv_layers[0])
    uv = hips.data.uv_layers.new(name="UVMap")
    for loop in hips.data.loops:
        uv.data[loop.index].uv = (0.28, 0.45)
    add(hips)

    # --------------------------------------------------------------- legs
    for sign, tag in ((L, "L"), (S, "R")):
        # baggy track pants: wider at the hip, tapering to the ankle
        leg = g.cylinder(f"Leg.{tag}", 0.072, 0.085, 0.87, segments=10,
                         origin=(sign * 0.095, 0, 0.505),
                         material=mats["pants"])
        add(leg)

        # ankle sock/skin so no gap shows above the shoe
        ankle = g.cylinder(f"Ankle.{tag}", 0.034, 0.036, 0.07, segments=8,
                           origin=(sign * 0.098, -0.005, 0.085),
                           material=mats["skin"])
        add(ankle)

        # ---------------------------------------------------------------- shoe
        shoe = g.box(f"Shoe.{tag}", (0.105, 0.235, 0.070),
                     origin=(sign * 0.10, -0.055, 0.052),
                     material=mats["shoe"])
        add(shoe)
        sole = g.box(f"Sole.{tag}", (0.112, 0.245, 0.030),
                     origin=(sign * 0.10, -0.055, 0.015),
                     material=mats["white"])
        add(sole)
        toe = g.box(f"Toe.{tag}", (0.10, 0.055, 0.052),
                    origin=(sign * 0.10, -0.158, 0.047),
                    material=mats["grey"])
        add(toe)

    # white side stripe + logo are baked into the pants texture (cylinder UV:
    # u=0.5 -> +X outer side, u=0/1 -> -X outer side).  Small logo box:
    logo = g.box("Logo", (0.030, 0.006, 0.020),
                 origin=(-0.095, -0.084, 0.70), material=mats["white"])
    add(logo)

    # ---------------------------------------------------------------- arms
    for sign, tag in ((L, "L"), (S, "R")):
        d = Vector((sign * ARM_DIR.x, 0, ARM_DIR.z))
        shoulder = Vector((sign * SHOULDER_X, 0, SHOULDER_Z))

        # green short sleeve
        sleeve = g.cylinder(f"Sleeve.{tag}", 0.068, 0.058, 0.15, segments=10,
                            origin=shoulder + d * 0.07, direction=d,
                            material=mats["jersey"])
        add(sleeve)
        # white cuff
        cuff = g.cylinder(f"Cuff.{tag}", 0.060, 0.058, 0.032, segments=10,
                          origin=shoulder + d * 0.152, direction=d,
                          material=mats["white"])
        add(cuff)

        # three shoulder stripes (adidas style) on top of the sleeve
        up = Vector((0, 0, 1))
        up_perp = (up - d * up.dot(d)).normalized()
        side_axis = d.cross(up_perp).normalized()
        rot = Matrix((
            (side_axis.x, d.x, up_perp.x, 0),
            (side_axis.y, d.y, up_perp.y, 0),
            (side_axis.z, d.z, up_perp.z, 0),
            (0, 0, 0, 1),
        ))
        for k, off in enumerate((-0.022, 0.0, 0.022)):
            pos = shoulder + d * 0.055 + Vector((0, 1, 0)) * off \
                + up_perp * 0.064
            stripe = g.box(f"ShoulderStripe.{tag}.{k}",
                           (0.013, 0.10, 0.007), material=mats["white"])
            stripe.matrix_world = Matrix.Translation(pos) @ rot
            add(stripe)

        # bare arm from sleeve end to wrist
        arm_len = 0.40
        arm = g.cylinder(f"Arm.{tag}", 0.045, 0.036, arm_len, segments=10,
                         origin=shoulder + d * (0.13 + arm_len / 2),
                         direction=d, material=mats["skin"])
        add(arm)

        # hand (mitten) + thumb
        hand_pos = Vector((sign * WRIST.x, WRIST.y, WRIST.z)) + d * 0.05
        hand = g.uv_sphere(f"Hand.{tag}", 0.036, segments=10, rings=6,
                           origin=hand_pos, scale=(0.75, 1.0, 1.45),
                           material=mats["skin"])
        # orient long axis along the arm
        hand.rotation_mode = 'QUATERNION'
        hand.rotation_quaternion = d.to_track_quat('Z', 'Y')
        add(hand)
        thumb = g.uv_sphere(f"Thumb.{tag}", 0.016, segments=8, rings=5,
                            origin=hand_pos + Vector((0, -0.026, 0.012)),
                            scale=(0.9, 1.3, 1.0), material=mats["skin"])
        add(thumb)

    # --------------------------------------------------------------- collar
    collar = g.cylinder("Collar", 0.064, 0.062, 0.030, segments=12,
                        origin=(0, 0, 1.455), material=mats["white"])
    add(collar)

    # ----------------------------------------------------------------- neck
    neck = g.cylinder("Neck", 0.047, 0.045, 0.15, segments=10,
                      origin=(0, 0, 1.43), material=mats["skin"])
    add(neck)

    # ---------------------------------------------------------------- head
    head = g.uv_sphere("Head", 0.10, segments=14, rings=10,
                       origin=HEAD_C, scale=(0.98, 1.02, 1.10),
                       material=mats["skin"])
    add(head)

    # curly hair cap: noise-displaced sphere tucked away from the face
    hair = g.uv_sphere("Hair", 0.108, segments=14, rings=10,
                       origin=(0, 0.03, 1.645), scale=(1.04, 1.0, 0.95),
                       material=mats["hair"], smooth=False,
                       noise=0.02, noise_scale=9.0, noise_seed=42)
    add(hair)

    # tuck the front-lower hair inside the head so the face stays visible
    bpy.context.view_layer.update()      # flush matrix_world (fresh object)
    mw = hair.matrix_world
    inv = mw.inverted()
    c = HEAD_C
    for v in hair.data.vertices:
        w = mw @ v.co
        if w.z < 1.618 and w.y < -0.015:
            w = c + (w - c) * 0.80
            v.co = inv @ w
    hair.data.update()

    # ears
    for sign in (L, S):
        ear = g.uv_sphere(f"Ear.{'L' if sign > 0 else 'R'}", 0.022,
                          segments=8, rings=6,
                          origin=(sign * 0.093, 0.005, 1.595),
                          scale=(0.55, 1.0, 1.3), material=mats["skin"])
        add(ear)

    # face: eyes, brows, nose, mouth
    for sign, tag in ((L, "L"), (S, "R")):
        eye = g.uv_sphere(f"Eye.{tag}", 0.016, segments=8, rings=6,
                          origin=(sign * 0.037, -0.092, 1.612),
                          scale=(1.0, 0.5, 1.0), material=mats["dark"])
        add(eye)
        brow = g.box(f"Brow.{tag}", (0.036, 0.008, 0.008),
                     origin=(sign * 0.038, -0.096, 1.638),
                     material=mats["dark"])
        brow.rotation_euler = (0, math.radians(-sign * 6), 0)
        add(brow)
    nose = g.box("Nose", (0.020, 0.022, 0.032),
                 origin=(0, -0.104, 1.588), material=mats["skin"])
    add(nose)
    mouth = g.box("Mouth", (0.036, 0.007, 0.008),
                  origin=(0, -0.101, 1.558), material=mats["mouth"])
    add(mouth)

    # ----------------------------------------------------------- earphones
    for sign, tag in ((L, "L"), (S, "R")):
        bud = g.uv_sphere(f"Earbud.{tag}", 0.013, segments=8, rings=6,
                          origin=(sign * 0.097, -0.008, 1.596),
                          material=mats["dark"])
        add(bud)

    def wire(name, points):
        cu = bpy.data.curves.new(name, type='CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = 0.0035
        cu.bevel_resolution = 2
        cu.resolution_u = 8
        sp = cu.splines.new('BEZIER')
        sp.bezier_points.add(len(points) - 1)
        for bp, p in zip(sp.bezier_points, points):
            bp.co = Vector(p)
            bp.handle_left_type = bp.handle_right_type = 'AUTO'
        obj = bpy.data.objects.new(name, cu)
        g.link(obj)
        obj.data.materials.append(mats["wire"])
        return obj

    add(wire("Wire.L", [
        (-0.098, -0.012, 1.588), (-0.075, -0.085, 1.46),
        (-0.030, -0.118, 1.33), (0.010, -0.124, 1.22),
    ]))
    add(wire("Wire.R", [
        (0.098, -0.012, 1.588), (0.070, -0.09, 1.45),
        (0.030, -0.12, 1.30), (0.012, -0.124, 1.23),
    ]))
    add(wire("Wire.Main", [
        (0.010, -0.124, 1.22), (0.035, -0.126, 1.10),
        (0.075, -0.120, 1.00), (0.115, -0.105, 0.90),
    ]))

    # convert wires to mesh so glTF export is straightforward
    for obj in [p for p in parts if p.type == 'CURVE']:
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.convert(target='MESH')
        parts[parts.index(obj)] = bpy.context.view_layer.objects.active

    return parts
