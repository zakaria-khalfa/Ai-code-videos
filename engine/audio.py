"""Sound: narration placed on the timeline, plus synthesised effects, mastered."""
from __future__ import annotations

import os
import subprocess
import wave

import numpy as np

from .timeline import Timeline

SR = 48000


# ---------------------------------------------------------------- dsp


def _rng(seed):
    return np.random.default_rng(seed)


def lowpass(x, cutoff, order=2):
    """Zero-phase FFT low-pass (fine for short effects)."""
    n = len(x)
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    with np.errstate(divide="ignore"):
        h = 1.0 / np.sqrt(1.0 + (f / max(cutoff, 1.0)) ** (2 * order))
    return np.fft.irfft(spec * h, n)


def highpass(x, cutoff, order=2):
    n = len(x)
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    with np.errstate(divide="ignore"):
        h = 1.0 / np.sqrt(1.0 + (max(cutoff, 1.0) / np.maximum(f, 1e-6)) ** (2 * order))
    return np.fft.irfft(spec * h, n)


def norm(x, peak=0.9):
    m = np.max(np.abs(x)) or 1.0
    return x * (peak / m)


def env_adsr(n, a=0.01, d=0.3, s=0.0, r=0.2, sustain=0.4):
    t = np.arange(n) / SR
    total = n / SR
    e = np.ones(n) * sustain
    ai = max(1, int(a * SR))
    e[:ai] = np.linspace(0, 1, ai)
    di = max(1, int(d * SR))
    di = min(di, n - ai)
    if s > 0:
        e[ai:ai + di] = np.linspace(1, sustain, di)
    else:
        e[ai:ai + di] = np.linspace(1, sustain, di)
    ri = max(1, int(r * SR))
    ri = min(ri, n)
    e[n - ri:] *= np.linspace(1, 0, ri)
    return e


def place(buf, x, at, gain=1.0, pan=0.0):
    i = int(at * SR)
    if i >= len(buf) or i + len(x) <= 0:
        return
    if i < 0:
        x = x[-i:]
        i = 0
    n = min(len(x), len(buf) - i)
    if n <= 0:
        return
    seg = x[:n] * gain
    l = np.sqrt(0.5 * (1 - pan))
    r = np.sqrt(0.5 * (1 + pan))
    buf[i:i + n, 0] += seg * l * 1.41
    buf[i:i + n, 1] += seg * r * 1.41


# ---------------------------------------------------------------- effects


def sfx(kind: str, dur: float, seed: int = 0) -> np.ndarray:
    n = max(1, int(dur * SR))
    t = np.arange(n) / SR
    rng = _rng(seed)
    if kind == "rumble":
        x = lowpass(rng.normal(0, 1, n), 90, 3)
        x += 0.6 * np.sin(2 * np.pi * 46 * t + 1.3)
        x += 0.3 * np.sin(2 * np.pi * 61 * t)
        lfo = 0.7 + 0.3 * np.sin(2 * np.pi * 0.7 * t + 0.6)
        x *= lfo
        return norm(x * env_adsr(n, 0.5, 0.4, 1, 0.7, sustain=0.75), 0.8)
    if kind == "hum":
        x = (np.sin(2 * np.pi * 60 * t) + 0.5 * np.sin(2 * np.pi * 120 * t)
             + 0.22 * np.sin(2 * np.pi * 181 * t))
        x += 0.05 * lowpass(rng.normal(0, 1, n), 400)
        x *= 0.8 + 0.2 * np.sin(2 * np.pi * 7.5 * t)
        return norm(x * env_adsr(n, 0.35, 0.3, 1, 0.5, sustain=0.8), 0.7)
    if kind == "hiss":
        x = highpass(rng.normal(0, 1, n), 2400, 2)
        x *= np.linspace(0, 1, n) ** 0.4
        x *= np.exp(-t * 2.2)
        return norm(x, 0.5)
    if kind == "whoosh":
        x = lowpass(rng.normal(0, 1, n), 1400, 2)
        x = highpass(x, 240, 2)
        e = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.6
        return norm(x * e, 0.55)
    if kind == "blip":
        x = np.sin(2 * np.pi * 1180 * t) + 0.35 * np.sin(2 * np.pi * 2360 * t)
        return norm(x * np.exp(-t * 42), 0.5)
    if kind == "impact":
        thump = np.sin(2 * np.pi * (72 - 22 * t / max(dur, 1e-3)) * t) * np.exp(-t * 9)
        click = highpass(rng.normal(0, 1, n), 900) * np.exp(-t * 55) * 0.5
        return norm(thump + click, 0.85)
    if kind == "wind":
        x = lowpass(rng.normal(0, 1, n), 900, 2)
        x = highpass(x, 150, 2)
        x *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * t)
        return norm(x, 0.5)
    if kind == "clack":
        x = np.zeros(n)
        for k in range(2):
            i = int(k * 0.085 * SR)
            m = max(1, int(0.05 * SR))
            if i + m < n:
                burst = highpass(rng.normal(0, 1, m), 1500) * np.exp(
                    -np.arange(m) / SR * 90)
                x[i:i + m] += burst
                x[i:i + m] += np.sin(2 * np.pi * 180 * np.arange(m) / SR) * np.exp(
                    -np.arange(m) / SR * 60) * 0.6
        return norm(x, 0.5)
    raise ValueError(f"unknown sfx kind: {kind}")


# ---------------------------------------------------------------- build


def resample(x, sr_from, sr_to=SR):
    if sr_from == sr_to:
        return x
    n = int(round(len(x) * sr_to / sr_from))
    return np.interp(np.linspace(0, len(x), n, endpoint=False),
                     np.arange(len(x)), x)


def build_mix(tl: Timeline) -> np.ndarray:
    total = tl.total + 0.45
    buf = np.zeros((int(total * SR), 2), dtype=np.float32)

    # narration first (span times are relative to the shot)
    voice = np.zeros((int(total * SR), 2), dtype=np.float32)
    for sh in tl.shots:
        for vo, span in sh.lines.items():
            x, sr, _ = tl.vo[vo]
            x = resample(x.astype(np.float32), sr)
            x = norm(x, 0.72)
            place(voice, x, sh.start + span.start, 1.0)
            place(buf, x, sh.start + span.start, 1.0)

    # effects and beds go to a second bus, so the voice can duck them
    bed = np.zeros_like(buf)
    for e in tl.sfx:
        d = float(e.get("dur_s", 0.8))
        g = 10 ** (float(e.get("level_db", -26)) / 20) * 2.2
        at = e["start"] + float(e.get("at_s", 0.0))
        reps = int(e.get("repeat", 1))
        every = float(e.get("every", 0.72))
        base = sum(ord(c) for c in e["kind"]) * 13
        for k in range(reps):
            x = sfx(e["kind"], d, seed=(base + k * 7) % 9999)
            place(bed, x, at + k * every, g)
            if d > 3.0:            # a long bed: -3 dB, a body and a slow tail
                g *= 0.7
                i = int(at * SR)
                n = min(len(x), len(bed) - i)
                if n > 0:
                    t = np.arange(n) / max(1, n)
                    bed[i:i + n] *= (0.45 + 0.55 * np.sin(np.pi * t) ** 0.7)[:, None]

    # a rail-joint bed under the rolling shots
    for sh in tl.shots:
        if sh.scene in ("engine_wheels", "bogie_motors", "closing"):
            level = 10 ** (-31 / 20) * 2.2
            k = 0.0
            while k < sh.dur - 0.4:
                place(bed, sfx("clack", 0.25, seed=int(k * 13) + 5),
                      sh.start + 0.5 + k, level)
                k += 0.62

    # sidechain: the voice owns the room. 30 ms attack, 380 ms release, so the
    # bed breathes back in the gaps instead of running under every line.
    env = np.abs(voice).max(axis=1)
    win = int(0.030 * SR)
    env = np.convolve(env, np.ones(win) / win, mode="same")
    thr = 0.02
    duck = np.clip(env / thr, 0, 1) ** 0.7
    rel = np.zeros_like(duck)
    r = np.exp(-1.0 / (0.38 * SR))
    acc = 0.0
    for i in range(len(duck)):        # one-pole release on the duck amount
        acc = max(duck[i], acc * r)
        rel[i] = acc
    gain = 1.0 - 0.84 * rel           # -16 dB under the voice
    buf += bed * gain[:, None]

    # gentle downward expansion under -40 dBFS: gaps get a floor, not mud
    lvl = np.sqrt((buf ** 2).mean(axis=1))
    n = int(0.020 * SR)
    lvl = np.convolve(lvl, np.ones(n) / n, mode="same") + 1e-9
    db = 20 * np.log10(lvl)
    cut_db = np.clip((-31.0 - db) * 1.10, 0.0, 42.0)   # up to 42 dB of pull
    buf *= (10 ** (-cut_db / 20))[:, None]

    # soft-knee limiter with a real ceiling: -4 dBFS peak, no sample above it
    x = buf
    knee = 0.44
    a = np.abs(x)
    over = a > knee
    x = x.copy()
    x[over] = np.tanh((a[over] - knee) / (1 - knee)) * (1 - knee) + knee
    x *= np.sign(buf)
    x = np.clip(x, -0.63, 0.63)
    return x


def write_wav(path: str, x: np.ndarray):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    y = np.clip(x, -1, 1)
    pcm = (y * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def measure(path: str) -> float:
    from .render import ffmpeg
    r = subprocess.run([ffmpeg(), "-hide_banner", "-nostats", "-i", path,
                        "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    vals = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(vals[-1]) if vals else -99.0


def finalize(src: str, dst: str, dur: float, lufs: float = -14.0):
    """Master to the target loudness, control the crest, fade, cut to picture.

    Three measured passes. loudnorm normalises; the compressor shaves the voice
    transients (that crest is why a -3 dBFS sample peak decodes as +1 dBTP on an
    AAC); the last pass spends the freed headroom on loudness with a 15 kHz
    lowpass (near-Nyquist energy is what overshoots the codec) and a limiter at
    -5.3 dBFS. Measured on the encoded file: about -1 dBTP, no clipped samples.
    """
    from .render import ffmpeg
    tmp = dst.replace(".wav", "_norm.wav")
    tmp2 = dst.replace(".wav", "_comp.wav")

    def run(args):
        r = subprocess.run([ffmpeg(), "-y"] + args, capture_output=True, text=True)
        if r.returncode != 0:
            raise RuntimeError(r.stderr[-2000:])

    master(src, tmp, lufs + 1.6)
    run(["-i", tmp, "-af",
         "acompressor=threshold=0.28:ratio=3.2:attack=8:release=140,"
         "alimiter=limit=0.562:attack=5:release=90:level=false",
         "-c:a", "pcm_s16le", tmp2])
    got = measure(tmp2)
    fade_at = max(0.0, dur - 0.7)
    gain = 0.0
    for _ in range(3):
        gain = float(np.clip(gain + (lufs - got), -12.0, 12.0))
        af = (f"volume={gain:.2f}dB,"
              "lowpass=f=15000:poles=2,"
              "alimiter=limit=0.562:attack=4:release=60:level=false,"
              f"afade=t=out:st={fade_at:.2f}:d=0.7,atrim=0:{dur:.3f}")
        run(["-i", tmp2, "-af", af, "-t", f"{dur:.3f}", "-ar", str(SR),
             "-c:a", "pcm_s16le", dst])
        got = measure(dst)
        if abs(got - lufs) <= 0.35:
            break
    return {"applied_gain_db": round(gain, 2), "final_lufs": got}


def master(src: str, dst: str, lufs: float = -14.0):
    """One-pass loudness master with ffmpeg's loudnorm."""
    from .render import ffmpeg
    cmd = [ffmpeg(), "-y", "-i", src, "-af",
           f"loudnorm=I={lufs}:TP=-2.5:LRA=11:print_format=summary",
           "-ar", str(SR), "-c:a", "pcm_s16le", dst]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-2000:])
    return r.stderr
