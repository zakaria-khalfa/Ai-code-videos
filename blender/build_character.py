#!/usr/bin/env python3
"""
Build the PS2-style character: mesh + rig + textures + animations,
save the .blend and export a game-ready GLB.

Run headless (bpy module):   python blender/build_character.py
Or inside Blender:           blender --background --python blender/build_character.py

Pipeline patterns follow Andrew1326/dominations (procedural unit builds,
Blender 5 slotted-action fcurve access) and the 3d-modeling skill
(clean quads, applied transforms, UVs that follow the silhouette).
"""

import json
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import bpy  # noqa: E402

from lib import character, geometry, materials, rig  # noqa: E402

ASSETS = os.path.join(ROOT, "assets")
TEX_DIR = os.path.join(ASSETS, "textures")
BLEND_PATH = os.path.join(ASSETS, "character.blend")
GLB_PATH = os.path.join(ASSETS, "character.glb")


def _clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images,
                  bpy.data.curves, bpy.data.armatures, bpy.data.actions):
        for item in list(block):
            block.remove(item)


def _filter_kwargs(op, kwargs):
    """Drop kwargs the operator does not support (version drift)."""
    props = op.get_rna_type().properties.keys()
    return {k: v for k, v in kwargs.items() if k in props}


def export_glb(path, objects):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    kwargs = dict(
        filepath=path,
        export_format='GLB',
        use_selection=True,
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_skins=True,
        export_yup=True,
        export_apply=False,
        export_cameras=False,
        export_lights=False,
        export_extras=False,
        export_materials='EXPORT',
        export_texture_dir='',
    )
    bpy.ops.export_scene.gltf(**_filter_kwargs(bpy.ops.export_scene.gltf, kwargs))
    print(f"[build] exported {path}")


def _mouth_to_jaw(parts):
    """Move every mouth vertex from the head group to the jaw group so the
    Talk action can open/close the lips (anatomy: jaw pivots at the ear)."""
    mouth = next((p for p in parts if p.name == "Mouth"), None)
    assert mouth is not None, "Mouth part missing"
    jaw = mouth.vertex_groups.new(name="jaw")
    head = mouth.vertex_groups.get("head")
    n = 0
    for v in mouth.data.vertices:
        jaw.add([v.index], 1.0, "REPLACE")
        if head:
            head.remove([v.index])
        n += 1
    print(f"[build] jaw weights: {n} mouth verts (head -> jaw)")
    assert n >= 6, f"jaw rebind found only {n} verts"


def validate_for_export(char, arm):
    """Pre-export validation per the 3d-modeling skill (validations.md):
    applied transforms, consistent normals, no n-gons, power-of-two
    textures, sane asset naming."""
    import bmesh

    issues = []

    # unapplied-transforms-export: identity transforms at export time
    for ob in (char, arm):
        if any(abs(s - 1.0) > 1e-6 for s in ob.scale):
            issues.append(f"{ob.name}: scale not applied {tuple(ob.scale)}")
        if any(abs(a) > 1e-6 for a in ob.rotation_euler):
            issues.append(f"{ob.name}: rotation not applied")
    if any(abs(p) > 1e-6 for p in char.location):
        issues.append(f"PS2_Hero: location not applied {tuple(char.location)}")

    # missing-normals-recalculation + no-ngon-check
    bm = bmesh.new()
    bm.from_mesh(char.data)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    ngons = [f for f in bm.faces if len(f.verts) > 4]
    if ngons:
        bmesh.ops.triangulate(bm, faces=ngons)
        print(f"[validate] triangulated {len(ngons)} n-gons")
    nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
    bm.to_mesh(char.data)
    bm.free()
    char.data.update()
    if nonmanifold:
        # report-only: open edges are intentional in a stylized low-poly build
        print(f"[validate] {nonmanifold} non-manifold edges (report-only)")

    # non-power-of-two-textures
    for img in bpy.data.images:
        w, h = img.size
        if w and h and (w & (w - 1) or h & (h - 1)):
            issues.append(f"non-power-of-two texture {img.name}: {w}x{h}")

    # invalid-asset-naming (basename must be [A-Za-z0-9_.-])
    import re
    for p in (BLEND_PATH, GLB_PATH):
        if not re.fullmatch(r"[A-Za-z0-9_.\-]+", os.path.basename(p)):
            issues.append(f"invalid asset name: {p}")

    if issues:
        raise SystemExit("[validate] FAILED:\n  " + "\n  ".join(issues))
    print("[validate] export checks OK "
          "(transforms / normals / n-gons / POT textures / naming)")


def inspect_glb(path):
    """Parse the GLB JSON chunk and report meshes / skins / animations."""
    with open(path, "rb") as f:
        magic, version, _length = struct.unpack("<4sII", f.read(12))
        assert magic == b"glTF", "not a GLB file"
        chunk_len, chunk_type = struct.unpack("<II", f.read(8))
        assert chunk_type == 0x4E4F534A, "first chunk is not JSON"
        gltf = json.loads(f.read(chunk_len))
    meshes = gltf.get("meshes", [])
    prims = sum(len(m.get("primitives", [])) for m in meshes)
    tris = 0
    for m in meshes:
        for p in m["primitives"]:
            if "indices" in p:
                tris += gltf["accessors"][p["indices"]]["count"] // 3
    skins = gltf.get("skins", [])
    anims = [a.get("name", "?") for a in gltf.get("animations", [])]
    joints = len(skins[0].get("joints", [])) if skins else 0
    print(f"[verify] GLB: {len(meshes)} mesh(es), {prims} primitive(s), "
          f"{tris} tris, skin joints={joints}, animations={anims}")
    assert meshes, "GLB has no meshes"
    assert skins, "GLB has no skin"
    assert joints >= 20, f"too few joints: {joints}"
    assert {"Walk", "Idle", "Talk"} <= set(anims), f"missing animations: {anims}"
    return {"tris": tris, "joints": joints, "animations": anims}


def verify_rig(arm_obj):
    """Numeric sanity checks on the IK rig."""
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()

    dev = rig._rest_deviation(arm_obj)
    print(f"[verify] rest deviation: {dev*1000:.1f} mm")
    # ~1cm at the elbows is the best pole-angle fit for a straight A-pose
    # arm; visually negligible.
    assert dev < 0.015, f"rest pose distorted by IK: {dev:.3f} m"

    # knee bends forward when the left foot target moves forward
    pb = arm_obj.pose.bones["IK_foot.L"]
    saved = pb.location.copy()
    rig.set_world_loc(arm_obj, "IK_foot.L", (0, -0.12, 0.06))
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = arm_obj.evaluated_get(dg)
    knee = ev.pose.bones["shin.L"].head
    foot = ev.pose.bones["IK_foot.L"].head
    print(f"[verify] knee.y={knee.y:.3f} foot=({foot.x:.2f},{foot.y:.2f},"
          f"{foot.z:.2f})")
    assert knee.y < -0.04, "knee does not bend forward"
    pb.location = saved
    bpy.context.view_layer.update()
    print("[verify] rig OK")


def main():
    os.makedirs(TEX_DIR, exist_ok=True)
    os.makedirs(os.path.join(ASSETS, "previews"), exist_ok=True)

    _clean_scene()

    print("== materials / textures ==")
    mats = materials.build_materials(TEX_DIR)

    print("== character mesh ==")
    parts = character.build_character(mats)

    print("== armature ==")
    arm = rig.build_armature()

    print("== skinning (per part, pre-join) ==")
    for p in parts:
        if p.type != "MESH":
            continue
        rig.skin_part(p, arm, rig.part_bone_list(p.name))

    print("== jaw weights (mouth -> jaw bone) ==")
    _mouth_to_jaw(parts)

    print("== join ==")
    mesh_parts = [p for p in parts if p.type == "MESH"]
    char = geometry.join_objects(mesh_parts, "PS2_Hero")
    geometry.apply_transforms(char)
    char.parent = arm
    mod = char.modifiers.new("Armature", 'ARMATURE')
    mod.object = arm

    print("== IK + widgets ==")
    rig.setup_ik(arm)
    rig._add_widgets(arm)
    verify_rig(arm)

    print("== animations ==")
    rig.make_walk_action(arm)
    rig.make_idle_action(arm)
    rig.make_talk_action(arm)
    arm.animation_data.action = None

    # reset pose to rest — keyframing leaves the last keyed values on the
    # bones even after the action is detached
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    bpy.ops.pose.select_all(action='SELECT')
    bpy.ops.pose.transforms_clear()
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.context.view_layer.update()
    dev = rig._rest_deviation(arm)
    print(f"[build] pose reset, deviation {dev*1000:.1f} mm")
    assert dev < 0.015, f"pose did not return to rest: {dev:.3f} m"

    print("== pre-export validation ==")
    validate_for_export(char, arm)

    tris = len(char.data.polygons)
    print(f"[build] PS2_Hero: {len(char.data.vertices)} verts, {tris} tris, "
          f"{len(char.data.materials)} materials, "
          f"{len([b for b in arm.data.bones if b.use_deform])} deform bones")

    print("== save blend ==")
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    print(f"[build] saved {BLEND_PATH}")

    print("== export GLB ==")
    export_glb(GLB_PATH, [char, arm])
    stats = inspect_glb(GLB_PATH)

    print("\nBUILD OK:", json.dumps(stats))


if __name__ == "__main__":
    main()
