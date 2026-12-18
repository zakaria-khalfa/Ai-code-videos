# The Curve Has a Floor

A new silent, captioned draft short produced using the `Master Animation skill` archive in the repository. It turns the existing derivative lesson's equation `x² − 4x + 3` into a 39-second visual mechanism story.

## Deliverables

- `the-curve-has-a-floor-silent-draft.mp4` — 720×1280, 24 fps, silent H.264, one estimated word caption at a time.
- `the-curve-has-a-floor-voiced-draft.mp4` — voice-only review mix; no music or effects.
- `narration-draft.mp3` — selected English TTS take; `narration-paced-draft.wav` is the intermediate normalized take used by the mix script.
- `PRODUCTION_BRIEF.md` — topic check, three hooks, selected script, voice direction, character/set and shot plan, sound plan, final checklist.
- `render_short.py` and `mix_voiceover.py` — reproducible Pillow render and ffmpeg-based voice mix; word caption timing is still estimated.
- `brand.json` — project-local assumptions and selected voice ID; commercial-use permission is not confirmed.

## Render

```sh
python -m pip install -r requirements.txt
python render_short.py
```

The scripts use imageio-ffmpeg's bundled encoder. They expect DejaVu Sans fonts at `/usr/share/fonts/truetype/dejavu/`; edit the font paths in `render_short.py` if needed. After rendering, run `python mix_voiceover.py` to create the voiced review draft.

## Important production note

The voice-over is a user-selected draft take; its commercial-use permission has not been confirmed. Caption timing is estimated, not verified word alignment. Review every spoken word against the audio, confirm rights, and add only appropriately licensed sound before publication.
