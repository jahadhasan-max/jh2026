"""Cut the two narration takes in vo_src/ into lines, tighten long breaths, set the pace. Writes vo/ and prints each line's length.
The takes were generated with Seed Audio through Higgsfield."""
import os, subprocess, wave
import numpy as np
here = os.path.dirname(os.path.abspath(__file__)); SR = 24000
TAKES = {"w": ("watershed", 1.08, .18, [(.45, 5.31), (6.35, 10.40), (11.30, 12.86), (13.61, 15.30)]), "f": ("floor", 1.14, .12, [(.28, 3.08), (3.67, 6.86), (7.77, 11.95), (12.93, 15.04), (15.72, 17.56), (18.22, 20.23)])}
os.makedirs(here + "/vo", exist_ok=True)
for key, (name, pace, breath, lines) in TAKES.items():
    with wave.open(f"{here}/vo_src/{name}.wav") as w: x = np.frombuffer(w.readframes(-1), np.int16) / 32768
    for i, (a, b) in enumerate(lines, 1):
        s = x[int((a - .05) * SR):int((b + .10) * SR)].copy(); e = np.sqrt(np.convolve(s ** 2, np.ones(480) / 480, "same")); q = np.r_[0, (e < .035 * e.max()).astype(int), 0]; d = np.flatnonzero(np.diff(q)); out, at = [], 0
        for g0, g1 in zip(d[::2], d[1::2]):
            if g0 > .2 * SR and g1 < len(s) - .2 * SR and g1 - g0 > (breath + .02) * SR:
                k = int(breath * SR / 2); out.append(s[at:g0 + k]); at = g1 - k
        out.append(s[at:]); y = np.concatenate(out); f = int(.012 * SR); y[:f] *= np.linspace(0, 1, f); y[-4 * f:] *= np.linspace(1, 0, 4 * f)
        p = f"{here}/vo/{key}{i}.wav"; subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "s16le", "-ar", str(SR), "-ac", "1", "-i", "-", "-af", f"atempo={pace}", p], input=(y * 32767).astype(np.int16).tobytes(), check=True)
        with wave.open(p) as w: print(key + str(i), round(w.getnframes() / SR, 2))
