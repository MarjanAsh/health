"""Cuts each chapter recording into one file per script line (audio/lNN.wav).

The voice model sometimes reads its style instruction aloud before the script, and the
pauses between lines are not reliable, so line boundaries come from a local whisper
transcript (Hindi, word timestamps) aligned word-by-word to the Devanagari script, then
snapped to the nearest silence. Prints a match score per line so a bad cut is visible.

usage: python3 tools/split_lines.py <dir with chNN.json transcripts>
"""
import json, os, re, subprocess, sys, unicodedata
from difflib import SequenceMatcher

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TR = sys.argv[1]
lines = json.load(open(f"{ROOT}/script.json"))

def norm(w):
    w = unicodedata.normalize("NFC", w)
    w = re.sub(r"[^ऀ-ॿa-zA-Z0-9]", "", w)
    for a, b in [("़", ""), ("ँ", "ं"), ("ी", "ि"), ("ू", "ु"), ("ै", "े"),
                 ("ौ", "ो"), ("ई", "इ"), ("ऊ", "उ"), ("ऐ", "ए"), ("औ", "ओ")]:
        w = w.replace(a, b)
    return w.lower()

def sim(a, b):
    return SequenceMatcher(None, a, b).ratio() if a and b else 0.0

def silences(f):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "silencedetect=n=-38dB:d=0.08", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(ss, se))

def duration(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())

def read_wav(f):
    import wave, numpy as np
    with wave.open(f) as w:
        sr = w.getframerate(); n = w.getnframes(); ch = w.getnchannels()
        x = np.frombuffer(w.readframes(n), dtype=np.int16).astype(float)
    return sr, x.reshape(-1, ch).mean(axis=1)

def quietest(x, sr, lo, hi):
    import numpy as np
    hop = int(sr * 0.02); a = max(0, int(lo * sr)); b = min(len(x), int(hi * sr))
    best, at = None, (lo + hi) / 2
    for k in range(a, b - hop, hop // 2):
        e = float(np.sqrt(np.mean(x[k:k + hop] ** 2)))
        if best is None or e < best: best, at = e, (k + hop / 2) / sr
    return at

# Cuts set by hand (None keeps the computed edge). whisper's clock drifted by several seconds
# late in ch09 (words past the end of the file); in ch03 and ch06 it wrote "NUMBER 1, squats" /
# "NUMBER 4" in Latin letters, which the Devanagari alignment cannot match, so those lines
# would lose their opening words.
# In ch08 whisper misplaced every word by seconds; its lines are cut at the silences instead
# (instruction read aloud until 8.2 s, then 9.86 plan / 15.17 walk / 17.74 farq).
OVERRIDE = {"l33": (18.08, 21.96), "l34": (22.63, 29.87), "l12": (10.63, None), "l23": (9.23, None),
            "l29": (9.80, 15.12), "l30": (15.11, 17.58), "l31": (17.68, None), "l11": (None, 31.41)}

report = []
for ch in sorted({l["ch"] for l in lines}):
    L = [l for l in lines if l["ch"] == ch]
    wav = f"{ROOT}/audio/ch{ch:02d}.wav"
    t = json.load(open(f"{TR}/ch{ch:02d}.json"))
    W = t if isinstance(t, list) else t.get("words", [])
    wn = [norm(w["text"]) for w in W]
    S, owner = [], []  # script words and which line each belongs to
    for li, l in enumerate(L):
        for w in l["tts"].split():
            if norm(w): S.append(norm(w)); owner.append(li)
    m, n = len(S), len(W)
    # semi-global alignment: whisper words before/after the script (a read-aloud instruction) are free
    NEG = -1e9; GAP = -0.45
    D = [[NEG] * (n + 1) for _ in range(m + 1)]; P = [[None] * (n + 1) for _ in range(m + 1)]
    for j in range(n + 1): D[0][j] = 0.0
    for i in range(1, m + 1): D[i][0] = D[i - 1][0] + GAP; P[i][0] = "u"
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            s = sim(S[i - 1], wn[j - 1])
            best = (D[i - 1][j - 1] + (s - 0.45) * 2, "d")
            if D[i - 1][j] + GAP > best[0]: best = (D[i - 1][j] + GAP, "u")
            if D[i][j - 1] + GAP > best[0]: best = (D[i][j - 1] + GAP, "l")
            D[i][j], P[i][j] = best
    j = max(range(n + 1), key=lambda k: D[m][k]); i = m
    match = [None] * m
    while i > 0 and j >= 0:
        p = P[i][j]
        if p == "d": match[i - 1] = (j - 1, sim(S[i - 1], wn[j - 1])); i -= 1; j -= 1
        elif p == "u": i -= 1
        elif p == "l": j -= 1
        else: break
    # every chapter file from this voice model ends in the same ~0.18 s burst of noise: never use it
    sil = silences(wav); dur = duration(wav) - 0.2
    sr, x = read_wav(wav)
    spans = []
    for li, l in enumerate(L):
        idx = [k for k in range(m) if owner[k] == li]
        got = [match[k] for k in idx if match[k] is not None]
        spans.append((W[got[0][0]]["start"], W[got[-1][0]]["end"], got, len(idx)))
    # one boundary between consecutive lines: the longest silence near the gap, else the quietest 20 ms
    cuts = []
    for li in range(len(L) - 1):
        te, ts = spans[li][1], spans[li + 1][0]
        lo, hi = min(te, ts) - 0.4, max(te, ts) + 0.4
        cand = [(a, b) for a, b in sil if b > lo and a < hi]
        if cand:
            a, b = max(cand, key=lambda s: min(s[1], hi) - max(s[0], lo))
            cuts.append((min(a + 0.1, (a + b) / 2), max(b - 0.06, (a + b) / 2)))
        else:
            q = quietest(x, sr, lo, hi); cuts.append((q, q))
    first_ts, last_te = spans[0][0], spans[-1][1]
    before = [b for a, b in sil if first_ts - 0.7 <= b <= first_ts + 0.45]
    start0 = (min(before, key=lambda b: abs(b - first_ts)) - 0.06) if before else first_ts - 0.12
    after = [a for a, b in sil if last_te - 0.45 <= a <= last_te + 0.8]
    end_last = (min(after, key=lambda a: abs(a - last_te)) + 0.1) if after else min(dur, last_te + 0.3)
    for li, l in enumerate(L):
        ts, te, got, nidx = spans[li]
        good = [g for g in got if g[1] >= 0.5]
        score = len(good) / nidx
        a0 = start0 if li == 0 else cuts[li - 1][1]
        a1 = end_last if li == len(L) - 1 else cuts[li][0]
        if l["id"] in OVERRIDE:
            o0, o1 = OVERRIDE[l["id"]]; a0 = a0 if o0 is None else o0; a1 = a1 if o1 is None else o1
        a0 = max(0, a0); a1 = min(dur, a1)
        out = f"{ROOT}/audio/{l['id']}.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ss", f"{a0:.3f}", "-to", f"{a1:.3f}",
                        "-af", "afade=t=in:d=0.01,areverse,afade=t=in:d=0.03,areverse", "-ar", "24000", "-ac", "1", out], check=True)
        heard = " ".join(W[g[0]]["text"] for g in got)
        report.append({"id": l["id"], "ch": ch, "cut": [round(a0, 2), round(a1, 2)], "score": round(score, 2), "heard": heard})
        print(f"{l['id']} ch{ch} {a0:6.2f}-{a1:6.2f} match {score:.2f} | {heard[:90]}")
json.dump(report, open(f"{ROOT}/audio/split-report.json", "w"), ensure_ascii=False, indent=1)
