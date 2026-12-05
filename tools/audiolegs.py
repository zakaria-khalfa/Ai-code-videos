#!/usr/bin/env python3
"""The three audio numbers onetake's verify_promo scores: peak dBFS, clipped samples, quiet share."""
import sys, wave, numpy as np
def legs(path):
    w = wave.open(path); sr = w.getframerate()
    x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).reshape(-1, 2) / 32767.0
    n = 4000
    rms = np.array([np.sqrt((x[i:i+n]**2).mean()) for i in range(0, len(x)-n, n)])
    db = 20*np.log10(rms + 1e-9)
    return {"peak_db": round(float(20*np.log10(np.abs(x).max()+1e-9)), 1),
            "clipped": int((np.abs(x) >= 0.999).sum()),
            "quiet_ratio": round(float((db < -40).mean()), 3),
            "median_db": round(float(np.median(db)), 1),
            "p10_db": round(float(np.percentile(db, 10)), 1),
            "p90_db": round(float(np.percentile(db, 90)), 1)}
if __name__ == "__main__":
    for p in sys.argv[1:]:
        print(p, legs(p))
