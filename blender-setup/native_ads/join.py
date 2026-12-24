"""Melt the four states of The Floor into one shot. python join.py STATES_DIR OUT_DIR [step]"""
import os, sys
import numpy as np
from lens import read, write
src, dst = sys.argv[1], sys.argv[2]; os.makedirs(dst, exist_ok=True)
JOINS = [("1_steam", "2_motor", 80, 90, .55), ("2_motor", "3_relaid", 168, 184, .16), ("3_relaid", "4_today", 238, 250, .12)]          # from, to, first, last, flash


def frame(state, f):
    while f > 0 and not os.path.exists(f"{src}/{state}/{f:04d}.png"): f -= 1
    return read(f"{src}/{state}/{f:04d}.png")


for f in range(1, 289):
    j = next((x for x in JOINS if x[2] <= f <= x[3]), None)
    if j: t = (f - j[2] + 1) / (j[3] - j[2] + 2); k = t * t * (3 - 2 * t); a = (frame(j[0], f) ** 2.2 * (1 - k) + frame(j[1], f) ** 2.2 * k) ** (1 / 2.2) * (1 + j[4] * np.sin(np.pi * t) ** 2)
    else: a = frame("1_steam" if f < 80 else "2_motor" if f < 168 else "3_relaid" if f < 238 else "4_today", f)
    write(f"{dst}/{f:04d}.png", a)
