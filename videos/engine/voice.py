"""Lays an episode's line files on one voice track.

usage: python3 engine/voice.py <episode dir> short|full

Short: a short gap between lines. Full: a short gap between lines and a longer one before
each chapter (room for its title card; less before a chapter without a card).
Writes <fmt>/timing.json and <fmt>/assets/voice.wav (48 kHz stereo, -14 LUFS)."""
import json, os, re, subprocess, sys

EP = os.path.abspath(sys.argv[1]); FMT = sys.argv[2]
ep = json.load(open(f"{EP}/episode.json"))
lines = ep[FMT]["lines"]
A = f"{EP}/audio/{FMT}"; P = f"{EP}/{FMT}"; os.makedirs(f"{P}/assets", exist_ok=True)
LEAD, GAP = (0.12, 0.30) if FMT == "short" else (0.35, 0.42)
cards = {c["n"]: c.get("card", True) for c in ep["full"]["chapters"]} if FMT == "full" else {}


def probe(f):
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]).decode())


t = LEAD; out = []; prev_ch = None
for l in lines:
    ch = l.get("ch", 0)
    if FMT == "full" and prev_ch is not None and ch != prev_ch: t += 1.45 if cards.get(ch, True) else 0.7
    prev_ch = ch
    f = f"{A}/{l['id']}.wav"; d = probe(f)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", f, "-af", "silencedetect=n=-38dB:d=0.14", "-f", "null", "-"], capture_output=True, text=True).stderr
    ss = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", r)]
    se = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r)]
    sp0 = se[0] if ss and ss[0] < 0.05 and se else 0.0
    sp1 = ss[-1] if ss and (len(se) < len(ss) or se[-1] >= d - 0.02) else d
    pauses = [[round(a, 3), round(b, 3)] for a, b in zip(ss, se) if a > sp0 + 0.05 and b < sp1 - 0.05]
    st = max(0.0, t - max(0.0, sp0 - 0.06))  # a silent head is overlapped by the gap before it
    out.append({"id": l["id"], "ch": ch, "start": round(st, 3), "dur": round(d, 3), "speech": [round(sp0, 3), round(sp1, 3)], "pauses": pauses})
    t = st + sp1 + GAP + l.get("rest", 0)  # "rest": extra seconds the scene stays after its words (a number landing on the last word)
json.dump(out, open(f"{P}/timing.json", "w"), indent=1)
inputs, filt = [], []
for k, o in enumerate(out):
    inputs += ["-i", f"{A}/{o['id']}.wav"]
    ms = int(o["start"] * 1000); filt.append(f"[{k}:a]adelay={ms}|{ms}[a{k}]")
filt.append("".join(f"[a{k}]" for k in range(len(out))) + f"amix=inputs={len(out)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[out]")
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *inputs, "-filter_complex", ";".join(filt), "-map", "[out]", "-ac", "2", f"{P}/assets/voice.wav"], check=True)
print(FMT, "voice end", round(t, 2), "s; lines", len(out))
