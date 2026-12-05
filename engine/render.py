"""Frame loop: draw every frame, encode with ffmpeg."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from multiprocessing import Pool

from . import scenes3d as scenes
from .core import Canvas, clamp
from .look import PAL, apply_grain, background, draw_captions, grade, kicker
from .timeline import Ctx, Timeline

SCENES = {
    "s01_hook": scenes.s01_hook,
    "s02_generator": scenes.s02_generator,
    "s03_bogie": scenes.s03_bogie,
    "s04_steel": scenes.s04_steel,
    "s05_taper": scenes.s05_taper,
    "s06_brake": scenes.s06_brake,
    "s07_closing": scenes.s07_closing,
}

_BG: dict[str, object] = {}
_TL: Timeline | None = None
_CFG = {"w": 1080, "h": 1920}


def get_bg(name: str):
    if name not in _BG:
        warm = {"s07_closing": (0.5, 0.60, 0.55, 0.26),
                "s04_steel": (0.33, 0.36, 0.5, 0.08)}.get(name)
        _BG[name] = background(_CFG["w"], _CFG["h"], PAL, grid=True, warm=warm)
    return _BG[name]


def draw_frame(tl: Timeline, T: float, idx: int = 0):
    shot = tl.shot_at(T)
    st = T - shot.start
    pal = tl.spec["style"]["palette"]
    c = Canvas(tl.width, tl.height, pal["bg"])
    c.img.paste(get_bg(shot.scene), (0, 0))
    k = Ctx(shot, st, T)
    SCENES[shot.scene](c, k)

    # chrome
    fade = min(1.0, max(0.0, (tl.total - T) / 0.7))
    kicker(c, shot.label, (68, 268), alpha=0.80 * fade)

    cap = tl.caption_at(T)
    if shot.scene == "s01_hook":
        cap = None            # the hook card is the caption
    if cap is not None:
        active = -1
        for i, (_, s, e) in enumerate(cap.words):
            if T >= s:
                active = i
        a = min(1.0, (T - cap.start + 0.10) / 0.12)
        a *= min(1.0, max(0.0, (cap.end - T) / 0.12))
        words = [(w, i == active) for i, (w, _, _) in enumerate(cap.words)]
        cap_style = tl.spec["style"]["caption"]
        draw_captions(c, words, size=cap_style["size"], y=cap_style["y"],
                      max_w=cap_style.get("max_w", 880), alpha=clamp(a))

    img = c.down()
    img = grade(img)          # layer 4: one curve over mesh + type + callouts
    img = apply_grain(img, idx)  # layer 5: fixed grain plate (vignette is in the plate)
    if fade < 1.0:
        from PIL import ImageEnhance
        img = ImageEnhance.Brightness(img).enhance(0.02 + 0.98 * fade)
    return img


# ---------------------------------------------------------------- workers

def _init(episode: str):
    global _TL
    _TL = Timeline(episode)
    _CFG["w"], _CFG["h"] = _TL.width, _TL.height


def _work(args):
    idx, T, outdir = args
    img = draw_frame(_TL, T, idx)
    path = os.path.join(outdir, f"{idx:05d}.jpg")
    img.save(path, quality=93, subsampling=0)
    return idx


def render(episode: str, outdir: str, workers: int = 2, start: float = 0.0,
           end: float | None = None):
    tl = Timeline(episode)
    fps = tl.fps
    t0 = start
    t1 = tl.total if end is None else min(end, tl.total)
    frames = [(i, t0 + i / fps, outdir)
              for i in range(int(round((t1 - t0) * fps)))]
    os.makedirs(outdir, exist_ok=True)
    for f in os.listdir(outdir):
        if f.endswith(".jpg"):
            os.remove(os.path.join(outdir, f))
    t_start = time.time()
    done = 0
    with Pool(workers, initializer=_init, initargs=(episode,)) as pool:
        for _ in pool.imap_unordered(_work, frames, chunksize=4):
            done += 1
            if done % 90 == 0 or done == len(frames):
                el = time.time() - t_start
                eta = el / done * (len(frames) - done)
                print(f"  frames {done}/{len(frames)}  {el:5.1f}s  eta {eta:5.1f}s",
                      flush=True)
    return len(frames), time.time() - t_start


def ffmpeg() -> str:
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def mux_subs(mp4: str, srt: str) -> str:
    """Add the SRT as a language-tagged subtitle track, streams copied.

    ffmpeg-skill's reels audit warns when a delivery carries no tagged subtitle
    track; the reel ships its own captions rather than only a side-car file.
    """
    if not (os.path.exists(mp4) and os.path.exists(srt)):
        return mp4
    tmp = mp4.replace(".mp4", ".sub.mp4")
    cmd = [ffmpeg(), "-y", "-i", mp4, "-i", srt, "-map", "0", "-map", "1",
           "-c", "copy", "-c:s", "mov_text",
           "-metadata:s:s:0", "language=eng",
           "-metadata:s:s:0", "title=English",
           "-movflags", "+faststart", tmp]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    os.replace(tmp, mp4)
    return mp4


def encode(frames: str, audio: str | None, out: str, fps: int = 30,
           crf: int = 23, dur: float | None = None):
    cmd = [ffmpeg(), "-y", "-framerate", str(fps), "-i",
           os.path.join(frames, "%05d.jpg")]
    if audio and os.path.exists(audio):
        cmd += ["-i", audio, "-c:a", "aac", "-b:a", "192k"]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vf", "scale=out_range=tv:out_color_matrix=bt709",
            "-c:v", "libx264", "-preset", "slow", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-profile:v", "high",
            "-colorspace", "bt709", "-color_primaries", "bt709",
            "-color_trc", "bt709", "-color_range", "tv",
            "-movflags", "+faststart", "-r", str(fps), out]
    subprocess.run(cmd, check=True, capture_output=True)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--out", default="build/video_silent.mp4")
    ap.add_argument("--audio", default=None)
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--still", nargs="*", type=float, default=None,
                    help="render single frames at these times")
    ap.add_argument("--still-dir", default="build/stills")
    ap.add_argument("--crf", type=int, default=23)
    args = ap.parse_args(argv)

    tl = Timeline(args.episode)
    print(f"timeline: {len(tl.shots)} shots, {tl.total:.2f}s, "
          f"{int(tl.total * tl.fps)} frames")
    for row in tl.report():
        print("  ", row)

    if args.still:
        os.makedirs(args.still_dir, exist_ok=True)
        _init(args.episode)
        for T in args.still:
            img = draw_frame(tl, T, 0)
            p = os.path.join(args.still_dir, f"t{T:05.2f}.jpg")
            img.save(p, quality=94)
            print("  still:", p)
        return

    frames_dir = "build/frames"
    n, secs = render(args.episode, frames_dir, args.workers)
    print(f"rendered {n} frames in {secs:.0f}s ({n / secs:.2f} fps)")
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    encode(frames_dir, args.audio, args.out, fps=tl.fps, crf=args.crf)
    print("wrote", args.out)


if __name__ == "__main__":
    main()
