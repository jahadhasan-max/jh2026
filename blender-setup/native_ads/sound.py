"""Sound for both films, made from scratch: no samples, no music. python sound.py watershed|floor OUT.wav"""
import os, sys, wave
import numpy as np
SR, FPS, DUR = 48000, 24, 380 / 24
n = int(SR * DUR); rng = np.random.default_rng(9); here = os.path.dirname(os.path.abspath(__file__))
dry, room, vo = np.zeros((n, 2)), np.zeros((n, 2)), np.zeros(n)
T = lambda s: np.arange(int(s * SR)) / SR
F = lambda f: (f - 1) / FPS
U = rng.uniform
clock = np.arange(n) / SR
TIMES = [float(q) for q in os.environ["TIMES"].split(",")] if "TIMES" in os.environ else None        # when each line starts, for another reader (VO=folder)
line = lambda *pts: np.interp(clock, [p[0] for p in pts], [p[1] for p in pts])


def band(x, lo=None, hi=None, o=4):
    X, q = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    if hi: X = X / (1 + (q / hi) ** o)
    if lo: X = X * (1 - 1 / (1 + (q / lo) ** o))
    return np.fft.irfft(X, len(x))


noise = lambda s: rng.standard_normal(int(s * SR))


def put(s, t, g=1.0, pan=0.0, rev=.2):
    i = int(t * SR)
    if i >= n: return
    if i < 0: s, i = s[-i:], 0
    s = s[:n - i] * g; st = np.stack([s * np.cos((pan + 1) * np.pi / 4), s * np.sin((pan + 1) * np.pi / 4)], 1); dry[i:i + len(s)] += st; room[i:i + len(s)] += st * rev


def bed(lo, hi, env, g, rev=.0, o=4):
    """Endless stereo noise, shaped over the whole film."""
    for c in (0, 1): x = band(rng.standard_normal(n), lo, hi, o); x *= g / (x.std() + 1e-9) * env; dry[:, c] += x; room[:, c] += x * rev


def modal(fr, dec, amp, s, strike=.0012, bright=.5):
    t = T(s); x = sum(a * np.sin(2 * np.pi * f * t + U(0, 6)) * np.exp(-t * d) for f, d, a in zip(fr, dec, amp)); b = noise(s) * np.exp(-t / strike)
    return (x + bright * band(b, 900, 12000)) * np.minimum(1, t / .0003)


def clink(size=1.0):
    """Iron on iron. Small is a dropped washer, large is a hammer on a casting."""
    f0 = U(1500, 2700) / size ** .8; k = np.array([1, 1.51, 2.28, 2.93, 3.74, 5.1]) * (1 + rng.normal(0, .018, 6)); d = np.array([10, 14, 19, 27, 38, 60]) * U(.8, 1.4) / size ** .5
    return modal(f0 * k, d, np.array([.55, .42, .36, .22, .15, .08]) * U(.6, 1.2, 6), .55 * size ** .4, .0010, .55)


def thud(f=70, s=.5, d=14, grit=.35):
    t = T(s); return np.sin(2 * np.pi * (f * t + f * .5 * (1 - np.exp(-t * 30)) / 30)) * np.exp(-t * d) + grit * band(noise(s), 90, 1400) * np.exp(-t * d * 2.2)


def drop(f=None):
    """One bubble: a sine that chirps upward as it closes."""
    f = f or np.exp(U(np.log(380), np.log(2600))); s = U(.018, .075); t = T(s); return np.sin(2 * np.pi * f * (t + U(.5, 3.0) * t * t / s * .5)) * np.exp(-t * 4.2 / s) * np.minimum(1, t / .0015)


def swell(s, lo, hi, peak, o=4):
    u = T(s) / s; e = np.where(u < peak, (u / peak) ** 2, ((1 - u) / (1 - peak)) ** 1.7); return band(noise(s), lo, hi, o) * e


def chirp(kind=0):
    """A few notes of a small bird: fast whistled slides."""
    out = np.zeros(int(.75 * SR)); at = 0
    for _ in range(rng.integers(2, 6)):
        s = U(.035, .10); t = T(s); f0, f1 = U(3100, 5200), U(3100, 6100); f = f0 + (f1 - f0) * (t / s) + U(80, 420) * np.sin(2 * np.pi * U(18, 45) * t); x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * t / s) ** 1.3; i = int(at * SR); out[i:i + len(x)] += x[:len(out) - i] * U(.5, 1); at += s + U(.02, .07)
    return out


def voice(prefix, times, g=1.15):
    for i, at in enumerate(times):
        with wave.open(os.path.join(os.environ.get("VO") or os.path.join(here, "vo"), f"{prefix}{i + 1}.wav")) as w: a, rate = np.frombuffer(w.readframes(-1), np.int16) / 32768, w.getframerate()
        if rate == 24000: X = np.fft.rfft(a); a = np.fft.irfft(np.pad(X, (0, len(a) + 1 - len(X))), 2 * len(a)) * 2
        if os.environ.get("VO"): act = a[np.abs(a) > .02]; a = a * .115 / np.sqrt((act ** 2).mean()); a = np.where(np.abs(a) > .42, np.sign(a) * (.42 + np.tanh((np.abs(a) - .42) / .2) * .2), a)        # already finished: only match loudness
        else: a = band(a, 75, None) + .22 * band(a, 3500, None); e = np.sqrt(np.convolve(a ** 2, np.ones(480) / 480, "same") + 1e-9); a = a * (np.maximum(e, .02) / .14) ** -.38; a *= .42 / np.abs(a).max()
        j = int(at * SR); a = a[:n - j]; vo[j:j + len(a)] += a * g


def watershed():
    SURF, SHIFT, LOCK, RUN = [F(f) for f in (39, 164, 200, 194)]; card = 12.0
    under = line((0, 1), (SURF - .12, 1), (SURF + .02, 0), (DUR, 0)); over = 1 - under
    bed(30, 190, under * line((0, .75), (SURF, 1), (DUR, 1)), .11); bed(190, 620, under, .045, .2)                       # deep inside: pressure and a muffled fall
    for _ in range(150):
        t = U(-.05, SURF - .05); put(band(drop(U(180, 900)), None, 1100), t, U(.05, .17), U(-.8, .8), .5)
    put(swell(.9, 120, 1500, .72), SURF - .68, .30, 0, .1); s = noise(1.5); t = T(1.5)                                        # breaking the surface
    put(band(s, 500, 9500) * np.exp(-t * 3.6) * np.minimum(1, t / .006), SURF - .02, .46, 0, .4); put(thud(62, .5, 12, .2), SURF - .02, .5, 0, .2)
    for _ in range(170): put(drop(U(700, 3800)), SURF + rng.exponential(.45), U(.04, .15), U(-1, 1), .3)
    fallz = over * line((SURF, 1.0), (3.4, .62), (SHIFT, .58), (LOCK, .34), (9.9, .32), (card, .24), (13.6, .13), (DUR, 0))
    bed(420, 7800, fallz, .058, .12, 2); bed(140, 700, fallz, .036, .1)
    bed(700, 5200, over * line((3.0, .0), (3.8, .8), (SHIFT, 1), (SHIFT + 1.2, 0), (DUR, 0)), .030, .15, 2)               # sheets running off the stone, wasted
    dryw = over * line((SURF, 0), (3, .8), (SHIFT, 1), (LOCK, .5), (9.6, .3), (DUR, 0)) * (1 + .35 * np.sin(2 * np.pi * .31 * clock)); bed(160, 780, dryw, .026)       # wind over bare stone
    for i in range(20):                                                                                             # wings
        t0 = F(46) + U(0, 1.0); rate = U(8.5, 11.5); g0 = U(.05, .13)
        for j in range(rng.integers(6, 13)): put(swell(.075, 260, 2300, .35), t0 + j / rate + U(-.006, .006), g0 * .93 ** j, np.clip(U(-1, 1) + j * U(-.1, .1), -1, 1), .15)
    # the ground turns: stone dragging on stone, then five locks
    st = line((SHIFT - .05, 0), (SHIFT + .3, 1), (LOCK - .3, 1), (LOCK + .25, 0), (DUR, 0)); grind = band(rng.standard_normal(n), 45, 520); gate = np.interp(clock, np.arange(0, DUR, .011), (rng.random(len(np.arange(0, DUR, .011))) ** 2.2)); x = grind * (.35 + 1.5 * gate) * st; x *= .036 / (np.abs(x).std() + 1e-9); x = np.tanh(x)
    dry[:, 0] += x; dry[:, 1] += np.roll(x, 420); room[:, 0] += x * .35; room[:, 1] += x * .35
    for i in range(5): put(thud(54 + i * 5, .7, 9, .8), F(200 - 12 + i * 3), .34, (-.6, -.2, .3, .6, 0)[i], .45); put(band(noise(.3), 300, 4200) * np.exp(-T(.3) * 22), F(200 - 12 + i * 3), .13, (-.6, -.2, .3, .6, 0)[i], .4)
    # and the water finds everyone
    grow = line((RUN, 0), (RUN + 1.1, .6), (10.0, 1), (card, .9), (14.2, .4), (DUR, 0)); bed(900, 6200, grow, .021, .2, 2); t = RUN
    while t < DUR - .3: put(drop(), t, U(.035, .12) * np.interp(t, clock[::480], grow[::480]), U(-1, 1), .35); t += rng.exponential(1 / (8 + 78 * np.interp(t, clock[::480], grow[::480])))
    leaves = line((8.9, 0), (10.4, 1), (card, .8), (14.4, .25), (DUR, 0)) * (.6 + .4 * np.sin(2 * np.pi * .42 * clock) ** 2); bed(2300, 8800, leaves, .013, .1, 2)
    for t in (8.95, 9.4, 9.7, 10.2, 10.6, 11.0, 11.4, 11.8, 12.5, 13.2, 14.0, 14.5): put(chirp(), t + U(-.08, .08), U(.04, .085), U(-.9, .9), .7)
    voice("w", TIMES or (2.1, 7.0, 12.1, 13.85))


def floor():
    global dry, room
    A, B, C, D, E = 0, F(84), F(144), F(177), F(244); card = 12.0; beat = 1 / 1.1
    run = line((A, 1), (B, .8), (C, .85), (C + .15, .8), (C + 1.05, 0), (DUR, 0)); chuffs = 1 / (1.1 * .55 * 2)
    bed(32, 130, run, .034); bed(130, 900, run, .013, .3)                                                              # the building shaking gently
    for k in range(7): x = .006 * np.sin(2 * np.pi * np.cumsum((41 + 9.3 * k) * (.25 + .75 * np.clip(run / .8, 0, 1))) / SR + U(0, 6)) * run; dry += x[:, None] * .7
    t = .12
    while t < B + .1:                                                                                              # the steam engine breathing
        put(swell(.52, 160, 1900, .16, 3), t, .20, .1, .5); put(thud(48, .4, 12, .25), t, .24, 0, .35); put(clink(2.6), t + .30, .055, -.2, .6); t += chuffs
    slow = lambda t: 1.0 if t < C else max(0, 1 - (t - C) / 1.0)
    for b_ in range(12):                                                                                          # belt lacing slapping past the pulleys
        t, per, p = U(0, .4), U(.30, .46), U(-1, 1); g = U(.018, .05)
        while t < C + .9:
            k = slow(t); put(swell(.030, 350, 3200, .2), t, g * (.4 + .6 * k), p, .3); t += per / max(.22, k)
    for (p, per, size, g) in ((-.75, beat, 1.0, .15), (.70, beat * .5, .55, .070), (-.25, beat * 1.5, 1.7, .13), (.35, beat * .75, .8, .085), (.95, beat * 2, 2.4, .13), (-.95, beat / 3, .42, .035)):
        t = U(0, per)                                                                                             # the clinking: six machines, each with its own rhythm and size
        while t < C + .85:
            k = slow(t); put(clink(size * U(.92, 1.09)), t + rng.normal(0, .009), g * 1.9 * U(.65, 1.15) * (.35 + .65 * k) * (.75 if B < t < C else 1), p, .55)
            if size > .9 and rng.random() < .55: put(clink(size * .6), t + U(.055, .11), g * .8, p, .55)
            t += per / max(.20, k)
    for t in (.62, .95, 1.27, 1.95, 2.28, 2.6, 2.93): put(clink(3.1), t, .30, -.5, .8); put(thud(150, .12, 40, .5), t, .10, -.5, .5)          # a hammer at the far bench
    for t in (1.55, 5.1): s = T(.34); put(np.sin(2 * np.pi * np.cumsum(760 + 260 * np.sin(np.pi * s / .34)) / SR) * np.sin(np.pi * s / .34) ** 2 * (1 + .5 * np.sin(2 * np.pi * 61 * s)), t, .018, .5, .8)
    put(swell(.7, 900, 7000, .12, 2), 2.05, .10, .9, .4)                                                             # a valve lets go
    # electricity: a heavy switch, the arc, the hum
    put(clink(3.6), B + .02, .26, .5, .6); put(thud(88, .3, 20, .7), B + .02, .42, .3, .4); hum = line((B, 0), (B + .10, 1), (C, .85), (C + .7, .5), (D - .15, 0), (DUR, 0))
    x = sum(a * np.sin(2 * np.pi * f * clock + p) for f, a, p in ((60, .8, 0), (120, 1, .4), (240, .42, 1), (360, .22, 2), (600, .08, .3))); x = np.tanh(x * .8) * hum * .058; dry += x[:, None]; room += x[:, None] * .15
    t = B + .03
    while t < B + .95: put(band(noise(U(.004, .03)), 1800, 14000), t, U(.10, .32) * np.exp(-(t - B) * 2.2), U(.0, .5), .5); t += rng.exponential(.026)
    # belts fall: a run of leather slaps, then almost nothing
    for i in range(12): t = F(146 + U(0, 12) + (i // 2) * 1.2 + 13); p = -.7 if i % 2 else .7; put(thud(92, .22, 22, 1.0), t, .36 * U(.6, 1), p * U(.6, 1), .55); put(swell(.11, 250, 2600, .08), t, .30 * U(.6, 1), p, .5); put(swell(.10, 250, 2400, .1), t + U(.06, .12), .13, p, .5)
    for t in (D + .1, D + .5): put(clink(.5), t, .055, U(-.6, .6), 1.0)
    # the floor opens: castings slide on boards, small motors wake one by one, daylight comes in
    sl = line((D, 0), (D + .25, 1), (D + 1.5, .8), (D + 1.95, 0), (DUR, 0)); gate = np.interp(clock, np.arange(0, DUR, .019), rng.random(len(np.arange(0, DUR, .019))) ** 2); x = band(rng.standard_normal(n), 60, 620) * (.3 + 1.4 * gate) * sl; x *= .017 / (x.std() + 1e-9); dry += np.stack([x, np.roll(x, 700)], 1); room += np.stack([x, x], 1) * .4
    for i in range(8):
        t0 = D + .5 + i * .13; dur = E + .35 - t0; s = T(dur); f = (150 + 11 * i) * (1 - np.exp(-s * 5)); x = (np.sin(2 * np.pi * np.cumsum(f) / SR) + .4 * np.sin(2 * np.pi * np.cumsum(f * 2.01) / SR) + .2 * np.sin(2 * np.pi * np.cumsum(f * 5.03) / SR)) * np.minimum(1, s / .2) * np.clip((dur - s) / .5, 0, 1); put(x, t0, .0085, -1 + 2 * i / 7, .3); put(thud(96, .22, 26, .6), D + F(35 + (i % 4) * 3), .20, -1 + 2 * i / 7, .4)
        t = t0 + .35
        while t < E + .1: put(clink(U(.35, .6)), t, .030, -1 + 2 * i / 7, .5); t += U(.38, .62)
    day = line((D, 0), (D + 1.2, 1), (card, .8), (14.4, .25), (DUR, 0)); bed(180, 1100, day, .0075); bed(2600, 8200, day, .0032, 0, 2)
    for t in (9.3, 10.1, 10.8, 11.4, 12.4, 13.4): put(chirp(), t, U(.012, .026), U(-.9, .9), .9)
    # today: the same clinking, but it is cups, tins and a plane on wood
    for t, z, p, g in ((10.2, .34, .55, .06), (10.42, .30, .6, .045), (10.7, .55, -.4, .05), (11.05, .28, .5, .05), (11.18, .33, .55, .035), (11.6, .6, -.5, .045), (12.9, .3, .4, .025)): put(clink(z), t, g, p, .6)
    for t in (10.3, 10.7, 11.1, 11.5): put(swell(.30, 900, 5200, .55, 2), t, .055, .75, .3)
    put(thud(110, .3, 18, .8), 11.72, .16, -.15, .4)
    voice("f", TIMES or (.3, 3.12, 6.35, 10.15, 12.12, 13.9), 1.2)


dict(watershed=watershed, floor=floor)[sys.argv[1]]()
env = np.convolve(np.abs(vo), np.ones(7200) / 7200, "same"); talk = np.clip(env / .03, 0, 1); w_ = np.hanning(int(.75 * SR)); w_ /= w_.sum(); talk = np.fft.irfft(np.fft.rfft(np.maximum.reduce([np.roll(talk, k_) for k_ in range(-9600, 9601, 2400)]), 1 << 21) * np.fft.rfft(w_, 1 << 21), 1 << 21)[len(w_) // 2:len(w_) // 2 + n]; talk = np.clip(talk, 0, 1)
k = int(1.5 * SR); size = 1 << 21; out = dry.copy()
for c in (0, 1):
    ir = band(rng.standard_normal(k), 180, 5200) * np.exp(-np.arange(k) / SR * (4.0 if sys.argv[1] == "floor" else 5.5)); ir /= np.sqrt((ir ** 2).sum()); out[:, c] += .55 * np.fft.irfft(np.fft.rfft(room[:, c], size) * np.fft.rfft(ir, size), size)[:n]; soft = band(out[:, c], None, 900, 2); out[:, c] = out[:, c] * (1 - talk) * 1.0 + (soft * .17 + out[:, c] * .035) * talk + vo * .95          # under the voice the effects step back and lose their edge, slowly in and out
speech = lambda x: band(x, 300, 3400); m = env > .02
print(sys.argv[1], "voice over everything else, dB:", [round(float(20) * np.log10(np.sqrt((speech(vo * .95)[a:b][m[a:b]] ** 2).mean()) / np.sqrt((speech(out.mean(1) - vo * .95)[a:b][m[a:b]] ** 2).mean())), 1) for a, b in [(int(p * SR), int(q * SR)) for p, q in dict(watershed=((2, 6.8), (7, 9), (9, 10.9), (12, 15.6)), floor=((.3, 3), (3.1, 6.2), (6.3, 10), (10.1, 12.1), (12.1, 15.7)))[sys.argv[1]]]])
out = np.tanh(out * 1.05); out *= .86 / np.abs(out).max(); out *= np.clip((DUR - clock) / .4, 0, 1)[:, None] * np.minimum(1, clock / .02)[:, None]
with wave.open(sys.argv[2], "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype(np.int16).tobytes())
