"""
Geometry builders for the PS2-style character.

Patterns adapted from Andrew1326/dominations blender/lib/geometry.py
(mesh_from_pydata / bmesh box / prism) extended with tapering, UV
projection and primitive helpers needed for an organic low-poly human.
"""

import math

import bmesh
import bpy
from mathutils import Matrix, Vector


def link(obj):
    bpy.context.collection.objects.link(obj)
    return obj


def mesh_from_pydata(name, vertices, faces, material=None):
    """Create a mesh object from raw vertex/face data."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    link(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def box(name, size, origin=(0.0, 0.0, 0.0), material=None):
    """Axis-aligned box via bmesh. size = (w, d, h), origin = center."""
    bm = bmesh.new()
    sx, sy, sz = size[0] / 2, size[1] / 2, size[2] / 2
    ox, oy, oz = origin
    v = [
        bm.verts.new((ox - sx, oy - sy, oz - sz)),
        bm.verts.new((ox + sx, oy - sy, oz - sz)),
        bm.verts.new((ox + sx, oy + sy, oz - sz)),
        bm.verts.new((ox - sx, oy + sy, oz - sz)),
        bm.verts.new((ox - sx, oy - sy, oz + sz)),
        bm.verts.new((ox + sx, oy - sy, oz + sz)),
        bm.verts.new((ox + sx, oy + sy, oz + sz)),
        bm.verts.new((ox - sx, oy + sy, oz + sz)),
    ]
    bm.faces.new([v[0], v[3], v[2], v[1]])
    bm.faces.new([v[4], v[5], v[6], v[7]])
    bm.faces.new([v[0], v[1], v[5], v[4]])
    bm.faces.new([v[2], v[3], v[7], v[6]])
    bm.faces.new([v[0], v[4], v[7], v[3]])
    bm.faces.new([v[1], v[2], v[6], v[5]])
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    link(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def tapered_box(name, size_bottom, size_top, z0, z1, origin=(0.0, 0.0, 0.0),
                material=None):
    """Box whose top face can differ from the bottom face (torso taper)."""
    bx, by = size_bottom[0] / 2, size_bottom[1] / 2
    tx, ty = size_top[0] / 2, size_top[1] / 2
    ox, oy, _ = origin
    verts = [
        (ox - bx, oy - by, z0), (ox + bx, oy - by, z0),
        (ox + bx, oy + by, z0), (ox - bx, oy + by, z0),
        (ox - tx, oy - ty, z1), (ox + tx, oy - ty, z1),
        (ox + tx, oy + ty, z1), (ox - tx, oy + ty, z1),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (2, 3, 7, 6),
        (0, 4, 7, 3), (1, 2, 6, 5),
    ]
    return mesh_from_pydata(name, verts, faces, material)


def cylinder(name, radius_bottom, radius_top, depth, segments=10,
             origin=(0.0, 0.0, 0.0), direction=(0.0, 0.0, 1.0),
             material=None, smooth=True):
    """Low-poly cylinder / cone oriented along `direction`."""
    bm = bmesh.new()
    d = Vector(direction).normalized()
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    bot, top = [], []
    for i in range(segments):
        a = 2 * math.pi * i / segments
        c, s = math.cos(a), math.sin(a)
        bot.append(bm.verts.new((radius_bottom * c, radius_bottom * s, -depth / 2)))
        top.append(bm.verts.new((radius_top * c, radius_top * s, depth / 2)))
    bm.faces.new(list(reversed(bot)))
    bm.faces.new(top)
    for i in range(segments):
        j = (i + 1) % segments
        bm.faces.new([bot[i], bot[j], top[j], top[i]])
    bm.normal_update()
    # simple side UVs (angle -> u, height -> v)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            u = (math.atan2(co.y, co.x) / (2 * math.pi)) + 0.5
            v = (co.z + depth / 2) / depth if depth else 0.5
            loop[uv_layer].uv = (u, v)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    link(obj)
    mat = Matrix.Translation(Vector(origin)) @ rot
    obj.matrix_world = mat
    if material:
        obj.data.materials.append(material)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def uv_sphere(name, radius, segments=12, rings=8, origin=(0.0, 0.0, 0.0),
              scale=(1.0, 1.0, 1.0), material=None, smooth=True,
              noise=0.0, noise_scale=6.0, noise_seed=0):
    """Low-poly UV sphere, optionally displaced with value noise (curly hair)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        bm, u_segments=segments, v_segments=rings, radius=radius)
    if noise > 0:
        from mathutils import noise as mnoise
        for v in bm.verts:
            p = v.co * noise_scale + Vector((noise_seed * 13.7,) * 3)
            n = mnoise.noise_vector(p).length - 0.5
            v.co += v.co.normalized() * n * noise
    bm.normal_update()
    uv_layer = bm.loops.layers.uv.new("UVMap")
    for f in bm.faces:
        for loop in f.loops:
            co = loop.vert.co
            u = math.atan2(co.y, co.x) / (2 * math.pi) + 0.5
            v = (co.z / radius + 1) / 2 if radius else 0.5
            loop[uv_layer].uv = (u, min(max(v, 0.0), 1.0))
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    link(obj)
    obj.location = origin
    obj.scale = scale
    if material:
        obj.data.materials.append(material)
    if smooth:
        for p in mesh.polygons:
            p.use_smooth = True
    return obj


def box_uv_project(mesh):
    """Project UVs of an axis-aligned box-like mesh: each face maps to 0..1
    using its two tangent axes. Guarantees vertical stripes stay vertical
    on front/side faces of the jersey."""
    if not mesh.uv_layers:
        mesh.uv_layers.new(name="UVMap")
    uv = mesh.uv_layers.active.data
    # bounding box
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    zs = [v.co.z for v in mesh.vertices]
    minx, maxx = min(xs), max(xs)
    miny, maxy = min(ys), max(ys)
    minz, maxz = min(zs), max(zs)
    rx = (maxx - minx) or 1.0
    ry = (maxy - miny) or 1.0
    rz = (maxz - minz) or 1.0
    for poly in mesh.polygons:
        n = poly.normal
        ax, ay, az = abs(n.x), abs(n.y), abs(n.z)
        for li in poly.loop_indices:
            co = mesh.vertices[mesh.loops[li].vertex_index].co
            if az >= ax and az >= ay:          # top / bottom
                u, v = (co.x - minx) / rx, (co.y - miny) / ry
            elif ax >= ay:                     # left / right faces
                u, v = (co.y - miny) / ry, (co.z - minz) / rz
            else:                              # front / back faces
                u, v = (co.x - minx) / rx, (co.z - minz) / rz
            uv[li].uv = (u, v)


def set_smooth(obj, smooth=True):
    for p in obj.data.polygons:
        p.use_smooth = smooth


def apply_transforms(obj):
    """Apply location/rotation/scale so export gets clean geometry."""
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def join_objects(objects, name):
    """Join a list of mesh objects into one object named `name`."""
    bpy.ops.object.select_all(action='DESELECT')
    for o in objects:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    joined = bpy.context.view_layer.objects.active
    joined.name = name
    joined.data.name = name
    return joined
