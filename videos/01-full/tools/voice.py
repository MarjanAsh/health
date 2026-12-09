"""Lays the per-line voice files on one track: a short gap between lines and a longer one
before each chapter (room for its title card). Writes timing.json and assets/voice.wav."""
import json, os, re, subprocess
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
A = f"{ROOT}/audio"
LEAD, GAP = 0.35, 0.42
CH_GAP = {k: 1.45 for k in range(1, 9)}; CH_GAP[9] = 0.7

def probe(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())

lines = json.load(open(f"{ROOT}/script.json"))
t = LEAD; out = []; prev_ch = 0
for l in lines:
    if l["ch"] != prev_ch: t += CH_GAP.get(l["ch"], 0.5); prev_ch = l["ch"]
    f = f"{A}/{l['id']}.wav"; d = probe(f)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "silencedetect=n=-38dB:d=0.14", "-f", "null", "-"], capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    sp0 = se[0] if ss and ss[0] < 0.05 and se else 0.0
    sp1 = ss[-1] if ss and (len(se) < len(ss) or se[-1] >= d - 0.02) else d
    pauses = [[round(a, 3), round(b, 3)] for a, b in zip(ss, se) if a > sp0 + 0.05 and b < sp1 - 0.05]
    st = max(0.0, t - max(0.0, sp0 - 0.06))  # a silent head is overlapped by the gap before it
    out.append({"id": l["id"], "ch": l["ch"], "start": round(st, 3), "dur": round(d, 3), "speech": [round(sp0, 3), round(sp1, 3)], "pauses": pauses})
    t = st + sp1 + GAP
json.dump(out, open(f"{ROOT}/timing.json", "w"), indent=1)
inputs, filt = [], []
for k, o in enumerate(out):
    inputs += ["-i", f"{A}/{o['id']}.wav"]
    ms = int(o["start"] * 1000); filt.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
filt.append("".join(f"[a{k}]" for k in range(len(out))) + f"amix=inputs={len(out)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[out]", "-ac", "2", f"{ROOT}/assets/voice.wav"], check=True)
print("voice end", round(t, 2), "s; lines", len(out))
