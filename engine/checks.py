"""Checks on the finished film: the container, the sound, the frames."""
from __future__ import annotations

import json
import os
import re
import subprocess

import numpy as np
from PIL import Image

from .render import ffmpeg


def probe(path: str) -> dict:
    r = subprocess.run([ffmpeg(), "-i", path], capture_output=True, text=True)
    log = r.stderr
    out = {}
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", log)
    if m:
        out["duration_s"] = round(int(m.group(1)) * 3600 + int(m.group(2)) * 60
                                  + float(m.group(3)), 3)
    m = re.search(r"Stream .*Video: .*?(\d{2,5})x(\d{2,5})", log)
    if m:
        out["width"], out["height"] = int(m.group(1)), int(m.group(2))
    m = re.search(r"(\d+(?:\.\d+)?) fps", log)
    if m:
        out["fps"] = float(m.group(1))
    m = re.search(r"Audio: (\w+)", log)
    if m:
        out["audio_codec"] = m.group(1)
    m = re.search(r"bitrate: (\d+) kb/s", log)
    if m:
        out["bitrate_kbps"] = int(m.group(1))
    out["size_mb"] = round(os.path.getsize(path) / 1e6, 2)
    return out


def loudness(path: str) -> dict:
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path,
                        "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    log = r.stderr
    out = {}
    i = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    lra = re.findall(r"LRA:\s+(-?[\d.]+) LU", log)
    peak = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)
    if i:
        out["integrated_lufs"] = float(i[-1])
    if lra:
        out["lra"] = float(lra[-1])
    if peak:
        out["true_peak_dbfs"] = float(peak[-1])
    return out


def frame_scan(frames_dir: str, tl, step: int = 45) -> dict:
    """Look for black frames and check the caption band stays in the safe area."""
    files = sorted(f for f in os.listdir(frames_dir) if f.endswith(".jpg"))
    if not files:
        return {"frames": 0}
    means, worst = [], None
    for f in files[::step]:
        a = np.asarray(Image.open(os.path.join(frames_dir, f)).convert("L"),
                       dtype=np.float32)
        m = float(a.mean())
        means.append(m)
        if worst is None or m < worst[1]:
            worst = (f, m)
    cap_ok = all(c.start >= 0 and c.end <= tl.total + 0.01 for c in tl.captions)
    return {
        "frames": len(files),
        "sampled": len(means),
        "luma_mean": round(float(np.mean(means)), 1),
        "luma_min": round(min(means), 1),
        "darkest": worst[0] if worst else None,
        "captions_in_range": cap_ok,
        "captions": len(tl.captions),
    }


SAFE_TOP, SAFE_BOTTOM, SAFE_RIGHT = 230, 1440, 850


def caption_layout(tl) -> dict:
    """Cards must sit inside the reel safe area: y 230..1440, x < 850."""
    style = tl.spec["style"]["caption"]
    size = style["size"]
    y = style["y"]
    max_w = style.get("max_w", 920)
    # a card is at most two lines, centred, with the last line on y
    top = y - size * 1.30
    bottom = y + size * 0.26
    bad = []
    for c in tl.captions:
        chars = sum(len(w) + 1 for w, _, _ in c.words)
        if chars * size * 0.55 > max_w * 2:
            bad.append(("overlong", " ".join(w for w, _, _ in c.words)))
    return {"caption_y": y, "caption_top": round(top),
            "caption_bottom": round(bottom), "caption_max_w": max_w,
            "safe": bool(top > SAFE_TOP and bottom < SAFE_BOTTOM
                         and 540 + max_w / 2 <= SAFE_RIGHT),
            "cards": len(tl.captions), "overlong": bad}


def run(tl, video: str, frames_dir: str | None = None) -> dict:
    rep = {"video": probe(video), "audio": loudness(video),
           "captions": caption_layout(tl),
           "plan": {"duration_s": round(tl.total, 2),
                    "shots": len(tl.shots)}}
    if frames_dir and os.path.isdir(frames_dir):
        rep["frames"] = frame_scan(frames_dir, tl)
    d = rep["video"].get("duration_s")
    rep["ok"] = bool(
        d is not None and abs(d - tl.total) < 0.2
        and rep["video"].get("width") == tl.width
        and rep["video"].get("height") == tl.height
        and rep["audio"].get("integrated_lufs", -99) > -20
        and rep["captions"]["safe"]
    )
    return rep


def write(rep: dict, path: str):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w") as f:
        json.dump(rep, f, indent=2)
