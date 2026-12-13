"""Records an episode's voice and cuts it into one file per line.

usage: python3 engine/tts.py <episode dir> short|full

- One request per block (the Short: all its lines; the full video: one chapter), so the free
  quota lasts. The voice comes from episode.json ("voice": model + name). No style prompt:
  the model sometimes reads a prompt aloud.
- Every file from this model ends in a ~0.18 s noise burst, so the last 0.2 s is dropped.
- Line cuts: the silences nearest each expected boundary, longer silences preferred. The
  boundary comes from whisper's word times (the block is transcribed in pieces of at most
  ~22 s: on longer files its clock drifts and it repeats itself), aligned to the script;
  from text length where the words around it are unclear.
- Then each line file is transcribed on its own (whisper is reliable on short clips) and
  compared with the script. Writes audio/<fmt>/<line id>.wav (24 kHz mono) and
  audio/<fmt>/split-report.json. Lines whose speaking rate is far off the median are
  transcribed (--verify-all: every line; about 40 s a line on this CPU). Check any line
  it lists. A cut can be set by hand in episode.json: "<fmt>": {"cuts": {"l07":
  [start, end]}} (seconds in that line's block file, null keeps the computed edge; set the
  neighbour's edge too), then `tts.py <ep> <fmt> --recut` applies them to the last split in seconds.
  Whisper's words are also cached per block (words-blkNN.json), so a full re-run is quicker.
- Blocks already recorded are kept; delete audio/<fmt>/blkNN.wav to record one again.
- It stops instead of falling to the flat lite voice model; --lite allows it.
"""
import base64, json, os, re, subprocess, sys, tempfile, time, unicodedata, wave
from difflib import SequenceMatcher
import numpy as np

EP = os.path.abspath(sys.argv[1]); FMT = sys.argv[2]
ep = json.load(open(f"{EP}/episode.json"))
lines = ep[FMT]["lines"]
# free tier: 10 requests a day per model (the day turns at midnight Pacific time), so when one
# model's day is used up the whole format is recorded again with the next one (one voice per video)
MODELS = ep.get("voice", {}).get("models", ["gemini-3.8-flash-tts", "gemini-3.1-flash-tts-preview", "gemini-2.5-flash-preview-tts",
                                           "gemini-2.5-pro-preview-tts", "gemini-3.8-flash-lite-tts"])
VOICE = ep.get("voice", {}).get("name", "Puck")
HF = "hyperframes@0.10.28"
OUT = f"{EP}/audio/{FMT}"; os.makedirs(OUT, exist_ok=True)
CUTS = ep[FMT].get("cuts", {})

# the Short in one request; the full video in blocks of whole chapters, about 10 lines each
blocks = []
for l in lines:
    new_ch = FMT == "full" and blocks and blocks[-1][-1]["ch"] != l["ch"]
    if not blocks or (new_ch and len(blocks[-1]) >= 9): blocks.append([l])
    else: blocks[-1].append(l)


class DayQuota(Exception): pass


def record(text, out, model):
    body = {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {"responseModalities": ["AUDIO"],
                                 "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICE}}}}}
    for attempt in range(6):
        r = subprocess.run(["curl", "-s", f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                            "-H", "x-goog-api-key: dummy", "-H", "Content-Type: application/json", "-d", json.dumps(body)],
                           capture_output=True, text=True)
        try:
            d = json.loads(r.stdout)
            pcm = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        except Exception:
            if "PerDay" in r.stdout: raise DayQuota(model)
            print("  retry", attempt, r.stdout[:240].replace("\n", " "), flush=True); time.sleep(20 + 20 * attempt); continue
        x = np.frombuffer(pcm, dtype="<i2")[: -int(0.2 * 24000)]  # drop the end burst
        with wave.open(out, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000); w.writeframes(x.tobytes())
        return
    raise SystemExit(f"voice request failed: {out}")


FAILED = []


def transcribe(wav):
    # whisper sometimes fails when the machine is busy (seen while a render ran): try 3 times;
    # a piece that still fails is noted so its block's words are not cached
    for attempt in range(3):
        d = tempfile.mkdtemp()
        r = subprocess.run(["npx", "--yes", HF, "transcribe", wav, "--model", "small", "--language", "hi", "--json"],
                           capture_output=True, text=True, cwd=d,
                           # whisper's own limit is too tight when the CPU is shared (seen: two cuts at once)
                           env={**os.environ, "HYPERFRAMES_TRANSCRIBE_TIMEOUT_MS": "1200000"})
        try:
            try: info = json.loads(r.stdout)
            except ValueError: info = json.loads(r.stdout.strip().splitlines()[-1])
            return json.load(open(info["transcriptPath"]))
        except Exception:
            print(f"  transcribe failed (try {attempt + 1}, exit {r.returncode}):", (r.stdout[-200:] + " | " + r.stderr[-300:]).replace("\n", " "))
    FAILED.append(wav); return []


def norm(w):
    w = unicodedata.normalize("NFC", w)
    w = re.sub(r"[^ऀ-ॿa-zA-Z0-9]", "", w)
    for a, b in [("़", ""), ("ँ", "ं"), ("ी", "ि"), ("ू", "ु"), ("ै", "े"), ("ौ", "ो"), ("ई", "इ"), ("ऊ", "उ"), ("ऐ", "ए"), ("औ", "ओ")]:
        w = w.replace(a, b)
    return w.lower()


def sim(a, b): return SequenceMatcher(None, a, b).ratio() if a and b else 0.0


def silences(f, d=0.08):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", f"silencedetect=n=-38dB:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    return list(zip(ss, se))


def duration(f):
    with wave.open(f) as w: return w.getnframes() / w.getframerate()


def align(L, W):
    """Semi-global word alignment of the script (Devanagari) to whisper's words."""
    S, owner = [], []
    for li, l in enumerate(L):
        for w in l["tts"].split():
            if norm(w): S.append(norm(w)); owner.append(li)
    wn = [norm(w["text"]) for w in W]
    m, n = len(S), len(W); NEG = -1e9; GAP = -0.45
    D = [[NEG] * (n + 1) for _ in range(m + 1)]; P = [[None] * (n + 1) for _ in range(m + 1)]
    for j in range(n + 1): D[0][j] = 0.0
    for i in range(1, m + 1): D[i][0] = D[i - 1][0] + GAP; P[i][0] = "u"
    for i in range(1, m + 1):
        for j in range(1, n + 1):
            best = (D[i - 1][j - 1] + (sim(S[i - 1], wn[j - 1]) - 0.45) * 2, "d")
            if D[i - 1][j] + GAP > best[0]: best = (D[i - 1][j] + GAP, "u")
            if D[i][j - 1] + GAP > best[0]: best = (D[i][j - 1] + GAP, "l")
            D[i][j], P[i][j] = best
    j = max(range(n + 1), key=lambda k: D[m][k]) if n else 0; i = m
    match = [None] * m
    while i > 0 and j > 0:
        p = P[i][j]
        if p == "d": match[i - 1] = (j - 1, sim(S[i - 1], wn[j - 1])); i -= 1; j -= 1
        elif p == "u": i -= 1
        else: j -= 1
    return S, owner, match


def weight(text):
    return len(re.sub(r"[\s\W]", "", text)) + 7 * len(re.findall(r"[,.?!:।…]+", text))


def cut_block(k, L):
    wav = f"{OUT}/blk{k:02d}.wav"; dur = duration(wav)
    sil = silences(wav)
    head = sil[0][1] if sil and sil[0][0] < 0.03 else 0.0
    tail = sil[-1][0] if sil and sil[-1][1] >= dur - 0.03 else dur
    # expected boundaries: whisper's word times, transcribed in pieces of at most ~22 s (its clock
    # drifts and it starts repeating itself on longer files); text length where a word is unclear
    ws = [weight(l["tts"]) for l in L]; tot = sum(ws); acc = 0; exp = []
    W = []
    if len(L) > 1:
        long = [(a + b) / 2 for a, b in sil if b - a >= 0.22 and head < a and b < tail]
        edges = [head]
        for m in long:
            if m - edges[-1] > 22 and m > edges[-1] + 3: edges.append(prev_m)
            prev_m = m
        edges.append(tail)
        # whisper's words are kept next to the block (words-blkNN.json), so changing a cut by hand
        # and running again takes seconds; a block recorded again is transcribed again
        cache = f"{OUT}/words-blk{k:02d}.json"; key = f"{os.path.getsize(wav)}:{edges}"
        c = json.load(open(cache)) if os.path.exists(cache) else {}
        if c.get("key") == key: W = c["words"]
        else:
            tmp = tempfile.mkdtemp(); nfail = len(FAILED)
            for a, b in zip(edges, edges[1:]):
                seg = f"{tmp}/{a:.2f}.wav"
                subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ss", f"{max(0, a - 0.05):.3f}", "-to", f"{b + 0.05:.3f}", seg], check=True)
                W += [dict(w, start=w["start"] + max(0, a - 0.05), end=w["end"] + max(0, a - 0.05)) for w in transcribe(seg)]
            if len(FAILED) == nfail: json.dump({"key": key, "words": W}, open(cache, "w"), ensure_ascii=False)
    S, owner, match = align(L, W) if W else ([], [], [None] * 0)
    firsts, lasts = {}, {}
    for idx, mt in enumerate(match):
        if mt and mt[1] >= 0.5:
            li = owner[idx]; firsts.setdefault(li, (idx, W[mt[0]]["start"])); lasts[li] = (idx, W[mt[0]]["end"])
    for li in range(len(L) - 1):
        acc += ws[li]; e = head + (tail - head) * acc / tot
        last_i = max(i for i in range(len(owner)) if owner[i] == li) if S else -1
        first_i = owner.index(li + 1) if S else -1
        if li in lasts and li + 1 in firsts and last_i - lasts[li][0] <= 1 and firsts[li + 1][0] - first_i <= 1:
            e = (lasts[li][1] + firsts[li + 1][1]) / 2
        exp.append(e)
    cand = [(a, b) for a, b in sil if a > head + 0.3 and b < tail - 0.3 and b - a >= 0.1]
    N = len(exp); M = len(cand)
    if N and M < N: raise SystemExit(f"blk{k:02d}: only {M} pauses for {N} line breaks")
    INF = 1e18
    cost = lambda kk, j: 2.0 * abs((cand[j][0] + cand[j][1]) / 2 - exp[kk]) - 1.5 * min(cand[j][1] - cand[j][0], 1.0)
    dp = [[INF] * M for _ in range(N)]; bp = [[-1] * M for _ in range(N)]
    for j in range(M):
        if N: dp[0][j] = cost(0, j)
    for kk in range(1, N):
        best, arg = INF, -1
        for j in range(M):
            if j - 1 >= 0 and dp[kk - 1][j - 1] < best: best, arg = dp[kk - 1][j - 1], j - 1
            if best < INF: dp[kk][j] = best + cost(kk, j); bp[kk][j] = arg
    chosen = []
    if N:
        j = min(range(M), key=lambda j: dp[N - 1][j])
        for kk in range(N - 1, -1, -1): chosen.append(j); j = bp[kk][j]
        chosen = chosen[::-1]
    cuts = []
    for j in chosen:
        a, b = cand[j]; cuts.append((min(a + 0.1, (a + b) / 2), max(b - 0.06, (a + b) / 2)))
    rep = []
    for li, l in enumerate(L):
        a0 = max(0.0, head - 0.06) if li == 0 else cuts[li - 1][1]
        a1 = min(dur, tail + 0.1) if li == len(L) - 1 else cuts[li][0]
        o = CUTS.get(l["id"])
        if o: a0 = a0 if o[0] is None else o[0]; a1 = a1 if o[1] is None else o[1]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ss", f"{a0:.3f}", "-to", f"{a1:.3f}",
                        "-af", "afade=t=in:d=0.01,areverse,afade=t=in:d=0.03,areverse", "-ar", "24000", "-ac", "1",
                        f"{OUT}/{l['id']}.wav"], check=True)
        rep.append({"id": l["id"], "blk": k, "cut": [round(a0, 2), round(a1, 2)], "rate": round((a1 - a0) / ws[li], 4)})
    return rep


def verify(rep):
    """Per-line whisper (short clips transcribe reliably, but slowly on this CPU): share of
    the script it heard. One at a time; whisper already uses every core."""
    by = {l["id"]: l for l in lines}
    for r in rep:
        W = transcribe(f"{OUT}/{r['id']}.wav")
        a = "".join(norm(w) for w in by[r["id"]]["tts"].split()); b = "".join(norm(w["text"]) for w in W)
        r["score"] = round(SequenceMatcher(None, a, b).ratio(), 2); r["heard"] = " ".join(w["text"] for w in W)
        print(f"  heard {r['id']}: {r['score']}", flush=True)


mfile = f"{OUT}/model.txt"
used = open(mfile).read().strip() if os.path.exists(mfile) else None
for model in ([used] if used else []) + [m for m in MODELS if m != used]:
    if "lite" in model and "--lite" not in sys.argv:
        raise SystemExit("only the flat lite voice is left today: record after the reset (1 PM PKT), or pass --lite to use it anyway")
    try:
        for k, L in enumerate(blocks):
            wav = f"{OUT}/blk{k:02d}.wav"
            if os.path.exists(wav) and used == model: continue
            record("\n\n".join(l["tts"] for l in L), wav, model)
            used = model; open(mfile, "w").write(model)
            print(f"blk{k:02d} recorded with {model}: {duration(wav):.1f}s", flush=True)
            if "lite" in model: print("  note: the lite model's voice is flatter; better to record again after the 1 PM PKT reset", flush=True)
        # the voice sometimes reads a passage twice or skips one: a block far off the others'
        # seconds per letter is recorded again (twice at most)
        for again in range(2):
            if len(blocks) < 3: break
            spl = [duration(f"{OUT}/blk{k:02d}.wav") / sum(weight(l["tts"]) for l in L) for k, L in enumerate(blocks)]
            med = sorted(spl)[len(spl) // 2]
            odd = [k for k, x in enumerate(spl) if not 0.8 <= x / med <= 1.25]
            for k in odd:
                print(f"blk{k:02d}: {spl[k] / med:.2f}x the usual length for its text (read twice or skipped?): recording again", flush=True)
                record("\n\n".join(l["tts"] for l in blocks[k]), f"{OUT}/blk{k:02d}.wav", model)
                print(f"blk{k:02d} recorded with {model}: {duration(f'{OUT}/blk{k:02d}.wav'):.1f}s", flush=True)
            if not odd: break
        break
    except DayQuota:
        print(f"{model}: free requests for today used up, next model", flush=True)
        for k in range(len(blocks)):
            if os.path.exists(f"{OUT}/blk{k:02d}.wav"): os.remove(f"{OUT}/blk{k:02d}.wav")
        used = None
else:
    raise SystemExit("every voice model is out of free requests today")
def recut(rep):
    """--recut: keep the last split (split-report.json) and apply only the hand-set cuts"""
    for r in rep:
        o = CUTS.get(r["id"])
        if not o: continue
        a0 = r["cut"][0] if o[0] is None else o[0]; a1 = r["cut"][1] if o[1] is None else o[1]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", f"{OUT}/blk{r['blk']:02d}.wav", "-ss", f"{a0:.3f}", "-to", f"{a1:.3f}",
                        "-af", "afade=t=in:d=0.01,areverse,afade=t=in:d=0.03,areverse", "-ar", "24000", "-ac", "1",
                        f"{OUT}/{r['id']}.wav"], check=True)
        r["rate"] = round(r["rate"] * (a1 - a0) / (r["cut"][1] - r["cut"][0]), 4); r["cut"] = [round(a0, 2), round(a1, 2)]
        r.pop("score", None); r.pop("heard", None); r["by_hand"] = True
    return rep


report = []
if "--recut" in sys.argv:
    report = recut(json.load(open(f"{OUT}/split-report.json")))
else:
    for k, L in enumerate(blocks):
        report += cut_block(k, L)
# a line far off the usual speaking rate was probably cut at the wrong pause
med = sorted(r["rate"] for r in report)[len(report) // 2]
for r in report: r["rate_x"] = round(r["rate"] / med, 2)
# whisper only where the rate looks off (or on every line with --verify-all)
verify([r for r in report if "--verify-all" in sys.argv or (not 0.75 <= r["rate_x"] <= 1.3 and r["id"] not in CUTS and "--recut" not in sys.argv)])
for r in report:
    print(f"{r['id']} blk{r['blk']} {r['cut'][0]:6.2f}-{r['cut'][1]:6.2f} rate x{r['rate_x']:.2f} heard {r.get('score', '-')} | {r.get('heard', '')[:70]}")
json.dump(report, open(f"{OUT}/split-report.json", "w"), ensure_ascii=False, indent=1)
bad = [r["id"] for r in report if not r.get("by_hand") and (not 0.7 <= r["rate_x"] <= 1.4 or r.get("score", 1) < 0.6)]
print("lines", len(report), "check by ear/eye:", bad or "none")
