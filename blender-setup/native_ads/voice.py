"""Speaks both scripts with Kokoro (Apache-2.0). Run inside a folder holding kokoro.onnx and voices.bin: python voice.py OUT_DIR"""
import sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("kokoro.onnx", "voices.bin")
END = "A.I. Is The Business. Learn to work A.I. native."
LINES = {
    "w1": ("Most of us pour A.I. on top of the way we already work, and it just runs off.", 1.0), "w2": ("But reshape the ground it lands on, and it reaches everything you do.", .97), "w3": (END, 1.1),
    "f1": ("For years, one engine ran the whole floor.", 1.0), "f2": ("When electricity came, they only swapped the engine.", 1.0), "f3": ("The real change came when they rebuilt the floor around it.", 1.0), "f4": ("A.I. is that same moment.", .95), "f5": (END, 1.1)}
for name, (text, speed) in LINES.items():
    a, sr = k.create(text, voice="af_heart" if name[0] == "w" else "am_michael", speed=speed, lang="en-us"); a = np.asarray(a)
    on = np.where(np.abs(a) > .008)[0]; a = a[max(0, on[0] - int(.03 * sr)):on[-1] + int(.18 * sr)]; f = int(.02 * sr); a[:f] *= np.linspace(0, 1, f); a[-3 * f:] *= np.linspace(1, 0, 3 * f)
    sf.write(f"{sys.argv[1]}/{name}.wav", a, sr); e = np.sqrt(np.convolve(a ** 2, np.ones(960) / 960, "same")); q = np.where(e < .012)[0] / sr; gaps = [round(float(g[len(g) // 2]), 2) for g in np.split(q, np.where(np.diff(q) > .02)[0] + 1) if len(g) > .09 * sr]
    print(name, round(len(a) / sr, 2), "pauses at", gaps)
