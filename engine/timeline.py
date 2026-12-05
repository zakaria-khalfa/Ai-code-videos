"""Turn the narration takes into a timeline: shots, spoken words, captions."""
from __future__ import annotations

import json
import math
import os
import wave
from dataclasses import dataclass, field

import numpy as np

LEAD = 0.34      # picture arrives before the voice
GAP = 0.20       # breath between lines in one shot
TAIL = 0.46      # room after the last line of a shot


def load_wav(path: str) -> tuple[np.ndarray, int]:
    with wave.open(path) as w:
        sr = w.getframerate()
        n = w.getnframes()
        ch = w.getnchannels()
        raw = w.readframes(n)
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if ch > 1:
        x = x.reshape(-1, ch).mean(axis=1)
    return x, sr


def trim(x: np.ndarray, sr: int, thresh_db: float = -42.0, pad: float = 0.05):
    """Cut the silence the synthesiser leaves at each end."""
    env = np.abs(x)
    win = max(1, int(sr * 0.01))
    env = np.convolve(env, np.ones(win) / win, mode="same")
    thresh = 10 ** (thresh_db / 20)
    idx = np.where(env > thresh)[0]
    if len(idx) == 0:
        return x, 0.0
    a = max(0, idx[0] - int(pad * sr))
    b = min(len(x), idx[-1] + int(pad * sr))
    return x[a:b], a / sr


@dataclass
class Span:
    start: float
    end: float

    @property
    def dur(self) -> float:
        return self.end - self.start


@dataclass
class Word:
    text: str
    start: float
    end: float


@dataclass
class Shot:
    id: str
    scene: str
    label: str
    start: float
    dur: float
    lines: dict[str, Span] = field(default_factory=dict)
    words: dict[str, list[Word]] = field(default_factory=dict)
    sfx: list[dict] = field(default_factory=list)


@dataclass
class Caption:
    start: float
    end: float
    words: list[tuple[str, float, float]]


def tokenize(text: str):
    return [t for t in text.replace("  ", " ").split(" ") if t]


def word_weights(tokens):
    """Rough reading weights: longer words and punctuation take longer."""
    ws = []
    for t in tokens:
        core = t.strip(".,:;!?—-\"'")
        w = 1.0 + 0.35 * max(0, len(core) - 3) ** 0.72
        if t.endswith((",", ";")):
            w += 1.4
        if t.endswith((".", "!", "?")):
            w += 2.2
        ws.append(w)
    return ws


def spread(tokens, start: float, dur: float):
    ws = word_weights(tokens)
    total = sum(ws)
    out, t = [], start
    for tok, w in zip(tokens, ws):
        d = dur * w / total
        out.append(Word(tok, t, t + d))
        t += d
    return out


class Ctx:
    """What a scene gets to draw with: its own clock, its words, its length."""

    def __init__(self, shot: Shot, st: float, T: float, poster: bool = False):
        self.shot = shot
        self.id = shot.id
        self.st = st
        self.dur = shot.dur
        self.T = T
        self.poster = poster      # the cover render: geometry only, no chrome

    def line(self, vo: str) -> Span:
        return self.shot.lines.get(vo, Span(0.0, self.dur))

    def word(self, vo: str, token: str) -> float:
        tok = token.strip(".,:;!?—-\"'").lower()
        for w in self.shot.words.get(vo, []):
            if w.text.strip(".,:;!?—-\"'").lower() == tok:
                return w.start
        return self.line(vo).start

    def words(self, vo: str):
        return self.shot.words.get(vo, [])


def caption_cards(shot: Shot, max_words=5, max_chars=34):
    """Chunk a shot's spoken words into cards: sentences first, then length."""
    cards = []
    for vo, words in shot.words.items():
        sentences, cur = [], []
        for w in words:
            cur.append(w)
            if w.text.endswith((".", "!", "?", ":")):
                sentences.append(cur)
                cur = []
        if cur:
            sentences.append(cur)
        for sent in sentences:
            chunk = []
            for w in sent:
                trial = " ".join([c.text for c in chunk] + [w.text])
                if chunk and (len(chunk) >= max_words or len(trial) > max_chars):
                    cards.append((chunk, vo))
                    chunk = []
                chunk.append(w)
            if chunk:
                cards.append((chunk, vo))
    # rebalance: never leave a two-word orphan on its own card
    for _ in range(3):
        for i in range(len(cards) - 1):
            cur, nxt = cards[i][0], cards[i + 1][0]
            if cards[i][1] != cards[i + 1][1]:
                continue
            if len(nxt) <= 2 and len(cur) > 2 and len(nxt) < 5:
                nxt.insert(0, cur.pop())
    out = []
    for i, (words, vo) in enumerate(cards):
        start = words[0].start
        end = words[-1].end
        nxt = cards[i + 1] if i + 1 < len(cards) else None
        if nxt is not None and nxt[1] == vo and nxt[0][0].start - end < 1.2:
            end = min(end + 0.16, nxt[0][0].start - 0.02)
        else:
            end = end + 0.40
        out.append(Caption(start, end, [(w.text, w.start, w.end) for w in words]))
    return out


class Timeline:
    def __init__(self, episode_dir: str):
        self.dir = episode_dir
        with open(os.path.join(episode_dir, "short.json")) as f:
            self.spec = json.load(f)
        self.fps = self.spec["fps"]
        self.width = self.spec["width"]
        self.height = self.spec["height"]
        self.audio_dir = os.path.join(episode_dir, "audio")
        self.vo: dict[str, tuple[np.ndarray, int, float]] = {}
        for item in self.spec["vo"]:
            path = os.path.join(episode_dir, item["file"])
            x, sr = load_wav(path)
            y, _ = trim(x, sr)
            self.vo[item["id"]] = (y, sr, len(y) / sr)
        self.shots: list[Shot] = []
        self.captions: list[Caption] = []
        self.sfx: list[dict] = []
        self._build()
        self.total = self.shots[-1].start + self.shots[-1].dur

    def _build(self):
        spec = self.spec
        t = 0.0
        for sh in spec["shots"]:
            lines = [v for v in spec["vo"] if v["shot"] == sh["id"]]
            dur = LEAD + sum(self.vo[v["id"]][2] for v in lines) + \
                GAP * max(0, len(lines) - 1) + TAIL
            dur = max(dur, sh.get("min_s", 0.0))
            shot = Shot(sh["id"], sh["scene"], sh.get("label", ""), t, dur)
            tt = LEAD
            if len(lines) > 1 and sh.get("min_s", 0) > 0:
                extra = max(0.0, sh["min_s"] - dur)
                tt += extra / 2
            for v in lines:
                d = self.vo[v["id"]][2]
                shot.lines[v["id"]] = Span(tt, tt + d)
                shot.words[v["id"]] = spread(tokenize(v["text"]), tt, d)
                tt += d + GAP
            shot.sfx = [dict(e, shot=sh["id"], start=t) for e in sh.get("sfx", [])]
            self.sfx.extend(shot.sfx)
            for cap in caption_cards(shot):
                cap.start += t
                cap.end += t
                cap.words = [(w, a + t, b + t) for w, a, b in cap.words]
                self.captions.append(cap)
            self.shots.append(shot)
            t += dur

    # -- lookups ---------------------------------------------------
    def shot_at(self, T: float) -> Shot:
        for sh in self.shots:
            if T < sh.start + sh.dur:
                return sh
        return self.shots[-1]

    def caption_at(self, T: float):
        for cap in self.captions:
            if cap.start - 0.05 <= T <= cap.end:
                return cap
        return None

    def report(self):
        rows = []
        for sh in self.shots:
            spoken = sum(s.dur for s in sh.lines.values())
            rows.append({"shot": sh.id, "start": round(sh.start, 2),
                         "dur": round(sh.dur, 2), "spoken": round(spoken, 2),
                         "silent_pct": round(100 * (1 - spoken / sh.dur))})
        return rows
