"""Speaks both scripts with Kokoro (Apache-2.0). Run inside a folder holding kokoro.onnx and voices.bin: python voice.py OUT_DIR"""
import sys
import numpy as np, soundfile as sf
from kokoro_onnx import Kokoro
k = Kokoro("kokoro.onnx", "voices.bin")
LINES = {
    "w1": ("This is how most of us work.", .95), "w2": ("You can pour A.I. on top. It runs off.", .97), "w3": ("Or, you can reshape the ground.", .93), "w4": ("Then it reaches everything you do.", .92), "w5": ("A.I. Is The Business. Learn to work A.I. native.", 1.12),
    "f1": ("One engine ran the whole floor.", .95), "f2": ("Electricity came. They swapped the engine.", 1.0), "f3": ("Then, they rebuilt the floor.", .95), "f4": ("A.I. is no different. Build around it.", .97), "f5": ("A.I. Is The Business. Learn to work A.I. native.", 1.12)}
for name, (text, speed) in LINES.items():
    a, sr = k.create(text, voice="af_heart" if name[0] == "w" else "am_michael", speed=speed, lang="en-us"); a = np.asarray(a)
    on = np.where(np.abs(a) > .01)[0]; a = a[max(0, on[0] - int(.02 * sr)):on[-1] + int(.12 * sr)]
    sf.write(f"{sys.argv[1]}/{name}.wav", a, sr); print(name, round(len(a) / sr, 2), k.tokenizer.phonemize(text, "en-us"))
