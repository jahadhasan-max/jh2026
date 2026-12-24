"""Water running off the lens after the camera breaks the surface. python lens.py IN_DIR OUT_DIR SURFACE_FRAME"""
import os, subprocess, sys
import numpy as np
def read(p):
    w, h = map(int, subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=width,height", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.split(",")); raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout; return np.frombuffer(raw, np.uint8).reshape(h, w, 3).astype(np.float32)


def write(p, a):
    h, w, _ = a.shape; subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-i", "-", p], input=np.clip(a, 0, 255).astype(np.uint8).tobytes())


def smoothnoise(h, w, sy, sx):
    n = np.random.default_rng(3).standard_normal((h, w)); fy, fx = np.fft.fftfreq(h)[:, None], np.fft.rfftfreq(w)[None]; x = np.fft.irfft2(np.fft.rfft2(n) * np.exp(-2 * np.pi ** 2 * ((fy * sy) ** 2 + (fx * sx) ** 2)), (h, w)); return x / x.std()


if __name__ == "__main__":
    src, dst, S0 = sys.argv[1], sys.argv[2], int(sys.argv[3]); os.makedirs(dst, exist_ok=True); rng = np.random.default_rng(3); LEN = 30
    sheet = drops = None
    for i in range(S0, S0 + LEN):
        p = f"{src}/{i:04d}.png"
        if not os.path.exists(p): continue
        a = read(p); h, w, _ = a.shape; u = (i - S0) / LEN; Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
        if sheet is None: sheet = smoothnoise(h * 2, w, h * .085, w * .020); drops = [(rng.uniform(.04, .96) * w, rng.uniform(-.05, .9) * h, rng.uniform(.012, .034) * h, rng.uniform(.0, .55)) for _ in range(26)]
        off = int(u * h * .95); H = sheet[h - off:2 * h - off] if h - off >= 0 else sheet[:h]; clear = np.clip((Y / h) * 1.5 + .75 - u * 3.4, 0, 1); amp = clear * (1 - u) ** 2 * .020 * h; gy, gx = np.gradient(H); k = h * .05
        dx, dy = gx * k * amp, gy * k * amp; light = gx * k * .10 * clear * (1 - u) ** 2
        for x0, y0, r, d in drops:
            t = max(0, u - d); y1 = y0 + t * t * h * .9; fade = np.clip((1 - u) * 2.2, 0, 1) * np.clip(u * 7, 0, 1); qx, qy = (X - x0) / r, (Y - y1) / (r * (1.18 + t)); q = qx * qx + qy * qy; m = (q < 1) * np.sqrt(np.maximum(0, 1 - q)) * fade; dx -= qx * r * 1.7 * m; dy -= qy * r * 1.7 * m; light += (qy * .16 - qx * .06) * m
        sx, sy = np.clip(X + dx, 0, w - 1.001), np.clip(Y + dy, 0, h - 1.001); x0, y0 = sx.astype(int), sy.astype(int); fx, fy = (sx - x0)[..., None], (sy - y0)[..., None]
        write(f"{dst}/{i:04d}.png", ((a[y0, x0] * (1 - fx) + a[y0, x0 + 1] * fx) * (1 - fy) + (a[y0 + 1, x0] * (1 - fx) + a[y0 + 1, x0 + 1] * fx) * fy) * (1 + light[..., None]))
