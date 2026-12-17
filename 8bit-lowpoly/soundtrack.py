#!/usr/bin/env python3
"""Procedural chiptune soundtrack + SFX for the PIXO level video.

Everything is synthesized with numpy — no audio assets:
  * an original square-wave melody over a C–G–Am–F progression,
    triangle bass, noise hats and a sine kick (ducked under the voice),
  * retro SFX: coin, jump, land, bump, checkpoint/power-up arpeggios, save ding,
  * the recorded voice lines (mp3) decoded with ffmpeg and mixed in.

API:
  render_mix(total, clips, ducks, events, out_wav)
    clips  : [(start_time, mp3_path), ...]      voice lines
    ducks  : [(start, end), ...]                music-ducking windows (the voice)
    events : [(time, sfx_name), ...]            coin/jump/land/bump/powerup/ding
"""
from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np
import imageio_ffmpeg

SR = 44100
BPM = 138
EIGHTH = 60.0 / BPM / 2


def _freq(midi):
    return 440.0 * 2 ** ((midi - 69) / 12)


def _square(phase):
    return 0.72 * np.sign(np.sin(phase)) + 0.28 * np.sin(phase)


def _tri(phase):
    return (2 / np.pi) * np.arcsin(np.sin(phase) * 0.999)


def _note(midi, dur, kind="square", vol=0.2, decay=4.0):
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    f = _freq(midi)
    wave = _square(2 * np.pi * f * t) if kind == "square" else _tri(2 * np.pi * f * t)
    env = np.exp(-decay * t) * np.minimum(1, t / 0.006)
    tail = np.minimum(1, np.maximum(0, (dur - t) / 0.02))
    return (wave * vol * env * tail).astype(np.float64)


def _noise(dur, vol, decay=30.0, hp=False):
    rng = np.random.default_rng(1234)
    n = max(1, int(dur * SR))
    x = rng.standard_normal(n)
    if hp:  # crude high-pass: emphasise attacks
        x = np.diff(np.concatenate([[0], x]))
    t = np.arange(n) / SR
    return (x * vol * np.exp(-decay * t)).astype(np.float64)


def _kick(dur=0.13, vol=0.5):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 45 + 95 * np.exp(-t * 28)
    phase = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(phase) * vol * np.exp(-t * 18)).astype(np.float64)


# ------------------------------------------------------------------ music
_CHORDS = [48, 43, 45, 41]  # C3 G2 A2 F2 roots (MIDI)
_MELODY = [
    [72, 0, 76, 79, 0, 76, 74, 72],
    [74, 0, 79, 0, 83, 79, 74, 71],
    [72, 0, 76, 81, 0, 79, 76, 72],
    [74, 0, 77, 81, 0, 79, 77, 74],
    [79, 0, 76, 72, 0, 76, 79, 81],
    [79, 0, 76, 74, 0, 71, 74, 79],
    [81, 0, 79, 76, 0, 74, 76, 72],
    [74, 0, 72, 69, 0, 72, 74, 0],
]
_BASS = [0, 0, 12, 0, 7, 0, 12, 7]


def build_music(total):
    """Looping chiptune bed for `total` seconds (mono float, not yet ducked)."""
    out = np.zeros(int(total * SR) + SR)
    step = 0
    tpos = 0.0
    while tpos < total:
        bar = _MELODY[step % 8]
        root = _CHORDS[step % 4]
        for s in range(8):
            at = int(tpos * SR)
            m = bar[s]
            if m:
                seg = _note(m, EIGHTH * 0.98, "square", 0.15, decay=3.2)
                out[at:at + len(seg)] += seg
            bseg = _note(root + _BASS[s], EIGHTH * 0.95, "tri", 0.30, decay=2.6)
            out[at:at + len(bseg)] += bseg
            hat = _noise(EIGHTH * 0.5, 0.055 if s % 2 else 0.028, decay=55, hp=True)
            out[at:at + len(hat)] += hat
            if s % 2 == 0:
                k = _kick()
                out[at:at + len(k)] += k
            tpos += EIGHTH
        step += 1
    return out[:int(total * SR)]


def _duck_envelope(total, ducks, low=0.42):
    """Gain envelope: 1.0 normally, dipping to `low` under each voice line."""
    g = np.ones(int(total * SR))
    ramp = int(0.35 * SR)
    for (s, e) in ducks:
        i0, i1 = int(s * SR), int(e * SR)
        g[i0:i1] = low
        a, b = max(0, i0 - ramp), i0
        if b > a:
            g[a:b] = np.minimum(g[a:b], np.linspace(1.0, low, b - a))
        a, b = i1, min(len(g), i1 + ramp)
        if b > a:
            g[a:b] = np.minimum(g[a:b], np.linspace(low, 1.0, b - a))
    # smooth away any clicks at the joins
    k = np.ones(2001) / 2001
    return np.convolve(g, k, mode="same")


# ------------------------------------------------------------------ SFX
def _sweep(f0, f1, dur, vol=0.18, kind="square"):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = f0 * (f1 / f0) ** (t / dur)
    phase = 2 * np.pi * np.cumsum(f) / SR
    w = _square(phase) if kind == "square" else np.sin(phase)
    env = np.minimum(1, t / 0.01) * np.exp(-2.2 * t / dur)
    return (w * vol * env).astype(np.float64)


def sfx_clip(name):
    if name == "coin":
        return np.concatenate([_note(83, 0.07, "square", 0.22, decay=2),
                               _note(88, 0.42, "square", 0.20, decay=6)])
    if name == "jump":
        return _sweep(180, 760, 0.22, 0.20)
    if name == "land":
        n = int(0.12 * SR)
        t = np.arange(n) / SR
        thud = np.sin(2 * np.pi * (55 + 85 * np.exp(-t * 30)) * t) * 0.4 * np.exp(-t * 22)
        return thud + _noise(0.12, 0.10, decay=40)
    if name == "bump":
        return np.concatenate([_note(41, 0.09, "square", 0.30, decay=8), _noise(0.05, 0.12, decay=45)])
    if name == "checkpoint":
        return np.concatenate([_note(m, 0.09, "square", 0.20, decay=5) for m in (71, 76, 83)])
    if name == "powerup":
        return np.concatenate([_note(m, 0.085, "square", 0.20, decay=4)
                               for m in (60, 64, 67, 72, 76, 79, 84)])
    if name == "ding":
        n = int(1.1 * SR)
        t = np.arange(n) / SR
        tone = (np.sin(2 * np.pi * 1319 * t) * 0.20 + np.sin(2 * np.pi * 1976 * t) * 0.08) * np.exp(-t * 3.2)
        return tone.astype(np.float64)
    raise ValueError(name)


# ------------------------------------------------------------------ mixing
def _decode_voice(path):
    exe = imageio_ffmpeg.get_ffmpeg_exe()
    raw = subprocess.run(
        [exe, "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
        check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).astype(np.float64)


def render_mix(total, clips, ducks, events, out_wav):
    """Mix music (ducked under voice) + voice lines + SFX -> 16-bit stereo WAV."""
    mix = build_music(total) * 0.9
    mix *= _duck_envelope(total, ducks)

    for (start, path) in clips:
        voice = _decode_voice(path)
        peak = np.max(np.abs(voice)) or 1.0
        voice *= 0.88 / peak
        i0 = int(start * SR)
        i1 = min(len(mix), i0 + len(voice))
        mix[i0:i1] += voice[:i1 - i0]

    for (t, name) in events:
        seg = sfx_clip(name)
        i0 = int(t * SR)
        i1 = min(len(mix), i0 + len(seg))
        if i0 < len(mix):
            mix[i0:i1] += seg[:i1 - i0]

    # gentle fade-out at the very end + safety normalize
    fade = int(0.8 * SR)
    mix[-fade:] *= np.linspace(1, 0.15, fade)
    peak = np.max(np.abs(mix)) or 1.0
    if peak > 0.95:
        mix *= 0.95 / peak

    pcm = np.clip(mix * 32767, -32768, 32767).astype(np.int16)
    stereo = np.stack([pcm, pcm], axis=1)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(stereo.tobytes())
    return Path(out_wav)
