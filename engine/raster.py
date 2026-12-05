"""A small flat-shaded software renderer: numpy z-buffer, per-face lighting.

No GPU, no OpenGL, no browser. Enough for hard-surface machines on a dark
background: per-face Lambert with a key, a fill and a rim light, distance fog,
and the canvas' own 2x supersampling for edges.
"""
from __future__ import annotations

import math

import numpy as np
from PIL import Image

from .glb import Scene, normalize


class Camera:
    def __init__(self, eye, target, up=(0, 1, 0), fov=42.0, near=0.4):
        self.eye = np.array(eye, dtype=np.float64)
        self.target = np.array(target, dtype=np.float64)
        self.up = np.array(up, dtype=np.float64)
        self.fov = fov
        self.near = near

    def view(self) -> np.ndarray:
        z = normalize(self.eye - self.target)
        x = normalize(np.cross(self.up, z))
        y = np.cross(z, x)
        m = np.eye(4)
        m[0, :3], m[1, :3], m[2, :3] = x, y, z
        m[:3, 3] = -m[:3, :3] @ self.eye
        return m

    def moved(self, eye=None, target=None, fov=None) -> "Camera":
        c = Camera(eye if eye is not None else self.eye,
                   target if target is not None else self.target,
                   self.up, fov if fov is not None else self.fov, self.near)
        return c


class Light:
    def __init__(self, direction, color=(1.0, 1.0, 1.0), intensity=1.0):
        self.dir = normalize(np.array(direction, dtype=np.float64))
        self.color = np.array(color, dtype=np.float64)
        self.intensity = intensity


DEFAULT_LIGHTS = [
    Light((-0.45, -0.78, -0.44), (1.0, 0.97, 0.92), 1.05),   # key, high left
    Light((0.75, -0.30, -0.55), (0.50, 0.68, 0.92), 0.40),   # cool fill right
    Light((0.10, -0.20, 0.95), (1.0, 0.72, 0.34), 0.60),     # warm rim behind
]
AMBIENT = np.array([0.17, 0.20, 0.24])
SKY = np.array([0.30, 0.40, 0.50])      # bounce from the sky
GROUND_B = np.array([0.05, 0.05, 0.06])  # and from the floor


def _shade(base, normals, view_dirs, lights, metal, rough, emissive):
    """Vectorised Lambert + specular for a batch of faces."""
    up = normals[:, 1:2] * 0.5 + 0.5
    hemi = SKY[None, :] * up + GROUND_B[None, :] * (1 - up)
    col = base[None, :] * (AMBIENT[None, :] + hemi)
    spec_acc = np.zeros(len(normals))
    for L in lights:
        l = -L.dir
        ndl = np.clip(normals @ l, 0, None)
        col = col + (base[None, :] * L.intensity) * (ndl[:, None] * L.color[None, :])
        hv = l[None, :] - view_dirs
        hv /= np.maximum(np.linalg.norm(hv, axis=1, keepdims=True), 1e-9)
        s = np.clip(np.einsum("ij,ij->i", normals, hv), 0, None) ** (8 + 34 * (1 - rough))
        spec_acc += s * L.intensity
    if metal > 0 or rough < 0.6:
        col = col + (spec_acc * (0.16 + 0.34 * metal))[:, None]
    if emissive:
        col = col + base[None, :] * emissive
    return col


CHUNK = 40000.0     # split screen triangles until their bbox is this small


def _tri(X, Y, Z, col, depth, colour, W, H, dither=0.0):
    """Fill one screen triangle, splitting it when the bbox is enormous.

    A long sliver (a rail seen down its length) has a screen-sized bounding box
    but covers almost nothing; subdividing first keeps the pixel loop honest.
    """
    minx = int(max(0, math.floor(min(X))))
    maxx = int(min(W - 1, math.ceil(max(X))))
    miny = int(max(0, math.floor(min(Y))))
    maxy = int(min(H - 1, math.ceil(max(Y))))
    if minx > maxx or miny > maxy:
        return
    if (maxx - minx + 1) * (maxy - miny + 1) > CHUNK:
        # split at the edge midpoints: 1/z is linear in screen space, so this
        # reproduces the parent exactly
        m = [((X[a] + X[b]) * 0.5, (Y[a] + Y[b]) * 0.5, (Z[a] + Z[b]) * 0.5)
             for a, b in ((0, 1), (1, 2), (2, 0))]
        for tri in ((X[0], Y[0], Z[0], m[0][0], m[0][1], m[0][2],
                     m[2][0], m[2][1], m[2][2]),
                    (m[0][0], m[0][1], m[0][2], X[1], Y[1], Z[1],
                     m[1][0], m[1][1], m[1][2]),
                    (m[2][0], m[2][1], m[2][2], m[1][0], m[1][1], m[1][2],
                     X[2], Y[2], Z[2]),
                    (m[0][0], m[0][1], m[0][2], m[1][0], m[1][1], m[1][2],
                     m[2][0], m[2][1], m[2][2])):
            _tri(np.array(tri[0::3]), np.array(tri[1::3]), np.array(tri[2::3]),
                 col, depth, colour, W, H, dither)
        return
    x0, x1, x2 = X
    y0, y1, y2 = Y
    area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
    if abs(area) < 1e-9:
        return
    xs = np.arange(minx, maxx + 1) + 0.5
    ys = np.arange(miny, maxy + 1) + 0.5
    w0 = ((x1 - xs)[None, :] * (y2 - ys)[:, None] - (x2 - xs)[None, :] * (y1 - ys)[:, None]) / area
    w1 = ((x2 - xs)[None, :] * (y0 - ys)[:, None] - (x0 - xs)[None, :] * (y2 - ys)[:, None]) / area
    w2 = 1.0 - w0 - w1
    sub = depth[miny:maxy + 1, minx:maxx + 1]
    hit = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
    zz = w0 * Z[0] + w1 * Z[1] + w2 * Z[2]
    hit &= zz > sub
    if dither:
        chk = ((np.arange(miny, maxy + 1)[:, None]
                + np.arange(minx, maxx + 1)[None, :]) & 1).astype(bool)
        hit &= chk
    if not hit.any():
        return
    sub[hit] = zz[hit]
    colour[miny:maxy + 1, minx:maxx + 1][hit] = col


def render_layer(c, scene: Scene, cam: Camera, t: float = 0.0, lights=None,
                 alpha: float = 1.0, fog=None, fog_color=(0.043, 0.067, 0.09),
                 hide=None, lift=0.0, ss: int | None = None):
    """Render into a full-frame RGBA layer, ready to paste on the canvas."""
    if alpha <= 0.01:
        return None
    from .core import SS
    ss = ss or SS
    W, H = c.w * ss, c.h * ss
    lights = lights or DEFAULT_LIGHTS
    hide = hide or set()
    focal = (H / 2) / math.tan(math.radians(cam.fov) / 2)
    V = cam.view()
    eye = cam.eye

    depth = np.zeros((H, W), dtype=np.float32)   # 1/z, 0 = nothing yet
    colour = np.zeros((H, W, 3), dtype=np.uint8)

    for part in scene.parts:
        if part.name in hide or len(part.faces) == 0:
            continue
        Wm = scene.world(part, t)
        vw = (Wm @ np.c_[part.verts, np.ones(len(part.verts))].T).T[:, :3]
        vv = (V @ np.c_[vw, np.ones(len(vw))].T).T[:, :3]
        f = part.faces
        # project
        z = -vv[:, 2]
        vis = z > cam.near
        sx = np.full(len(vv), -1e6)
        sy = np.full(len(vv), -1e6)
        sx[vis] = W / 2 + (vv[vis, 0] / z[vis]) * focal
        sy[vis] = H / 2 - (vv[vis, 1] / z[vis]) * focal
        invz = np.where(vis, 1.0 / np.maximum(z, 1e-6), 0.0)

        tri = f[(vis[f[:, 0]]) & (vis[f[:, 1]]) & (vis[f[:, 2]])]
        if len(tri) == 0:
            continue
        p0, p1, p2 = vw[tri[:, 0]], vw[tri[:, 1]], vw[tri[:, 2]]
        n = np.cross(p1 - p0, p2 - p0)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        cen = (p0 + p1 + p2) / 3.0
        to_eye = eye[None, :] - cen
        facing = np.einsum("ij,ij->i", n, to_eye)
        if part.doublesided:
            n = np.where((facing < 0)[:, None], -n, n)
            keep = np.ones(len(tri), dtype=bool)
        else:
            keep = facing > 0
        tri, n, cen = tri[keep], n[keep], cen[keep]
        if len(tri) == 0:
            continue

        view_dirs = eye[None, :] - cen
        view_dirs /= np.maximum(np.linalg.norm(view_dirs, axis=1, keepdims=True),
                                1e-9)
        cols = _shade(np.array(part.color), n, view_dirs, lights, part.metal,
                      part.rough, part.emissive)
        if fog:
            a, b = fog
            dist = np.linalg.norm(cen - eye, axis=1)
            k = np.clip((dist - a) / max(1e-6, b - a), 0, 1)[:, None]
            cols = cols * (1 - k) + np.array(fog_color)[None, :] * k
        if lift:
            cols = cols + lift
        cols8 = (np.clip(cols, 0, 1) * 255).astype(np.uint8)

        X = sx[tri]
        Y = sy[tri]
        Z = invz[tri]
        cols8_all = cols8

        # vectorised screen-space cull before any per-triangle work
        xmin, xmax = X.min(1), X.max(1)
        ymin, ymax = Y.min(1), Y.max(1)
        a2 = ((X[:, 1] - X[:, 0]) * (Y[:, 2] - Y[:, 0])
              - (X[:, 2] - X[:, 0]) * (Y[:, 1] - Y[:, 0]))
        live = ((np.abs(a2) > 6.0) & (xmax > -1) & (xmin < W + 1)
                & (ymax > -1) & (ymin < H + 1))
        if not live.any():
            continue
        sel = np.nonzero(live)[0]
        X, Y, Z, cols8 = X[sel], Y[sel], Z[sel], cols8_all[sel]

        for i in range(len(sel)):
            _tri(X[i], Y[i], Z[i], cols8[i], depth, colour, W, H, part.dither)

    rgba = np.dstack([colour, ((depth > 0) * 255).astype(np.uint8)])
    if alpha < 1.0:
        rgba[:, :, 3] = (rgba[:, :, 3].astype(np.float32) * alpha).astype(np.uint8)
    return Image.fromarray(rgba, "RGBA")


def paste(c, layer):
    """Composite a rendered layer onto the canvas."""
    if layer is None:
        return
    c.img.paste(layer, (0, 0), layer)


def project(cam: Camera, point, c, ss=None):
    """World point to canvas coordinates, for labels that follow a part."""
    from .core import SS
    ss = ss or SS
    H = c.h * ss
    focal = (H / 2) / math.tan(math.radians(cam.fov) / 2)
    v = cam.view() @ np.array([*point, 1.0])
    if v[2] >= -0.05:
        return None
    return (c.w / 2 + (v[0] / -v[2]) * focal / ss,
            c.h / 2 - (v[1] / -v[2]) * focal / ss)
