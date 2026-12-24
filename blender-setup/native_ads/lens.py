"""The lens leaves the water: a waterline slides down the glass, then a few drops run off.
python lens.py IN_DIR OUT_DIR SURFACE_FRAME   (writes only the frames it changes)"""
import os, subprocess, sys
from multiprocessing import Pool
import numpy as np


def read(p):
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip().split(","))
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32)


def write(p, a):
    h, w, _ = a.shape
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", p], input=np.clip(a + .5, 0, 255).astype(np.uint8).tobytes(), check=True)


def between(src, t):
    i, u = int(t), t - int(t); a = read(f"{src}/{i:04d}.png")
    return a if u < .02 else a * (1 - u) + read(f"{src}/{i + 1:04d}.png") * u


def shift(a, dx, dy):
    h, w, _ = a.shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32); sx, sy = np.clip(X + dx, 0, w - 1.001), np.clip(Y + dy, 0, h - 1.001)
    x0, y0 = sx.astype(int), sy.astype(int); fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
    return (a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy


def one(job):
    src, dst, S, f = job; under = over = None
    # both sides of the waterline keep moving: the underwater side slows to a stop just before the cut, the air side eases up from slow to full speed
    if f < S + 7: s = (f - (S - 12)) / 18; under = between(src, S - 12 + 18 * s - 8 * s * s)
    if f > S - 7: s = (f - (S - 6)) / 18; over = between(src, S + 6 * s + 6 * s * s) if s < 1 else read(f"{src}/{f:04d}.png")
    a = under if over is None else over; h, w, _ = a.shape; Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    if over is not None:                                                                     # thin water film and drops on the glass
        u = max(0, (f - S) / 32); x = X / w; line = .0
        film = np.exp(-u * 5) * (np.sin(x * 23 + 1.3 * np.sin(Y / h * 3 + u * 9)) + .6 * np.sin(x * 41 + 2 + Y / h * 2 - u * 6)); dx, dy, light = film * h * .0035, np.abs(film) * h * .003, film * .012
        rng = np.random.default_rng(5)
        for _ in range(15):
            x0, y0, r, d = rng.uniform(.04, .96) * w, rng.uniform(.0, .85) * h, rng.uniform(.008, .021) * h, rng.uniform(.05, .5); t = max(0, u - d); fade = np.clip((1 - u) * 2, 0, 1) * np.clip((u - y0 / h * .15) * 9, 0, 1)
            qx, qy = (X - x0) / r, (Y - y0 - t * t * h * 1.1) / (r * (1.15 + 1.2 * t)); q = qx * qx + qy * qy; m = (q < 1) * np.sqrt(np.maximum(0, 1 - q)) * fade; dx = dx - qx * r * 1.5 * m; dy = dy - qy * r * 1.5 * m; light = light + (qy * .11 - qx * .04) * m
        over = shift(over, dx, dy) * (1 + light[..., None])
    if under is None: out = over
    elif over is None: out = under
    else:
        s = (f - (S - 6)) / 12; s = s * s * (3 - 2 * s) * .55 + s * .45; x = X / w
        line = h * (-.14 + 1.30 * s + .030 * np.sin(x * 5.2 + f * .33) + .014 * np.sin(x * 12.7 - f * .51 + 1) + .006 * np.sin(x * 29 + f * .8))
        d = (Y - line) / h                                                                  # below the line is still under water
        bend = np.exp(-(d / .045) ** 2) * h * .035; over = shift(over, 0 * d, -bend); under = shift(under, 0 * d, bend)
        k = np.clip(d / .006 + .5, 0, 1)[..., None]; out = over * (1 - k) + under * k
        out = out * (1 - .30 * np.exp(-((d - .020) / .016) ** 2))[..., None] + 70 * np.exp(-((d + .002) / .0045) ** 2)[..., None]
    write(f"{dst}/{f:04d}.png", out)


if __name__ == "__main__":
    src, dst, S = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(dst, exist_ok=True)
    with Pool(4) as p: p.map(one, [(src, dst, S, f) for f in range(S - 12, S + 33)], 1)
