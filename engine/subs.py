"""Caption side-cars: SRT, VTT and the post pack."""
from __future__ import annotations


def _ts(t: float, sep: str = ",") -> str:
    h = int(t // 3600)
    m = int((t % 3600) // 60)
    s = int(t % 60)
    ms = int(round((t - int(t)) * 1000))
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{ms:03d}"


def srt(captions) -> str:
    out = []
    for i, c in enumerate(captions, 1):
        text = " ".join(w for w, _, _ in c.words)
        out.append(f"{i}\n{_ts(c.start)} --> {_ts(c.end)}\n{text}\n")
    return "\n".join(out)


def vtt(captions) -> str:
    out = ["WEBVTT", ""]
    for c in captions:
        text = " ".join(w for w, _, _ in c.words)
        out.append(f"{_ts(c.start, '.')} --> {_ts(c.end, '.')}")
        out.append(text)
        out.append("")
    return "\n".join(out)


def chunk_words(captions, per_line=32):
    """Rough character count per caption, for the pacing check."""
    return [sum(len(w) + 1 for w, _, _ in c.words) for c in captions]
