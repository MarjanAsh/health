"""Synthesises a video's sound effects (whoosh, pop, thud, pump, poof) and lays them on the cue times the
build wrote to sfx-cues-plan.json. usage: python3 engine/sfx.py <episode dir>/short|full
Writes assets/sfx.wav and sfx-cues.json in that folder. Seeded: the same file every run."""
import json, os, re, sys, wave
import numpy as np

ROOT = os.path.abspath(sys.argv[1])
SR = 48000
rng = np.random.default_rng(7)  # seeded: same file every run

page = open(f"{ROOT}/index.html").read()
D = json.loads(re.search(r"window.__DATA = (\{.*?\});\n", page).group(1))
plan = json.load(open(f"{ROOT}/sfx-cues-plan.json"))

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

def pump(dur=0.5):
    """A cartoon inflate: a rising, wobbling tone (a muscle pumping up)."""
    n = int(dur * SR); t = np.arange(n) / SR
    f = 150 + 420 * (t / dur) ** 1.6
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * (0.75 + 0.25 * np.sin(2 * np.pi * 16 * t))
    y *= np.minimum(1, t / 0.02) * np.minimum(1, (n - np.arange(n)) / (0.06 * SR))
    return norm_peak(y, -13)

def poof(dur=0.4):
    """A soft burst of air (the body changing shape)."""
    n = int(dur * SR); t = np.arange(n) / SR
    y = biquad_bp(rng.standard_normal(n), 1300 - 700 * t / dur, 0.6) * np.minimum(1, t / 0.008) * np.exp(-t / 0.11)
    return norm_peak(y, -12)

# ---- mix ----
total = D["total"]
mix = np.zeros(int((total + 1) * SR))
pitches = [820, 900, 760, 980, 860, 720, 940]
pi = 0; placed = []; last_pop = -9
for t, kind, label in sorted(plan):
    if kind == "whoosh":
        y, pk = whoosh()
        # in: eased out, fastest at the start; out: eased in, fastest at the end
        start = (t + 0.27 if label.endswith("out") else t + 0.06) - pk
    elif kind == "pop":
        if t - last_pop < 0.12: continue      # two pops this close read as one
        y = pop(f0=pitches[pi % len(pitches)]); pi += 1; start = t; last_pop = t
    elif kind == "pump":
        y = pump(); start = t
    elif kind == "poof":
        y = poof(); start = t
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
