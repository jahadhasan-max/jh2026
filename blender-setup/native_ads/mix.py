"""Final sound from real recordings: python mix.py watershed|floor FX_DIR VOICE_DIR OUT.wav
FX_DIR holds the licensed effects (not in this repo), VOICE_DIR the narration lines. Effects keep their full tone; under the voice they only get quieter."""
import json, os, subprocess, sys, wave
import numpy as np

SR, DUR = 48000, 380 / 24; n = int(SR * DUR); clock = np.arange(n) / SR
film, FX, VO, OUT = sys.argv[1:5]; bus = np.zeros((n, 2)); db = lambda v: 10 ** (v / 20)


def load(name, start=0., dur=None, hp=50):
    a = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-i", f"{FX}/{name}.mp3"] + (["-t", str(dur)] if dur else []) + ["-af", f"highpass=f={hp}", "-ar", str(SR), "-ac", "2", "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(a, capture_output=True, check=True).stdout, np.float32).reshape(-1, 2).astype(float)


def put(name, at, dur, level, start=0., fin=.05, fout=.3, peak=False, curve=None, pan=0., hp=50):
    """level: loudness in dB (or peak dB for single hits); curve: [(time in film, dB offset), ...]"""
    x = load(name, start, dur, hp)
    if len(x) < dur * SR * .98 and not peak:                                   # loop with a soft join
        k = int(.25 * SR); r = np.linspace(0, 1, k)[:, None]; y = x
        while len(y) < dur * SR: y = np.concatenate([y[:-k], y[-k:] * np.sqrt(1 - r) + x[:k] * np.sqrt(r), x[k:]])
        x = y
    x = x[:int(dur * SR)].copy(); m = np.sqrt((x ** 2).mean(1)); e = np.sqrt(np.convolve(m ** 2, np.ones(9600) / 9600, "same")); x *= db(level) / ((np.abs(x).max() if peak else np.percentile(e, 80)) + 1e-9)
    a, b = int(fin * SR), min(int(fout * SR), len(x)); 
    if a: x[:a] *= np.sin(np.linspace(0, np.pi / 2, a))[:, None]
    x[-b:] *= np.cos(np.linspace(0, np.pi / 2, b))[:, None]; i = int(at * SR); x = x[:n - i]
    if curve: x *= db(np.interp(clock[i:i + len(x)], [c[0] for c in curve], [c[1] for c in curve]))[:, None]
    bus[i:i + len(x)] += x * [min(1, 1 - pan), min(1, 1 + pan)]


C = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cues.json")))[film]
for c in C["cues"]: put(**c)
vo = np.zeros(n)
for i, at in enumerate(C["voice"]):
    w = wave.open(f"{VO}/{film[0]}{i + 1}.wav"); assert w.getframerate() == SR; a = np.frombuffer(w.readframes(-1), np.int16) / 32768
    act = a[np.abs(a) > .02]; a = a * .125 / np.sqrt((act ** 2).mean()); j = int(at * SR); a = a[:n - j]; vo[j:j + len(a)] += a
talk = np.zeros(n); hop = 480; e = np.array([np.abs(vo[i:i + 2400]).max() for i in range(0, n, hop)]) > .03
for i in np.flatnonzero(e): talk[max(0, i * hop - 9600):i * hop + 16800] = 1
w = np.hanning(int(.5 * SR)); w /= w.sum(); size = 1 << 21; talk = np.clip(np.fft.irfft(np.fft.rfft(talk, size) * np.fft.rfft(w, size), size)[len(w) // 2:len(w) // 2 + n], 0, 1)
fx = bus * db(C.get("bed", 0) - C.get("duck", 7) * talk)[:, None]; out = fx + vo[:, None]; out *= (np.clip((DUR - clock) / .6, 0, 1) * np.minimum(1, clock / .03))[:, None]
if len(sys.argv) > 5: np.savez(sys.argv[5], vo=vo, fx=fx)                                    # stems, for measuring
sp = np.abs(vo) > .02; print(film, "voice over effects, dB:", round(float(20 * np.log10(np.sqrt((vo[sp] ** 2).mean()) / np.sqrt((fx[sp] ** 2).mean()))), 1), "peak", round(float(np.abs(out).max()), 2))
out *= .8 / np.abs(out).max(); o = wave.open(OUT, "wb"); o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR); o.writeframes((out * 32767).astype(np.int16).tobytes()); o.close()
