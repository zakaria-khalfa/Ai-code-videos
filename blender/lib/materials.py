"""
PS2-style materials: low-res Pillow-baked textures + Blender materials.

Texture rules (PS2 era): power-of-two sizes, 64-256px, nearest filtering,
baked vertical AO gradient, subtle fabric noise.
"""

import math
import os
import random

import bpy
from PIL import Image, ImageDraw, ImageFilter


# ---------------------------------------------------------------- textures

def _noise_layer(size, amount, seed):
    """Grayscale value-noise RGBA layer."""
    rnd = random.Random(seed)
    img = Image.new("L", (size // 4 + 1, size // 4 + 1))
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            px[x, y] = rnd.randint(0, 255)
    img = img.resize((size, size), Image.BILINEAR)
    return img.point(lambda v: int(128 + (v - 128) * amount))


def _base(size, rgb, seed, noise=0.10, ao=0.0, ao_dir="bottom"):
    """Flat color + noise + optional baked vertical AO gradient."""
    img = Image.new("RGB", (size, size), rgb)
    # noise
    n = _noise_layer(size, noise, seed)
    img = Image.blend(img, Image.merge("RGB", (n, n, n)), 0.14)
    # baked AO / gradient
    if ao > 0:
        grad = Image.new("L", (1, size))
        gp = grad.load()
        for y in range(size):
            t = y / (size - 1)
            if ao_dir == "bottom":
                f = 1.0 - ao * (1.0 - t)          # darker at bottom of UV
            else:
                f = 1.0 - ao * t
            gp[0, y] = max(0, min(255, int(255 * f)))
        grad = grad.resize((size, size))
        img = Image.composite(
            Image.new("RGB", (size, size), (0, 0, 0)), img,
            grad.point(lambda v: 255 - v))
    return img


def _jersey(size=256):
    """Green base with vertical white stripes + collar AO, like the ref."""
    img = Image.new("RGB", (size, size), (27, 132, 74))
    d = ImageDraw.Draw(img)
    # stripe pattern across U: green / white bands
    x = 0
    i = 0
    while x < size:
        w = 26 if i % 2 == 0 else 14       # wide green, narrower white
        if i % 2 == 1:
            d.rectangle([x, 0, x + w, size], fill=(232, 236, 228))
        x += w
        i += 1
    # fabric weave: fine horizontal lines
    for y in range(0, size, 4):
        d.line([(0, y), (size, y)], fill=(210, 214, 206))
    # noise
    n = _noise_layer(size, 0.9, seed=7)
    img = Image.blend(img, Image.merge("RGB", (n, n, n)), 0.10)
    # baked AO: darker near bottom hem and under arms
    grad = Image.new("L", (1, size))
    gp = grad.load()
    for y in range(size):
        t = y / (size - 1)                   # v=0 bottom in blender UV
        f = 1.0 - 0.28 * (1.0 - t) ** 1.6
        gp[0, y] = int(255 * f)
    grad = grad.resize((size, size))
    dark = Image.new("RGB", (size, size), (0, 0, 0))
    img = Image.composite(dark, img, grad.point(lambda v: 255 - v))
    return img


def _pants(size=128):
    img = _base(size, (34, 36, 46), seed=3, noise=0.35, ao=0.25)
    # side stripes: cylinder UV puts the outer leg sides at u=0/1 (-X)
    # and u=0.5 (+X) — light grey track-pant tape down both sides
    d = ImageDraw.Draw(img)
    bw = max(4, size // 26)
    stripe = (146, 150, 158)
    d.rectangle([0, 0, bw, size], fill=stripe)
    d.rectangle([size - bw, 0, size, size], fill=stripe)
    d.rectangle([size // 2 - bw // 2, 0, size // 2 + bw // 2, size],
                fill=stripe)
    return img


def _skin(size=64):
    img = _base(size, (196, 148, 108), seed=11, noise=0.30, ao=0.10)
    return img


def _hair(size=64):
    img = _base(size, (46, 34, 26), seed=5, noise=0.85)
    # clumpy curls
    d = ImageDraw.Draw(img)
    rnd = random.Random(99)
    for _ in range(140):
        x, y = rnd.randrange(size), rnd.randrange(size)
        r = rnd.randint(1, 3)
        c = rnd.choice([(60, 44, 32), (32, 24, 18), (72, 54, 40)])
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
    return img


def _shoe(size=64):
    return _base(size, (148, 150, 148), seed=17, noise=0.5, ao=0.15)


def generate_textures(out_dir):
    """Write all PS2 textures to out_dir; returns {name: path}."""
    os.makedirs(out_dir, exist_ok=True)
    specs = {
        "jersey": _jersey(256),
        "pants": _pants(128),
        "skin": _skin(64),
        "hair": _hair(64),
        "shoe": _shoe(64),
    }
    paths = {}
    for name, img in specs.items():
        p = os.path.join(out_dir, f"ps2_{name}.png")
        img.save(p, optimize=True)
        paths[name] = p
    return paths


# ---------------------------------------------------------------- materials

def _image_material(name, path, roughness=0.95):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.1
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    tex.interpolation = 'Closest'          # PS2 / N64-era crisp texels
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _color_material(name, rgb, roughness=0.95):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.1
    return mat


def build_materials(tex_dir):
    """Create all character materials; textures generated into tex_dir."""
    paths = generate_textures(tex_dir)
    return {
        "skin": _image_material("MAT_skin", paths["skin"]),
        "hair": _image_material("MAT_hair", paths["hair"]),
        "jersey": _image_material("MAT_jersey", paths["jersey"]),
        "pants": _image_material("MAT_pants", paths["pants"]),
        "shoe": _image_material("MAT_shoe", paths["shoe"]),
        "white": _color_material("MAT_white", (0.92, 0.93, 0.90)),
        "grey": _color_material("MAT_grey", (0.72, 0.74, 0.75)),
        "navy": _color_material("MAT_navy", (0.10, 0.11, 0.15)),
        "dark": _color_material("MAT_dark", (0.045, 0.04, 0.04)),
        "mouth": _color_material("MAT_mouth", (0.35, 0.16, 0.13)),
        "wire": _color_material("MAT_wire", (0.03, 0.03, 0.03), 0.6),
    }
