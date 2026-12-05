"""A tiny scene graph that writes real GLB files (glTF 2.0 binary).

The same graph is what the software renderer draws, so the .glb you can open in
any viewer is exactly what is in the film. Models are built in metres, Y up,
-X forward (a locomotive runs toward -X).
"""
from __future__ import annotations

import json
import math
import struct
from dataclasses import dataclass, field

import numpy as np

# ---------------------------------------------------------------- maths


def mat_trs(t=(0, 0, 0), r=(0, 0, 0), s=(1, 1, 1)) -> np.ndarray:
    """Translation * rotation(XYZ radians) * scale, as a 4x4."""
    cx, cy, cz = (math.cos(v) for v in r)
    sx, sy, sz = (math.sin(v) for v in r)
    rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    m = np.eye(4)
    m[:3, :3] = (rz @ ry @ rx) * np.array(s)[None, :]
    m[:3, 3] = t
    return m


def euler_to_quat(r) -> tuple[float, float, float, float]:
    """XYZ euler (radians) to quaternion (x, y, z, w)."""
    cx, cy, cz = (math.cos(v / 2) for v in r)
    sx, sy, sz = (math.sin(v / 2) for v in r)
    return (
        sx * cy * cz - cx * sy * sz,
        cx * sy * cz + sx * cy * sz,
        cx * cy * sz - sx * sy * cz,
        cx * cy * cz + sx * sy * sz,
    )


def normalize(v):
    n = np.linalg.norm(v)
    return v / n if n > 1e-9 else v


# ---------------------------------------------------------------- geometry


def box(w, h, d, center=(0, 0, 0)):
    x, y, z = [c / 2 for c in (w, h, d)]
    v = np.array([[-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z],
                  [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]], dtype=np.float32)
    v += np.array(center, dtype=np.float32)
    f = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6],
                  [0, 4, 5], [0, 5, 1], [3, 2, 6], [3, 6, 7],
                  [0, 3, 7], [0, 7, 4], [1, 5, 6], [1, 6, 2]], dtype=np.int32)
    return v, f


def cylinder(radius, length, seg=16, axis="x", center=(0, 0, 0), cap=True,
             r2=None):
    """A cylinder (or a cone if r2 differs) along an axis, centred on `center`."""
    r2 = radius if r2 is None else r2
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    ring_a = np.stack([np.cos(ang) * radius, np.sin(ang) * radius], axis=1)
    ring_b = np.stack([np.cos(ang) * r2, np.sin(ang) * r2], axis=1)
    h = length / 2
    verts, faces = [], []
    for i in range(seg):
        verts.append([-h, ring_a[i][0], ring_a[i][1]])
        verts.append([h, ring_b[i][0], ring_b[i][1]])
    for i in range(seg):
        a0, b0 = 2 * i, 2 * i + 1
        a1, b1 = 2 * ((i + 1) % seg), 2 * ((i + 1) % seg) + 1
        faces += [[a0, a1, b1], [a0, b1, b0]]
    if cap:
        ca = len(verts)
        verts.append([-h, 0, 0])
        cb = len(verts)
        verts.append([h, 0, 0])
        for i in range(seg):
            a0, a1 = 2 * i, 2 * ((i + 1) % seg)
            b0, b1 = 2 * i + 1, 2 * ((i + 1) % seg) + 1
            faces += [[ca, a1, a0], [cb, b0, b1]]
    v = np.array(verts, dtype=np.float32)
    if axis == "y":
        v = v[:, [1, 0, 2]]
    elif axis == "z":
        v = v[:, [1, 2, 0]]
    v += np.array(center, dtype=np.float32)
    return v, np.array(faces, dtype=np.int32)


def extrude(profile, length, axis="x", center=(0, 0, 0), closed=True):
    """Extrude a 2D profile (list of (u, v)) along an axis."""
    prof = np.asarray(profile, dtype=np.float32)
    n = len(prof)
    h = length / 2
    verts = []
    for s in (-h, h):
        for u, v in prof:
            verts.append([s, u, v])
    faces = []
    for i in range(n if closed else n - 1):
        a0, a1 = i, (i + 1) % n
        faces.append([a0, a1, n + a1])
        faces.append([a0, n + a1, n + a0])
    # cap with a fan (profiles here are convex)
    for base, flip in ((0, True), (n, False)):
        for i in range(1, n - 1):
            tri = [base, base + i, base + i + 1]
            faces.append(tri[::-1] if flip else tri)
    v = np.array(verts, dtype=np.float32)
    if axis == "y":
        v = v[:, [1, 0, 2]]
    elif axis == "z":
        v = v[:, [1, 2, 0]]
    v += np.array(center, dtype=np.float32)
    return v, np.array(faces, dtype=np.int32)


def taper_box(w0, w1, h, d, center=(0, 0, 0), nose=0.0):
    """A box whose -X end is narrower (the nose of a locomotive)."""
    x, y, z = [c / 2 for c in (w0, h, d)]
    v = np.array([
        [-x, -y, -z], [x, -y, -z], [x, y, -z], [-x, y, -z],
        [-x, -y, z], [x, -y, z], [x, y, z], [-x, y, z]], dtype=np.float32)
    # pull the nose end in and up
    for i in (0, 3, 4, 7):
        v[i, 2] *= 1 - nose
        v[i, 1] += nose * h * 0.22
    v[:4, 0] *= w1 / w0
    v += np.array(center, dtype=np.float32)
    f = np.array([[0, 1, 2], [0, 2, 3], [4, 6, 5], [4, 7, 6],
                  [0, 4, 5], [0, 5, 1], [3, 2, 6], [3, 6, 7],
                  [0, 3, 7], [0, 7, 4], [1, 5, 6], [1, 6, 2]], dtype=np.int32)
    return v, f


def revolve(profile, seg=16, axis="z", center=(0, 0, 0), closed=True):
    """Spin a 2D profile [(radius, axial), ...] around an axis — a wheel, a hub."""
    prof = np.asarray(profile, dtype=np.float64)
    n = len(prof)
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    verts = np.zeros((seg * n, 3), dtype=np.float32)
    for i, a in enumerate(ang):
        ca, sa = math.cos(a), math.sin(a)
        verts[i * n:(i + 1) * n, 0] = prof[:, 0] * ca
        verts[i * n:(i + 1) * n, 1] = prof[:, 0] * sa
        verts[i * n:(i + 1) * n, 2] = prof[:, 1]
    faces = []
    rng = range(n if closed else n - 1)
    for i in range(seg):
        j = (i + 1) % seg
        for k in rng:
            k2 = (k + 1) % n
            a0, a1 = i * n + k, i * n + k2
            b0, b1 = j * n + k, j * n + k2
            faces += [[a0, a1, b1], [a0, b1, b0]]
    if axis == "y":
        verts = verts[:, [1, 0, 2]]
    elif axis == "x":
        verts = verts[:, [2, 1, 0]]
    verts += np.array(center, dtype=np.float32)
    return verts, np.array(faces, dtype=np.int32)


def merge(shapes):
    """Concatenate (verts, faces) pairs into one mesh."""
    verts, faces, off = [], [], 0
    for v, f in shapes:
        verts.append(np.asarray(v, dtype=np.float32))
        faces.append(np.asarray(f, dtype=np.int32) + off)
        off += len(v)
    return np.concatenate(verts), np.concatenate(faces)


# ---------------------------------------------------------------- scene


@dataclass
class Part:
    name: str
    verts: np.ndarray
    faces: np.ndarray
    color: tuple = (0.55, 0.62, 0.68)
    metal: float = 0.0
    rough: float = 0.75
    t: tuple = (0.0, 0.0, 0.0)
    r: tuple = (0.0, 0.0, 0.0)
    s: tuple = (1.0, 1.0, 1.0)
    parent: str | None = None
    anim: dict | None = None       # {"axis": "x"|"y"|"z", "rate": rad/s, "phase": p}
    doublesided: bool = False
    emissive: float = 0.0
    dither: float = 0.0       # 0 solid; 0.5 = screen-door see-through (x-ray)

    def local(self, time: float = 0.0) -> np.ndarray:
        r = list(self.r)
        if self.anim:
            ax = {"x": 0, "y": 1, "z": 2}[self.anim.get("axis", "x")]
            rate = self.anim.get("rate", 0.0)
            r[ax] += rate * time + self.anim.get("phase", 0.0)
            r[ax] += self.anim.get("swing", 0.0) * math.sin(
                time * self.anim.get("freq", 1.0))
        return mat_trs(self.t, r, self.s)

    @property
    def tris(self) -> int:
        return len(self.faces)


class Scene:
    def __init__(self, name="scene"):
        self.name = name
        self.parts: list[Part] = []
        self._index: dict[str, Part] = {}

    def add(self, name, verts, faces, parent=None, **kw) -> Part:
        p = Part(name=name, verts=np.asarray(verts, dtype=np.float32),
                 faces=np.asarray(faces, dtype=np.int32), parent=parent, **kw)
        self.parts.append(p)
        self._index[name] = p
        return p

    def world(self, part: Part, time: float = 0.0) -> np.ndarray:
        chain, p = [], part
        while p is not None:
            chain.append(p)
            p = self._index.get(p.parent) if p.parent else None
        m = np.eye(4)
        for p in reversed(chain):
            m = m @ p.local(time)
        return m

    def bounds(self, time: float = 0.0):
        lo = np.array([1e9] * 3)
        hi = np.array([-1e9] * 3)
        for p in self.parts:
            w = (self.world(p, time) @ np.c_[p.verts, np.ones(len(p.verts))].T).T
            lo = np.minimum(lo, w[:, :3].min(axis=0))
            hi = np.maximum(hi, w[:, :3].max(axis=0))
        return lo, hi

    def triangles(self) -> int:
        return sum(p.tris for p in self.parts)

    # -- glTF ------------------------------------------------------
    def to_gltf(self, animation_seconds: float = 0.0, anim_fps: float = 30.0):
        buf = bytearray()
        accessors, views, meshes, nodes, materials = [], [], [], [], []
        mat_ids, node_ids = {}, {}

        def push(data: np.ndarray, target: int, comptype, type_, count,
                 minmax=False):
            while len(buf) % 4:
                buf.append(0)
            off = len(buf)
            buf.extend(data.tobytes())
            views.append({"buffer": 0, "byteOffset": off,
                          "byteLength": int(data.nbytes), "target": target})
            acc = {"bufferView": len(views) - 1, "componentType": comptype,
                   "count": int(count), "type": type_}
            if minmax:
                acc["min"] = [float(x) for x in data.min(axis=0)]
                acc["max"] = [float(x) for x in data.max(axis=0)]
            accessors.append(acc)
            return len(accessors) - 1

        # materials
        for p in self.parts:
            key = (tuple(round(c, 4) for c in p.color), p.metal, p.rough,
                   p.doublesided, p.emissive)
            if key in mat_ids:
                continue
            mat = {
                "name": f"mat{len(materials)}",
                "pbrMetallicRoughness": {
                    "baseColorFactor": [*[round(float(c), 4) for c in p.color], 1.0],
                    "metallicFactor": float(p.metal),
                    "roughnessFactor": float(p.rough),
                },
                "doubleSided": bool(p.doublesided),
            }
            if p.emissive:
                mat["emissiveFactor"] = [round(float(c) * p.emissive, 3)
                                         for c in p.color]
            mat_ids[key] = len(materials)
            materials.append(mat)

        for p in self.parts:
            normals = _vertex_normals(p.verts, p.faces)
            a_pos = push(p.verts, 34962, 5126, "VEC3", len(p.verts), minmax=True)
            a_nrm = push(normals, 34962, 5126, "VEC3", len(p.verts))
            a_idx = push(p.faces.reshape(-1).astype(np.uint32), 34963, 5125,
                         "SCALAR", p.faces.size)
            meshes.append({"name": p.name, "primitives": [{
                "attributes": {"POSITION": a_pos, "NORMAL": a_nrm},
                "indices": a_idx,
                "material": mat_ids[(tuple(round(c, 4) for c in p.color),
                                     p.metal, p.rough, p.doublesided,
                                     p.emissive)],
            }]})

        # nodes: parents before children
        order = []
        seen = set()

        def visit(p):
            if p.name in seen:
                return
            if p.parent:
                visit(self._index[p.parent])
            seen.add(p.name)
            order.append(p)

        for p in self.parts:
            visit(p)
        for i, p in enumerate(order):
            node_ids[p.name] = i
        node_list = []
        for p in order:
            n = {"name": p.name, "mesh": node_ids[p.name]}
            if any(abs(v) > 1e-6 for v in p.t):
                n["translation"] = [round(float(v), 5) for v in p.t]
            q = euler_to_quat(p.r)
            if abs(q[3] - 1) > 1e-6:
                n["rotation"] = [round(float(v), 6) for v in q]
            if any(abs(v - 1) > 1e-6 for v in p.s):
                n["scale"] = [round(float(v), 5) for v in p.s]
            node_list.append(n)
        for p in order:
            if p.parent:
                node_list[node_ids[p.parent]].setdefault("children", []).append(
                    node_ids[p.name])

        animations = []
        if animation_seconds > 0:
            frames = max(2, int(round(animation_seconds * anim_fps)) + 1)
            times = np.linspace(0, animation_seconds, frames).astype(np.float32)
            a_time = push(times, 34962, 5126, "SCALAR", len(times))
            channels, samplers = [], []
            for p in order:
                if not p.anim:
                    continue
                quats = np.array([euler_to_quat(_anim_euler(p, float(t)))
                                  for t in times], dtype=np.float32)
                a_out = push(quats, 34962, 5126, "VEC4", len(quats))
                samplers.append({"input": a_time, "output": a_out,
                                 "interpolation": "LINEAR"})
                channels.append({"sampler": len(samplers) - 1,
                                 "target": {"node": node_ids[p.name],
                                            "path": "rotation"}})
            if channels:
                animations.append({"name": "wheels", "channels": channels,
                                   "samplers": samplers})

        gltf = {
            "asset": {"version": "2.0", "generator": "ai-code-videos/engine/glb.py"},
            "scene": 0,
            "scenes": [{"name": self.name,
                        "nodes": [node_ids[p.name] for p in order
                                  if not p.parent]}],
            "nodes": node_list,
            "meshes": meshes,
            "materials": materials,
            "accessors": accessors,
            "bufferViews": views,
            "buffers": [{"byteLength": len(buf)}],
        }
        if animations:
            gltf["animations"] = animations
        return gltf, bytes(buf)

    def write_glb(self, path: str, animation_seconds: float = 0.0):
        gltf, buf = self.to_gltf(animation_seconds)
        while len(buf) % 4:
            buf += b"\x00"
        js = json.dumps(gltf, separators=(",", ":")).encode()
        while len(js) % 4:
            js += b" "
        total = 12 + 8 + len(js) + 8 + len(buf)
        out = bytearray()
        out += struct.pack("<III", 0x46546C67, 2, total)
        out += struct.pack("<II", len(js), 0x4E4F534A) + js
        out += struct.pack("<II", len(buf), 0x004E4942) + buf
        with open(path, "wb") as f:
            f.write(out)
        return path, total, gltf


def _anim_euler(p: Part, t: float):
    r = list(p.r)
    ax = {"x": 0, "y": 1, "z": 2}[p.anim.get("axis", "x")]
    r[ax] += p.anim.get("rate", 0.0) * t + p.anim.get("phase", 0.0)
    r[ax] += p.anim.get("swing", 0.0) * math.sin(t * p.anim.get("freq", 1.0))
    return r


def _vertex_normals(verts, faces):
    n = np.zeros_like(verts, dtype=np.float32)
    tri = verts[faces]
    fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    for k in range(3):
        np.add.at(n, faces[:, k], fn)
    ln = np.linalg.norm(n, axis=1, keepdims=True)
    return (n / np.maximum(ln, 1e-9)).astype(np.float32)
