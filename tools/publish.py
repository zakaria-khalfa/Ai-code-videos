#!/usr/bin/env python3
"""Cross-post exports and the platform audit, from the finished reel.

    python tools/publish.py videos/how-a-train-works.mp4

Three deliverables beside the reel:

    4x5     a 1080x1350 centre crop for the feed, audio untouched (stream copy)
    teaser  14.4 s: the hook block, then the payoff block — both end on a
            full sentence, so nothing is cut mid-word
    cover   made by tools/thumb.py, not by this script

and two audits, both run from the skill repos that live in `skills/`:

    ffmpeg-skill    check.py --platform reels   (12 rows: container, duration,
                    aspect, fps, loudness, true peak, subtitles)
    ffmpeg-skill    look.py --tiles 3x2         (a contact sheet to look at)

ffprobe is shimmed by skills/_bin/ffprobe, because this sandbox ships only the
ffmpeg binary. Nothing here talks to the network.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from engine.render import ffmpeg  # noqa: E402

# the two blocks the teaser keeps: hook (0 -> end of s01) and payoff (s07 on)
HOOK_END = 5.92
PAYOFF_START = 53.06


def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(" ".join(args[:6]) + "\n" + r.stderr[-1200:])
    return r


def crop_4x5(src, dst):
    """1080x1350 out of a 1080x1920 frame, centred on the machine."""
    run([ffmpeg(), "-y", "-v", "error", "-i", src,
         "-vf", "crop=1080:1350:0:200,setsar=1",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21",
         "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-color_range", "tv",
         "-c:a", "copy", "-movflags", "+faststart", dst])
    return dst


def fftools(*args):
    """The other ffmpeg wrapper in skills/ (mastro) — cut and merge, lossless."""
    py = os.path.join(ROOT, ".venv", "bin", "python")
    tool = os.path.join(ROOT, "skills", "ffmpeg-skill-mastro", "scripts",
                        "fftools.py")
    env = dict(os.environ)
    env["PATH"] = os.path.join(ROOT, "skills", "_bin") + os.pathsep + env["PATH"]
    r = subprocess.run([py, tool] + list(args), capture_output=True, text=True,
                       env=env)
    if r.returncode != 0:
        raise RuntimeError(" ".join(args[:3]) + "\n" + (r.stdout + r.stderr)[-1200:])
    return r.stdout


def teaser(src, dst, total=None):
    """Hook block, then payoff block, joined on the frame grid.

    `fftools.py cut` copies packets, and a copy-cut keeps the source's start
    timestamps: the two segments concatenated into a file ffmpeg itself then
    described as "unspecified pixel format, 1.84 fps". So the join is done in
    one filter graph instead, and mastro's wrapper is used for what it does
    well here — `info`, as the independent second opinion on the numbers.
    """
    end = total or (PAYOFF_START + 8.54)
    a = "0:%.3f" % HOOK_END
    b = "%.3f:%.3f" % (PAYOFF_START, end)
    fc = (f"[0:v]trim={a},setpts=PTS-STARTPTS[v0];"
          f"[0:a]atrim={a},asetpts=PTS-STARTPTS[a0];"
          f"[0:v]trim={b},setpts=PTS-STARTPTS[v1];"
          f"[0:a]atrim={b},asetpts=PTS-STARTPTS[a1];"
          f"[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]")
    run([ffmpeg(), "-y", "-v", "error", "-i", src,
         "-filter_complex", fc, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-preset", "slow", "-crf", "21",
         "-pix_fmt", "yuv420p", "-profile:v", "high",
         "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-color_range", "tv",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", dst])
    return dst


def audit(path, out_json):
    env = dict(os.environ)
    env["PATH"] = os.path.join(ROOT, "skills", "_bin") + os.pathsep + env["PATH"]
    py = os.path.join(ROOT, ".venv", "bin", "python")
    check = os.path.join(ROOT, "skills", "ffmpeg-skill-kajisho5",
                         "scripts", "check.py")
    rep = {}
    if os.path.exists(check):
        r = subprocess.run([py, check, path, "--platform", "reels", "--json-brief"],
                           capture_output=True, text=True, env=env)
        try:
            rep = json.loads(r.stdout[r.stdout.index("{"):])
        except Exception:
            rep = {"raw": (r.stdout + r.stderr)[-1500:]}
    with open(out_json, "w") as f:
        json.dump(rep, f, indent=2)
    return rep


def main(argv):
    src = argv[1] if len(argv) > 1 else os.path.join(ROOT, "videos",
                                                     "how-a-train-works.mp4")
    base = os.path.splitext(src)[0]
    made = {}

    made["4x5"] = crop_4x5(src, base + "-4x5.mp4")
    made["teaser"] = teaser(src, base + "-teaser.mp4")
    infos = {}
    for k, p in list(made.items()):
        info = {}
        try:                       # the other wrapper's reading of the same file
            out = fftools("info", p)
            info = json.loads(out[out.index("{"):])
        except Exception as e:
            info = {"error": str(e)[-200:]}
        v = next((x for x in info.get("streams", []) if x.get("type") == "video"), {})
        f = info.get("format", {})
        infos[k] = {"duration": f.get("duration"), "size": f.get("size_bytes"),
                    "video": "%s %sx%s @ %s fps %s" % (v.get("codec"), v.get("width"),
                                                       v.get("height"), v.get("fps"),
                                                       v.get("pix_fmt"))}
        rep = audit(p, p.replace(".mp4", ".check.json"))
        rows = rep.get("checks", [])
        bad = [c["check"] for c in rows if c.get("status") == "FAIL"]
        print(f"   {k:7s} {os.path.basename(p):38s} "
              f"{'ok' if rep.get('ok') else 'FAIL ' + ','.join(bad)}")
    out = {k: os.path.basename(v) for k, v in made.items()}
    out["info"] = infos
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
