#!/usr/bin/env python3
"""Run the two outside audits on the finished reel and fold them into checks.

    python tools/oracle.py videos/how-a-train-works.mp4

    1. onetake/verify_promo.py — cadence, rest, burst, energy profile, audio
       (the oracle from skills/onetake; it is why the camera settles and why
       the mix has a ceiling).
    2. ffmpeg-skill/check.py --platform reels — the twelve delivery rows
       (duration, aspect, fps, codec, loudness, true peak, subtitle track).

Both need `ffprobe`; this sandbox ships only the ffmpeg binary, so
`skills/_bin/ffprobe` stands in (see skills/USING.md).

The result is written to build/checks.json and to the side-car next to the
video, under "audits", and printed as one table.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)


def env_with_shim():
    env = dict(os.environ)
    env["PATH"] = os.path.join(ROOT, "skills", "_bin") + os.pathsep + env["PATH"]
    return env


def onetake(video: str, tl) -> dict:
    script = os.path.join(ROOT, "skills", "onetake", "scripts", "verify_promo.py")
    if not os.path.exists(script):
        return {"ok": None, "legs": {}, "note": "skills/onetake not present"}
    shots = ",".join("%.2f" % s.start for s in tl.shots)
    r = subprocess.run([os.path.join(ROOT, ".venv", "bin", "python"), script,
                        video, "--shots", shots],
                       capture_output=True, text=True, env=env_with_shim())
    legs = {}
    for m in re.finditer(r"^\s+(PASS|WARN|FAIL)\s+(\S+)\s+(.*)$", r.stdout,
                         re.MULTILINE):
        legs[m.group(2)] = {"state": m.group(1), "detail": m.group(3).strip()}
    verdict = re.search(r"VERDICT:\s+(\w+)", r.stdout)
    return {"ok": verdict.group(1) == "PASS" if verdict else None,
            "shots": shots, "legs": legs,
            "raw_tail": r.stdout.strip().splitlines()[-8:]}


def platform(video: str) -> dict:
    script = os.path.join(ROOT, "skills", "ffmpeg-skill-kajisho5", "scripts",
                          "check.py")
    if not os.path.exists(script):
        return {"ok": None, "rows": [], "note": "skills/ffmpeg-skill not present"}
    r = subprocess.run([os.path.join(ROOT, ".venv", "bin", "python"), script,
                        video, "--platform", "reels", "--json-brief"],
                       capture_output=True, text=True, env=env_with_shim())
    try:
        rep = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:
        return {"ok": None, "rows": [], "raw": (r.stdout + r.stderr)[-800:]}
    rows = [{"check": c.get("check"), "status": c.get("status"),
             "value": c.get("value"), "expected": c.get("expected")}
            for c in rep.get("checks", [])]
    return {"ok": rep.get("ok"), "failed": rep.get("failed"),
            "warnings": rep.get("warnings"), "rows": rows}


def main(argv):
    from engine.timeline import Timeline

    video = argv[1] if len(argv) > 1 else os.path.join(
        ROOT, "videos", "how-a-train-works.mp4")
    slug = os.path.splitext(os.path.basename(video))[0]
    ep = os.path.join(ROOT, "episodes", slug)
    tl = Timeline(ep)

    one = onetake(video, tl)
    plat = platform(video)

    print(f"\n{video}\n")
    for name, d in (("onetake/verify_promo", one), ("ffmpeg-skill/check reels", plat)):
        print(f"  {name}")
        if "legs" in d:
            for k, v in d["legs"].items():
                print(f"    {v['state']:4}  {k:10} {v['detail']}")
        for row in d.get("rows", []):
            if row["status"] != "PASS":
                print(f"    {row['status']:4}  {row['check']:10} "
                      f"{row['value']}  (expected {row['expected']})")
        print(f"    -> {'ok' if d.get('ok') else 'not ok'}\n")

    rep = {}
    path = os.path.join(ROOT, "build", "checks.json")
    if os.path.exists(path):
        with open(path) as f:
            rep = json.load(f)
    rep["audits"] = {"onetake": one, "ffmpeg_reels": plat}
    with open(path, "w") as f:
        json.dump(rep, f, indent=2)
    side = os.path.join(ROOT, "videos", slug + ".checks.json")
    with open(side, "w") as f:
        json.dump(rep, f, indent=2)
    print("   wrote", os.path.relpath(side, ROOT))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
