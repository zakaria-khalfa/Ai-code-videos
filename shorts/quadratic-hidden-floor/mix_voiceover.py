#!/usr/bin/env python3
"""Make a paced, voice-only review mix and mux it with the silent draft.

Requires the same Pillow/imageio-ffmpeg requirements as render_short.py.
The word captions remain estimated and should be reviewed against the chosen take.
"""
from pathlib import Path
import subprocess
import imageio_ffmpeg

HERE = Path(__file__).resolve().parent
VIDEO_IN = HERE / "the-curve-has-a-floor-silent-draft.mp4"
VOICE_IN = HERE / "narration-draft.mp3"
VOICE_OUT = HERE / "narration-paced-draft.wav"
VIDEO_OUT = HERE / "the-curve-has-a-floor-voiced-draft.mp4"


def run(args):
    subprocess.run(args, check=True)


def main():
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    # The raw TTS take runs about 54.7 s. 1.4x puts the 143-word script near
    # 220 wpm while preserving pitch; loudnorm targets the skill's voice level.
    run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(VOICE_IN), "-vn", "-af",
        "atempo=1.4,volume=8dB,alimiter=limit=0.78:attack=5:release=50,loudnorm=I=-14:TP=-1.5:LRA=3,apad=pad_dur=0.25",
        "-ac", "1", "-ar", "44100", str(VOICE_OUT),
    ])
    # Hold the last picture briefly, keep the one-word captions visible, and
    # end on the narration. No unlicensed music or effects are added.
    run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-i", str(VIDEO_IN), "-i", str(VOICE_OUT),
        "-vf", "tpad=stop_mode=clone:stop_duration=0.4,format=yuv420p",
        "-map", "0:v:0", "-map", "1:a:0", "-shortest",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
        "-metadata", "title=The Curve Has a Floor — voiced review draft",
        "-metadata", "comment=Voice-only mix; one-word caption timings are estimates pending review",
        str(VIDEO_OUT),
    ])
    print(f"Created {VIDEO_OUT.name} ({VIDEO_OUT.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
