"""Voice and sound design for Inbox City. No music. python sound.py out.wav"""
import os, sys, wave
import numpy as np
SR, DUR, FPS = 48000, 365 / 24, 24
n = int(SR * DUR); rng = np.random.default_rng(5); here = os.path.dirname(os.path.abspath(__file__))
fx, room, vo = np.zeros((n, 2)), np.zeros((n, 2)), np.zeros(n)
T = lambda s: np.arange(int(s * SR)) / SR
F = lambda f: (f - 1) / FPS


def band(x, lo=None, hi=None, o=4):
    X, q = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    if hi: X = X / (1 + (q / hi) ** o)
    if lo: X = X * (1 - 1 / (1 + (q / lo) ** o))
    return np.fft.irfft(X, len(x))


def put(s, t, g=1.0, pan=0.0, rev=.2):
    i = int(t * SR)
    if i < 0 or i >= n: return
    s = s[:n - i] * g; st = np.stack([s * np.cos((pan + 1) * np.pi / 4), s * np.sin((pan + 1) * np.pi / 4)], 1)
    fx[i:i + len(s)] += st; room[i:i + len(s)] += st * rev


noise = lambda s: rng.standard_normal(int(s * SR))


def modal(freqs, decays, amps, s, strike=.0015):
    """A struck object: damped partials set off by a tiny noise burst."""
    t = T(s); x = sum(a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * d) for f, d, a in zip(freqs, decays, amps))
    b = noise(s) * np.exp(-t / strike)
    return (x + .5 * band(b, 800, 9000)) * np.minimum(1, t / .0004)


def tick(k=1.0):
    """One card landing: thin plastic on stone."""
    b = rng.uniform(.9, 1.15) * k
    return modal([520 * b, 1240 * b, 2870 * b], [95, 130, 190], [.7, .5, .3], .07)


def riffle(k):
    """One card turning over: mostly air, a small click."""
    t = T(.045); return band(noise(.045), 900 * k, 5200 * k) * np.sin(np.pi * np.minimum(1, t / .045)) ** 2 * .7 + .35 * modal([1500 * k, 3300 * k], [160, 240], [.6, .4], .045)


def air(s, lo, hi, peak):
    u = T(s) / s; e = np.where(u < peak, (u / peak) ** 2.2, ((1 - u) / (1 - peak)) ** 1.6)
    x = noise(s); return (band(x, lo, (lo + hi) / 2) * (1 - e) + band(x, lo * 1.6, hi) * e) * e


# the room at night: far traffic, a fridge you stop noticing
bed = band(noise(DUR), 40, 210) * .5 + .010 * np.sin(2 * np.pi * 120 * T(DUR)[:n])
bed = np.pad(bed, (0, max(0, n - len(bed))))[:n]
day = np.interp(np.arange(n) / SR, [0, F(118), F(122), F(214), F(256), DUR - 1.2, DUR], [1, 1, .25, .4, .55, .3, 0])
fx += np.stack([bed * day, np.roll(bed, 997) * day], 1) * .020

# phone buzzing against a mug
for f0 in (8, 30):
    t = T(.42); m = np.sign(np.sin(2 * np.pi * 172 * t + 2 * np.sin(2 * np.pi * 9 * t)))
    b = band(m, 120, 900) + .5 * band(m * (1 + .6 * rng.standard_normal(len(t))), 1400, 4200) * .35
    put(b * np.minimum(1, t / .02) * np.minimum(1, (t[-1] - t) / .05), F(f0), .13, -.35, .25)

# the city: single cards become a hailstorm, then stop dead
t0, stop = F(43), F(121)
while t0 < stop:
    u = (t0 - F(43)) / (stop - F(43))
    put(tick(rng.uniform(.75, 1.3)), t0, .10 + .24 * u * rng.uniform(.4, 1), rng.uniform(-1, 1) * (.4 + .6 * u), .22)
    t0 += rng.exponential(1 / (9 + 105 * u ** 1.6))
d = stop - F(43); t = T(d); u = t / d
put(np.sin(2 * np.pi * np.cumsum(36 + 26 * u ** 2) / SR) * u ** 2 * .55 * np.minimum(1, (d - t) / .012), F(43), .26, 0, 0)
put(band(noise(d), 160, 900) * u ** 3 * np.minimum(1, (d - t) / .010), F(43), .11, -.3, .1); put(band(noise(d), 500, 2600) * u ** 4 * np.minimum(1, (d - t) / .010), F(43), .08, .3, .1)
put(air(.9, 250, 2600, .55), F(46), .16, .1, .2)                                 # over the phone, into the street
# silence, then one card
put(riffle(.8), F(150), .30, 0, .5); put(modal([880, 2210, 4100], [9, 16, 30], [.5, .22, .08], .7, .0006), F(158), .085, 0, .8)
for _ in range(230):                                                          # every other card follows, spreading outward
    v = rng.beta(1.3, 1.7); put(riffle(.8 + .7 * v), F(161 + 27 * v), .085 * rng.uniform(.5, 1), rng.choice((-1, 1)) * min(1, .15 + v * rng.uniform(.6, 1)), .3)
put(air(.95, 300, 4200, .82), F(195), .26, 0, .25)                              # fold
put(modal([92, 188, 410], [15, 26, 60], [1, .4, .2], .4), F(216), .42, 0, .25); put(tick(.7), F(216), .16)
# approve: press, release
put(modal([310, 940, 2300], [120, 170, 260], [.8, .4, .3], .06), F(249), .34, -.25, .12); put(modal([430, 1350, 3100], [150, 210, 300], [.6, .4, .3], .05), F(252), .20, -.25, .12)
# the sign swings round; a shop-door bell
put(air(.5, 200, 1500, .5), F(252), .10, .5, .2)
for dt, g in ((.0, 1), (.13, .5), (.29, .25)):
    put(modal([2093, 2110, 5240, 8900], [5, 5.6, 9, 16], [.5, .35, .22, .08], 1.2, .0005), F(262) + dt, .055 * g, .45, .6)
put(air(.75, 200, 3800, .85), F(273), .20, 0, .2); put(modal([78, 160], [13, 26], [1, .3], .45), F(291), .30, 0, .2)

# voice
for name, at in (("a", .30), ("b", 2.95), ("c", 5.72), ("d", 8.22), ("e", 9.72), ("f", 11.50), ("g", 12.98)):
    with wave.open(os.path.join(here, "vo", name + ".wav")) as w:
        a = np.frombuffer(w.readframes(-1), np.int16) / 32768
    X = np.fft.rfft(a); a = np.fft.irfft(np.pad(X, (0, len(a) + 1 - len(X))), 2 * len(a)) * 2           # 24k -> 48k
    a = band(a, 75, None) + .22 * band(a, 3500, None)                          # presence
    e = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, "same") + 1e-9); a = a * (np.maximum(e, .02) / .14) ** -.38   # gentle levelling
    a *= .42 / np.abs(a).max() * 1.0; i = int(at * SR); a = a[:n - i]; vo[i:i + len(a)] += a
env = np.convolve(np.abs(vo), np.ones(7200) / 7200, "same"); duck = 1 - .52 * np.clip(env / .05, 0, 1)

k = int(1.1 * SR); out = fx.copy()
for ch in (0, 1):
    ir = band(rng.standard_normal(k), 250, 6500) * np.exp(-np.arange(k) / SR * 6.5); ir /= np.sqrt((ir ** 2).sum()); size = 1 << 21
    out[:, ch] += .5 * np.fft.irfft(np.fft.rfft(room[:, ch], size) * np.fft.rfft(ir, size), size)[:n]
    out[:, ch] = out[:, ch] * duck + vo * .92
out = np.tanh(out * 1.05); out *= .84 / np.abs(out).max()
out *= np.clip((DUR - np.arange(n) / SR) / .35, 0, 1)[:, None]
with wave.open(sys.argv[1], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
