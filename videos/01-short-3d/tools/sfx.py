"""Synthesises the Short's sound effects (whoosh, pop, thud) and lays them on the
timeline's cue times. Writes assets/sfx.wav and sfx-cues.json. Run after build.py."""
import json, re, wave
import numpy as np

import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 48000
rng = np.random.default_rng(7)  # seeded: same file every run

page = open(f"{ROOT}/index.html").read()
D = json.loads(re.search(r"window.__DATA = (\{.*?\});\n", page).group(1))
S = {s["id"]: s for s in D["scenes"]}
TR = D["tr"]

# ---- the timeline's own word lookup (same rule as timeline.js) ----
norm = lambda s: re.sub(r"[^a-z0-9-]", "", s.lower())
words = [(norm(w[0]), w[1]) for g in D["groups"] for w in g["words"]]
def word_at(tok, after=0.0):
    for t, s in words:
        if t == tok and s >= after - 0.01:
            return s
    return after

# ---- synthesis ----
def biquad_bp(x, fc, q):
    """Band-pass with a per-sample centre frequency (RBJ cookbook)."""
    y = np.zeros_like(x); x1 = x2 = y1 = y2 = 0.0
    for n in range(len(x)):
        w0 = 2 * np.pi * fc[n] / SR; a = np.sin(w0) / (2 * q); c = np.cos(w0)
        b0, b2, a0, a1, a2 = a, -a, 1 + a, -2 * c, 1 - a
        yn = (b0 * x[n] + b2 * x2 - a1 * y1 - a2 * y2) / a0
        x2, x1, y2, y1 = x1, x[n], y1, yn; y[n] = yn
    return y

def lowpass1(x, fc):
    a = np.exp(-2 * np.pi * fc / SR); y = np.zeros_like(x); p = 0.0
    for n in range(len(x)):
        p = (1 - a) * x[n] + a * p; y[n] = p
    return y

def norm_peak(x, db):
    return x / (np.max(np.abs(x)) + 1e-12) * 10 ** (db / 20)

def whoosh(dur=0.46, peak_at=0.30):
    n = int(dur * SR); t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    # centre sweeps up into the peak, then falls away
    fc = np.where(t < peak_at, 350 + 2300 * (t / peak_at) ** 1.6, 2650 - 1700 * ((t - peak_at) / (dur - peak_at)))
    y = biquad_bp(noise, fc, 1.1)
    env = np.where(t < peak_at, (t / peak_at) ** 2.2, np.exp(-(t - peak_at) / 0.06))
    y = y * env
    fade = np.minimum(1, (n - np.arange(n)) / (0.01 * SR)); y *= fade
    return norm_peak(y, -17), peak_at

def pop(f0=820, f1=260, dur=0.09):
    n = int(dur * SR); t = np.arange(n) / SR
    f = f1 + (f0 - f1) * np.exp(-t / 0.012)              # fast downward pitch drop
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, t / 0.0015) * np.exp(-t / 0.022)
    y = np.sin(ph) * env
    click = lowpass1(rng.standard_normal(n), 3500) * np.exp(-t / 0.003) * 0.35
    y = y + click
    fade = np.minimum(1, (n - np.arange(n)) / (0.006 * SR)); y *= fade
    return norm_peak(y, -15)

def thud(dur=0.42):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 52 + 70 * np.exp(-t / 0.035)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, t / 0.002) * np.exp(-t / 0.11)
    slap = lowpass1(rng.standard_normal(n), 1800) * np.exp(-t / 0.018) * 0.9
    y = body + slap
    fade = np.minimum(1, (n - np.arange(n)) / (0.02 * SR)); y *= fade
    return norm_peak(y, -8)

# ---- cues (mirrors timeline.js) ----
cues = []  # (time the sound should start, kind, label)
for k, sc in enumerate(D["scenes"]):
    if k == 0: continue
    cues.append((sc["start"], "whoosh", f"{sc['id']} transition"))
def pop_at(t, label): cues.append((t, "pop", label))
pop_at(word_at("phir") - 0.05, "s1 chip")
v2 = S["s2"]["start"] + 0.3
cues.append((word_at("hai", v2) - 0.05 + 0.2 - 0.004, "thud", "s2 MYTH stamp lands"))
pop_at(word_at("jism", v2) - 0.05, "s2 chip")
for sid, title, chip_after, pills in [
    ("s3", "squats", "squats", []),
    ("s4", "push-ups", "push-ups", ["seena", "kandhe", "baazu"]),
    ("s5", "plank", "plank", ["pet", "kamar"]),
    ("s6", None, None, ["meetha", "tali"])]:
    v = S[sid]["start"] + 0.3
    pop_at(word_at("number", v) - 0.05, f"{sid} number")
    if chip_after: pop_at(word_at(chip_after, v) + 0.4, f"{sid} chip")
    else: pop_at(word_at("roz", v) - 0.05, f"{sid} chip")
    for p in pills: pop_at(word_at(p, v) - 0.05, f"{sid} pill {p}")
v7 = S["s7"]["start"] + 0.3
pop_at(word_at("pet", v7) - 0.05, "s7 line 1")
pop_at(word_at("josh", v7) - 0.05, "s7 line 2")
pop_at(word_at("aisi", v7) - 0.05, "s7 follow card")
# 3D look extras: question marks over the head, muscle callouts
if 'id="s1-q"' in page:
    for i in range(3): pop_at(0.45 + 0.12 * i, f"s1 question mark {i + 1}")
for sc in D["scenes"]:
    if f'id="{sc["id"]}-ml"' in page:
        pop_at(sc["start"] + TR + 0.85 + 0.28, f"{sc['id']} muscle label")
cues.sort()

total = D["total"]
mix = np.zeros(int((total + 1) * SR))
pitches = [820, 900, 760, 980, 860, 720, 940]
pi = 0
placed = []
for t, kind, label in cues:
    if kind == "whoosh":
        y, pk = whoosh(); start = t + 0.14 - pk   # peak on the fastest frames of the move
    elif kind == "pop":
        y = pop(f0=pitches[pi % len(pitches)]); pi += 1; start = t + 0.02
    else:
        y = thud(); start = t
    i = int(round(start * SR)); mix[i:i + len(y)] += y
    placed.append({"t": round(start, 3), "kind": kind, "label": label})

mix = mix[: int(total * SR)]
pk = np.max(np.abs(mix))
if pk > 0.89: mix *= 0.89 / pk
pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
st = np.repeat(pcm[:, None], 2, axis=1)
with wave.open(f"{ROOT}/assets/sfx.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
json.dump(placed, open(f"{ROOT}/sfx-cues.json", "w"), indent=1)
print(len(placed), "cues; peak", round(20 * np.log10(np.max(np.abs(mix)) + 1e-12), 1), "dBFS")
for c in placed: print(c)
