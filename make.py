#!/usr/bin/env python3
"""Build one episode end to end: sound, frames, encode, side-cars, checks.

    python make.py episodes/how-a-train-works
    python make.py episodes/how-a-train-works --skip-render
    python make.py episodes/how-a-train-works --still 12.5 40
"""
from __future__ import annotations

import argparse
import json
import os
import sys

from engine import audio, checks, export, render, subs
from engine.timeline import Timeline


def build_audio(tl: Timeline, out: str) -> str:
    raw = "build/mix_raw.wav"
    audio.write_wav(raw, audio.build_mix(tl))
    rep = audio.finalize(raw, out, tl.total)
    print("   ", {k: round(v, 2) if isinstance(v, float) else v
                  for k, v in rep.items()})
    return out


def thumbnail(tl: Timeline, T: float, out: str):
    img = render.draw_frame(tl, T, 0)
    img.save(out, quality=92)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--skip-render", action="store_true")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--crf", type=int, default=23)
    ap.add_argument("--still", nargs="*", type=float, default=None)
    ap.add_argument("--outdir", default="videos")
    args = ap.parse_args(argv)

    tl = Timeline(args.episode)
    slug = tl.spec["slug"]
    print(f"== {tl.spec['title']}  ({tl.total:.1f}s, {tl.fps} fps, "
          f"{tl.width}x{tl.height})")
    for row in tl.report():
        print("   ", row)

    if args.still:
        render._init(args.episode)
        os.makedirs("build/stills", exist_ok=True)
        for T in args.still:
            p = f"build/stills/{slug}-{T:05.2f}.jpg"
            render.draw_frame(tl, T, 0).save(p, quality=94)
            print("   still:", p)
        return

    render._init(args.episode)
    os.makedirs(args.outdir, exist_ok=True)
    mp4 = os.path.join(args.outdir, f"{slug}.mp4")

    print("== model")
    glb, _scene = export.write(args.episode)
    glb_rep = export.verify(glb)
    print("   ", glb, {k: glb_rep[k] for k in ("bytes", "meshes", "channels",
                                               "ok")})

    print("== sound")
    mix = build_audio(tl, "build/mix.wav")

    if not args.skip_render:
        print("== frames")
        n, secs = render.render(args.episode, "build/frames", args.workers)

    print("== encode")
    render.encode("build/frames", mix, mp4, fps=tl.fps, crf=args.crf,
                  dur=tl.total)

    print("== side-cars")
    srt = os.path.join(args.outdir, f"{slug}.srt")
    with open(srt, "w") as f:
        f.write(subs.srt(tl.captions))
    with open(os.path.join(args.outdir, f"{slug}.vtt"), "w") as f:
        f.write(subs.vtt(tl.captions))
    render.mux_subs(mp4, srt)          # the reel carries its own captions
    thumbnail(tl, 3.4, os.path.join(args.outdir, f"{slug}-thumb.jpg"))
    with open(os.path.join(args.outdir, f"{slug}-post.json"), "w") as f:
        json.dump({"title": tl.spec["post"]["title"],
                   "description": tl.spec["post"]["description"],
                   "hashtags": tl.spec["post"]["hashtags"],
                   "duration_s": round(tl.total, 2),
                   "facts": tl.spec["facts"],
                   "captions": [{"start": round(c.start, 2),
                                 "end": round(c.end, 2),
                                 "text": " ".join(w for w, _, _ in c.words)}
                                for c in tl.captions]}, f, indent=2)

    print("== checks")
    rep = checks.run(tl, mp4, "build/frames")
    checks.write(rep, "build/checks.json")
    print(json.dumps({k: rep[k] for k in ("video", "audio", "frames", "ok")},
                     indent=2))
    if not rep["ok"]:
        print("!! checks failed — see build/checks.json")
        return 1
    print("== done:", mp4)
    return 0


if __name__ == "__main__":
    sys.exit(main())
