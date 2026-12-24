"""Synthesised scores for the logo-race ads, timed to each concept's shot list.

    python score.py concepts/1_word_race.json out.wav

Everything is generated with numpy: no samples, so nothing to license.
"""
import json
import sys
import wave

import numpy as np

SR = 48000
C = json.load(open(sys.argv[1]))
CUT, f = {}, 0
for s in C["shots"]:
    CUT[s["id"]] = f / 24
    f += s["frames"]
FILM, CARD = f / 24, 36 / 24                           # endcard.js adds 36 frames
DUR = FILM + CARD
at = lambda shot, frac=0.0: CUT[shot] + frac * next(s["frames"] for s in C["shots"] if s["id"] == shot) / 24
n = int(SR * DUR)
rng = np.random.default_rng(11)
dry, wet = np.zeros((n, 2)), np.zeros((n, 2))          # wet goes through the reverb
T = lambda sec: np.arange(int(sec * SR)) / SR
hz = lambda m: 440 * 2 ** ((m - 69) / 12)              # MIDI note -> Hz


def put(sig, start, gain=1.0, pan=0.0, rev=.25):
    i = int(round(start * SR))
    if i >= n or i < 0:
        return
    s = sig[:n - i] * gain
    st = np.stack([s * np.cos((pan + 1) * np.pi / 4), s * np.sin((pan + 1) * np.pi / 4)], 1)
    dry[i:i + len(s)] += st
    wet[i:i + len(s)] += st * rev


def band(x, lo=None, hi=None, order=4):
    """Zero-phase band filter in the frequency domain."""
    X, q = np.fft.rfft(x), np.fft.rfftfreq(len(x), 1 / SR)
    if hi:
        X *= 1 / (1 + (q / hi) ** order)
    if lo:
        X *= 1 - 1 / (1 + (q / lo) ** order)
    return np.fft.irfft(X, len(x))


def fades(k, a=.004, r=.03):
    e, ia, ir = np.ones(k), max(1, int(a * SR)), max(1, int(r * SR))
    e[:ia] = np.linspace(0, 1, ia)
    e[-ir:] *= np.linspace(1, 0, ir)
    return e


saw = lambda fr, t: sum(np.sin(2 * np.pi * fr * h * t) / h for h in range(1, max(2, min(24, int(9000 / fr)))))
noise = lambda sec: rng.standard_normal(int(sec * SR))


# ---- instruments -----------------------------------------------------------
def pizz(m, sec=.4):
    t, fr = T(sec), hz(m)
    return sum(np.sin(2 * np.pi * fr * h * t) * np.exp(-t * (9 + 5 * h)) / h ** 1.2 for h in range(1, 7)) * fades(len(t), .002)


def marimba(m, sec=.5):
    t, fr = T(sec), hz(m)
    return (np.sin(2 * np.pi * fr * t) * np.exp(-t * 9) + .35 * np.sin(2 * np.pi * fr * 3.93 * t) * np.exp(-t * 28)) * fades(len(t), .002)


def bell(m, sec=1.6, k=3.2):
    t, fr = T(sec), hz(m)
    return (np.sin(2 * np.pi * fr * t) + .45 * np.sin(2 * np.pi * fr * 2.76 * t) * np.exp(-t * 5) + .2 * np.sin(2 * np.pi * fr * 5.4 * t) * np.exp(-t * 12)) * np.exp(-t * k) * fades(len(t), .002)


def brass(m, sec=.3, bright=2600):
    t = T(sec)
    return band(saw(hz(m) * (1 - .02 * np.exp(-t * 40)).mean(), t) + saw(hz(m) * 1.004, t), 90, bright) * fades(len(t), .02, .08) * (.65 + .35 * np.exp(-t * 6))


def bass(m, sec=.3):
    t, fr = T(sec), hz(m)
    return (np.sin(2 * np.pi * fr * t) + .4 * np.sin(4 * np.pi * fr * t) + .15 * np.sin(6 * np.pi * fr * t)) * np.exp(-t * 4) * fades(len(t), .006, .05)


def pad(ms, sec, a=.4, r=.8):
    t = T(sec)
    x = sum(np.sin(2 * np.pi * hz(m) * d * t + rng.uniform(0, 6)) * (1 / (1 + max(0, m - 60) / 12)) for m in ms for d in (.997, 1, 1.003))
    return x / len(ms) / 3 * fades(len(t), a, r)


def kick(p=52):
    t = T(.35)
    return np.sin(2 * np.pi * np.cumsum(p + 110 * np.exp(-t * 38)) / SR) * np.exp(-t * 10) * fades(len(t), .002)


def clap():
    t = T(.22)
    e = sum(np.exp(-np.clip(t - d, 0, None) * 45) * (t >= d) for d in (0, .012, .024))
    return band(noise(.22), 900, 5200) * e * .6


hat = lambda sec=.05: band(noise(sec), 6500) * np.exp(-T(sec) * 90)


def whoosh(sec, lo=300, hi=3000, peak=.6):
    t = T(sec) / sec
    x = noise(sec)
    e = np.where(t < peak, (t / peak) ** 2, ((1 - t) / (1 - peak)) ** 1.5)
    return (band(x, lo, hi * .4) * (1 - e) + band(x, lo * 2, hi) * e) * e


def crowd(sec, a=.4, r=.6):
    """Many detuned vowel voices plus breath: reads as a stadium, not as hiss."""
    t, x = T(sec), 0
    for _ in range(46):
        fr = rng.uniform(150, 430)
        gl = fr * (1 + .12 * np.sin(2 * np.pi * rng.uniform(.3, 1.3) * t + rng.uniform(0, 6)))
        ph = 2 * np.pi * np.cumsum(gl) / SR
        v = sum(np.sin(h * ph) / h for h in range(1, 9))
        x = x + v * (.5 + .5 * np.sin(2 * np.pi * rng.uniform(.4, 2.2) * t + rng.uniform(0, 6))) ** 2
    return (band(x / 46, 350, 1800) + .10 * band(noise(sec), 500, 3500)) * fades(len(t), a, r)


def voice(p0, p1, sec=.28, form=(800, 1250)):
    """A tiny cartoon exclamation: gliding buzz through two formants."""
    t = T(sec)
    p = p0 + (p1 - p0) * np.sin(np.pi / 2 * t / sec) + 6 * np.sin(2 * np.pi * 7 * t)
    ph = 2 * np.pi * np.cumsum(p) / SR
    x = sum(np.sin(h * ph) / h for h in range(1, 16))
    return (band(x, form[0] * .7, form[0] * 1.4, 6) + .6 * band(x, form[1] * .8, form[1] * 1.3, 6)) * fades(len(t), .03, .1)


def steps(a, b, gain=.10, gap=.105):
    """Lots of small feet."""
    t0 = a
    while t0 < b:
        t = T(.06)
        put(np.sin(2 * np.pi * rng.uniform(150, 330) * t) * np.exp(-t * 80) + .25 * band(noise(.06), 1500, 5000) * np.exp(-t * 120), t0, gain * rng.uniform(.6, 1), rng.uniform(-.7, .7), .05)
        t0 += gap * rng.uniform(.75, 1.25)


def hit(t0, chord, low, g=1.0):
    """Finish-line moment: kick, cymbal, brass chord."""
    put(kick(46), t0, .9 * g)
    put(band(noise(1.6), 3500) * np.exp(-T(1.6) * 3), t0, .16 * g, .1, .5)
    put(bass(low, .9), t0, .5 * g)
    for m in chord:
        put(brass(m, .7, 3200), t0, .075 * g, (m % 5 - 2) / 5, .5)


def pops(t0, k=14, over=.7):
    for _ in range(k):
        t = T(.05)
        put(np.sin(2 * np.pi * np.cumsum(500 + 900 * t / .05) / SR) * np.exp(-t * 70), t0 + rng.uniform(0, over), .07, rng.uniform(-.9, .9), .2)


def yay(t0, g=1.0):
    for p, d, pn in ((330, 0, -.5), (440, .04, -.15), (392, .07, .2), (247, .02, .5)):
        put(voice(p, p * 1.45, .5), t0 + d, .10 * g, pn, .35)


# ---- the three scores ------------------------------------------------------
def word_race():
    go, close, line, logo = CUT["go"], CUT["close"], at("finish", .42), CUT["logo"]
    put(crowd(go + .3, .2, .3), 0, .16, 0, .4)
    for i, g in enumerate((.5, 1.0, 1.5)):                                    # ready ... set ...
        put(marimba(72, .3), g, .32, 0, .3)
        put(kick(60), g, .4)
    put(brass(76, .45, 4200) + brass(83, .45, 4200), go, .16, 0, .5)            # go!
    put(crowd(close - go + .5, .1, .6), go, .24, 0, .4)
    steps(go, close, .13)
    b = .5                                                                    # 120 bpm: stomp stomp clap
    tune = [(0, 67), (.5, 72), (1, 76), (1.5, 79), (2, 76), (2.5, 72), (3, 74), (3.5, 77), (4, 81), (4.5, 77), (5, 79), (5.5, 83), (6, 84), (7, 79)]
    for i in range(int((close - go) / b + .01) * 2):
        t0 = go + i * b / 2
        put(hat(), t0, .10, .3)
        if i % 4 in (0, 1):
            put(kick(), t0, .75)
        if i % 4 == 2:
            put(clap(), t0, .55, 0, .35)
        put(bass([36, 36, 43, 36, 41, 41, 43, 43][i // 2 % 8], .22), t0, .34)
    for beat, m in tune:
        if go + beat * b < close:
            put(brass(m, .22), go + beat * b, .11, -.2)
            put(marimba(m + 12, .3), go + beat * b, .16, .25)
    # close-up: the noise drops away, a small warm phrase
    put(pad([60, 64, 67, 71], line - close + .1, .15, .3), close, .30, 0, .5)
    for i, m in enumerate((79, 76, 72, 74, 76)):
        put(bell(m, 1.2), close + .15 + i * .28, .13, -.3 + i * .15, .6)
    for i in range(4):
        put(kick(48), close + .1 + i * .42, .32)
    rise = CUT["finish"]
    steps(close, line, .06)
    put(whoosh(line - rise + .15, 300, 6000, .92), rise, .34, 0, .3)
    for i in range(int((line - rise) / .105)):                               # snare roll
        put(band(noise(.08), 1200, 7000) * np.exp(-T(.08) * 50), rise + i * .105, .05 + .02 * i)
    hit(line, (60, 64, 67, 72, 76), 36)
    yay(line + .03)
    pops(line + .05)
    put(crowd(DUR - line, .06, 1.3), line, .30, 0, .5)
    for i, (fr, m) in enumerate(((.13, 67), (.20, 72), (.27, 76))):          # AI ... IS ... THE land
        t0 = at("logo", fr)
        put(kick(50), t0, .8)
        put(brass(m, .2, 3000), t0, .15, -.4 + i * .4, .4)
        put(bell(m + 12), t0, .12, -.4 + i * .4, .5)
    t1 = at("logo", .345)
    hit(t1, (60, 64, 67, 72, 79, 84), 36, 1.05)                               # BUSINESS
    put(pad([48, 60, 64, 67, 72], DUR - t1, .05, 1.2), t1, .34, 0, .5)
    for i, m in enumerate((84, 88, 91, 96)):
        put(bell(m, 1.8, 2.2), t1 + .5 + i * .16, .09, -.4 + i * .27, .7)


def main_street():
    helps, planes, line, logo = CUT["help"], CUT["planes"], at("finish", .42), CUT["logo"]
    # paper wave: a rumble with flutter in it
    t = T(helps + 1.2)
    fl = .55 + .45 * np.sin(2 * np.pi * 13 * t + 3 * np.sin(2 * np.pi * 2.3 * t))
    env = np.interp(t, [0, 1.2, CUT["faces"], helps, helps + 1.2], [.35, .8, 1, .9, 0])
    put((band(noise(len(t) / SR), 40, 160) * 1.6 + band(noise(len(t) / SR), 1200, 5200) * fl * .5) * env, 0, .30, 0, .2)
    b = helps / 10                                                            # ten beats of chase
    chase = [69, 72, 76, 72, 68, 71, 76, 71, 69, 72, 76, 81, 80, 76, 74, 71, 69, 72, 77, 80]
    for i, m in enumerate(chase):
        t0 = i * b / 2
        put(pizz(m), t0, .30, -.3 + .6 * (i % 2), .3)
        put(pizz(m - 12), t0, .18, .1, .2)
        if i % 2 == 0:
            put(bass([45, 40, 45, 40, 45, 45, 40, 40, 41, 40][i // 2], .25), t0, .5)
            put(kick(58), t0, .35)
        else:
            put(hat(.04), t0, .13, .3)
    steps(0, line, .13)
    for t0, p, q in ((.55, 520, 760), (CUT["faces"] + .35, 420, 300), (CUT["faces"] + .95, 600, 820)):
        put(voice(p, q, .24), t0, .12, rng.uniform(-.4, .4), .25)
    # help arrives: same tune, major key, no panic
    b = (line - helps) / 12
    tune = [72, 76, 79, 76, 81, 79, 76, 72, 74, 77, 81, 77, 84, 81, 79, 77, 76, 79, 84, 79, 83, 84, 86, 88]
    root = [36, 43, 41, 43, 38, 45, 43, 43, 36, 43, 43, 43]
    for i, m in enumerate(tune):
        t0 = helps + i * b / 2
        put(marimba(m), t0, .28, -.25 + .5 * (i % 2), .3)
        put(pizz(m - 12), t0, .14, .2, .3)
        put(hat(.04), t0, .08, .4)
        if i % 2 == 0:
            put(bass(root[i // 2], .28), t0, .42)
            put(kick(54), t0, .45)
        else:
            put(clap(), t0, .16 if i % 4 == 1 else .30, 0, .3)
    put(voice(300, 460, .32, (600, 1100)), at("help", .5), .12, .3, .3)       # "hi!"
    for i, d in enumerate((0, .35, .8, 1.25)):                                # planes pass left and right
        put(whoosh(.8, 500, 5000), planes + d, .22, (-.7, .6, -.3, .7)[i], .4)
    for i, m in enumerate((84, 88, 91, 95, 96)):
        put(bell(m, 1.2), planes + .1 + i * .09, .06, -.6 + i * .3, .7)
    hit(line, (60, 64, 67, 72, 76), 36, .95)
    yay(line + .03)
    pops(line + .05, 12)
    for i, m in enumerate((79, 76, 79, 84)):
        put(marimba(m), line + .42 + i * .19, .24, 0, .4)
    # the sign drops in, clanks, and lights
    put(whoosh(.9, 200, 2200, .9), logo, .3, 0, .3)
    t1 = logo + 22 / 24
    t = T(.5)
    put(sum(np.sin(2 * np.pi * q * t) * np.exp(-t * d) for q, d in ((410, 14), (633, 18), (1087, 24))), t1, .14, 0, .4)
    hit(t1, (60, 64, 67, 71, 74, 79), 36, .95)
    put(pad([48, 60, 64, 67, 74], DUR - t1, .06, 1.4), t1, .36, 0, .5)
    for i in range(12):
        put(bell((84, 86, 88, 91, 96)[i % 5], .9, 5), t1 + .12 + i * .07, .045, -.8 + i * .145, .6)
    for i, m in enumerate((76, 79, 84)):
        put(bell(m, 2, 2), t1 + 1.15 + i * .2, .11, 0, .6)


def beat_bedtime():
    sprint, off, glow, line, logo = CUT["sprint"], at("dark", .28), at("glow", .18), at("finish", .42), CUT["logo"]
    t = T(1.05)                                                              # alarm clock
    trem = (np.sin(2 * np.pi * 17 * t) > 0) * 1.0
    trem = np.convolve(trem, np.ones(240) / 240, "same")
    put(sum(np.sin(2 * np.pi * q * t) * a for q, a in ((2093, 1), (2637, .7), (4190, .4))) * trem * fades(len(t), .01, .12), .12, .075, 0, .3)
    for i in range(int(off / .25)):                                           # tick tock under everything
        x = T(.03)
        put(np.sin(2 * np.pi * (1900 if i % 2 else 1500) * x) * np.exp(-x * 160), i * .25, .16, .2 - .4 * (i % 2), .15)
    tune = [76, 79, 84, 79, 77, 81, 84, 81, 74, 77, 83, 77, 76, 79, 84, 88, 86, 84, 83, 81]
    start = 1.25
    for i, m in enumerate(tune):                                              # music box, in a hurry
        t0 = start + i * .165
        if t0 > off:
            break
        put(bell(m, .7, 6), t0, .14, -.3 + .6 * (i % 2), .4)
        if i % 2 == 0:
            put(pizz(m - 24), t0, .28, 0, .2)
        if i % 4 == 0:
            put(bass((36, 41, 43, 36, 43)[i // 4], .3), t0, .4)
    steps(sprint, CUT["dark"], .09, .09)
    for t0, g in ((off, .5), (at("dark", .34), .3), (at("dark", .40), .55)):    # lamp: click, flicker, click
        x = T(.03)
        put(band(noise(.03), 1500, 8000) * np.exp(-x * 200), t0, g, .3, .3)
    x = T(.55)                                                               # the tune runs out of power
    put(np.sin(2 * np.pi * np.cumsum(620 * np.exp(-x * 3.6)) / SR) * np.exp(-x * 4), off, .14, 0, .4)
    put(voice(430, 270, .3, (500, 950)), at("dark", .56), .10, -.2, .4)
    for k in range(5):                                                       # crickets
        x = T(.26)
        put(np.sin(2 * np.pi * 4300 * x) * (np.sin(2 * np.pi * 34 * x) > 0) * fades(len(x), .03, .06), off + .45 + k * .36, .022, .7 if k % 2 else -.7, .5)
    # the badge glows
    put(pad([48, 55, 60, 64, 71], line - glow, .5, .4), glow, .42, 0, .6)
    for i, m in enumerate((60, 64, 67, 71, 72, 76, 79, 83, 84)):
        put(bell(m, 1.6, 3), glow + i * .075, .10, -.6 + i * .15, .7)
    put(voice(280, 430, .34, (600, 1100)), at("glow", .62), .10, .2, .4)
    b = (line - CUT["finish"]) / 4
    for i, m in enumerate((79, 81, 83, 86)):
        put(bell(m, .6, 6), CUT["finish"] + i * b, .16, 0, .4)
        put(pizz(m - 24), CUT["finish"] + i * b, .3)
        put(kick(54), CUT["finish"] + i * b, .3)
    steps(CUT["finish"], line, .09, .09)
    hit(line, (60, 64, 67, 72), 36, .6)
    yay(line + .03, .8)
    pops(line + .05, 10)
    # lullaby while the moon rises
    put(pad([48, 55, 60, 64], 1.9, .3, .5), logo - .1, .42, 0, .6)
    put(pad([41, 53, 57, 60, 64], 1.0, .3, .4), logo + 1.1, .30, 0, .6)
    end = logo + 50 / 24
    put(pad([36, 48, 55, 60, 64, 71], DUR - end, .1, 1.1), end, .46, 0, .6)
    for beat, m in ((0, 79), (.5, 76), (1, 84), (2, 83), (2.5, 81), (3, 79), (4, 81), (4.5, 77), (5, 74), (6, 72)):
        put(bell(m, 2, 2.2), logo + beat * (end - logo) / 6, .15, .15 * np.sin(beat), .6)
    for i, m in enumerate((84, 88, 91)):
        put(bell(m, 1.4, 2.4), end + .3 + i * .16, .05, -.5 + i * .5, .8)


{"1_word_race": word_race, "2_main_street": main_street, "3_beat_bedtime": beat_bedtime}[C["id"]]()

# ---- brand card: iris closes, badge pops, name slides out -------------------
iris = FILM - 10 / 24
put(whoosh(.62, 250, 3500, .8), iris, .22, 0, .3)
put(marimba(84, .5), iris + 13 / 24, .34, 0, .4)
put(whoosh(.4, 600, 5000, .4), iris + 17 / 24, .12, .3, .3)
for i, m in enumerate((79, 84, 88) if C["id"] != "3_beat_bedtime" else (76, 79, 84)):
    put(bell(m, 1.4, 2.6), iris + (24 + i * 3) / 24, .12, -.3 + i * .3, .6)

# ---- room, master ----------------------------------------------------------
k = int(1.7 * SR)
out = dry.copy()
for ch in (0, 1):
    ir = band(rng.standard_normal(k), 200, 5500) * np.exp(-np.arange(k) / SR * 3.6)
    ir /= np.sqrt((ir ** 2).sum())
    size = 1 << int(np.ceil(np.log2(n + k)))
    out[:, ch] += .55 * np.fft.irfft(np.fft.rfft(wet[:, ch], size) * np.fft.rfft(ir, size), size)[:n]
for ch in (0, 1):                                      # lift what a phone speaker can play
    out[:, ch] = out[:, ch] * 1.35 - .85 * band(out[:, ch], None, 170) + .5 * band(out[:, ch], 1400, None)
out *= np.clip((DUR - np.arange(n) / SR) / .6, 0, 1)[:, None]
out = np.tanh(out * 1.1)
out *= .89 / np.abs(out).max()
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2), w.setsampwidth(2), w.setframerate(SR)
    w.writeframes((out * 32767).astype(np.int16).tobytes())
print("WROTE", sys.argv[2], f"{DUR:.2f}s")
