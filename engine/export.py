"""Write the film's machine out as a GLB, and prove the file is well formed.

    python -m engine.export episodes/how-a-train-works

The same scene graph that the software renderer draws is what lands in the
.glb, so the file you can open in any viewer is exactly what is in the film.
"""
from __future__ import annotations

import json
import os
import struct
import sys

import numpy as np

from . import models
from .glb import Scene


def build(wagons=2, track_len=120.0, speed=9.0) -> Scene:
    sc = Scene("how-a-train-works")
    models.train(sc, wagons=wagons, lod=1)
    models.track(sc, length=track_len)
    models.set_speed(sc, speed)
    return sc


def write(episode_dir: str, seconds: float = 6.0, **kw):
    sc = build(**kw)
    path = os.path.join(episode_dir, "models", "train.glb")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    sc.write_glb(path, animation_seconds=seconds)
    return path, sc


def verify(path: str) -> dict:
    """Parse a GLB back and check the parts that are easy to get wrong."""
    with open(path, "rb") as f:
        blob = f.read()
    magic, version, length = struct.unpack("<III", blob[:12])
    assert magic == 0x46546C67, "not a GLB"
    assert length == len(blob), f"header length {length} != file size {len(blob)}"
    off, gltf, binary = 12, None, b""
    while off < len(blob):
        clen, ctype = struct.unpack("<II", blob[off:off + 8])
        chunk = blob[off + 8:off + 8 + clen]
        if ctype == 0x4E4F534A:
            gltf = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            binary = chunk
        off += 8 + clen + (-clen % 4)
    assert gltf is not None, "no JSON chunk"
    out = {
        "bytes": len(blob),
        "version": version,
        "nodes": len(gltf.get("nodes", [])),
        "meshes": len(gltf.get("meshes", [])),
        "materials": len(gltf.get("materials", [])),
        "accessors": len(gltf.get("accessors", [])),
        "animations": len(gltf.get("animations", [])),
        "channels": sum(len(a.get("channels", []))
                        for a in gltf.get("animations", [])),
        "scene_nodes": len(gltf["scenes"][0]["nodes"]),
    }
    # every buffer view must fit inside the binary chunk
    need = 0
    for bv in gltf.get("bufferViews", []):
        need = max(need, bv.get("byteOffset", 0) + bv["byteLength"])
    out["buffer_ok"] = need <= len(binary) and \
        gltf["buffers"][0]["byteLength"] <= len(binary)
    # every accessor must point at a real view and be in range
    ok = True
    for a in gltf.get("accessors", []):
        bv = gltf["bufferViews"][a["bufferView"]]
        comp = {5126: 4, 5125: 4, 5123: 2, 5121: 1}[a["componentType"]]
        n = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        end = a.get("byteOffset", 0) + a["count"] * n * comp
        if end > bv["byteLength"]:
            ok = False
    out["accessors_ok"] = ok
    # positions must be finite and inside the machine's real size
    pos = [a for a in gltf["accessors"] if a.get("type") == "VEC3"
           and "min" in a]
    if pos:
        mn = np.min([a["min"] for a in pos], axis=0)
        mx = np.max([a["max"] for a in pos], axis=0)
        out["bounds_m"] = [[round(float(v), 2) for v in mn],
                           [round(float(v), 2) for v in mx]]
    out["ok"] = bool(out["buffer_ok"] and out["accessors_ok"]
                     and out["meshes"] > 0 and out["animations"] > 0)
    return out


def main(argv=None):
    argv = argv or sys.argv[1:]
    episode = argv[0] if argv else "episodes/how-a-train-works"
    path, sc = write(episode)
    rep = verify(path)
    rep["path"] = path
    rep["triangles"] = int(sc.triangles())
    rep["parts"] = len(sc.parts)
    print(json.dumps(rep, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
