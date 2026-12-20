"""Checks, renders, encodes and QAs one video of an episode.

usage: python3 engine/finish.py <episode dir> short|full [--no-render | --loudness-only]
1. npx hyperframes check: stops on any error (warnings are listed).
2. Render (delivery quality, 30 fps), then re-encode at CRF 20 so the file stays well under
   100 MB: renders/kasrat-lab-<slug>-<fmt>.mp4. The audio is lifted toward -14 LUFS (true peak <= -1.5);
   --loudness-only does just that to a finished file, without rendering.
3. QA: streams, a full decode, loudness and true peak, black and frozen stretches, and a
   frame sheet (renders/qa-sheet.jpg, not committed). Prints one summary line per check."""
import json, os, re, subprocess, sys

EP = os.path.abspath(sys.argv[1]); FMT = sys.argv[2]; P = f"{EP}/{FMT}"
ep = json.load(open(f"{EP}/episode.json"))
HF = ["npx", "--yes", "hyperframes@0.10.28"]
OUT = f"{P}/renders/kasrat-lab-{ep['slug']}-{FMT}.mp4"
os.makedirs(f"{P}/renders", exist_ok=True)


def sh(cmd, **kw): return subprocess.run(cmd, capture_output=True, text=True, **kw)


ONLY = "--loudness-only" in sys.argv
r = None if ONLY else sh(HF + ["check", "--json"], cwd=P)
rep = json.loads(r.stdout) if r else {}
errs = [(sec, f) for sec in ("lint", "runtime", "layout", "contrast", "craft", "audio", "motion")
        for f in rep.get(sec, {}).get("findings", []) if f.get("severity") == "error"]
warn = {}
for sec in ("lint", "runtime", "layout", "contrast", "craft", "audio"):
    for f in rep.get(sec, {}).get("findings", []):
        if f.get("severity") == "warning": warn[f.get("code")] = warn.get(f.get("code"), 0) + 1
print("check:", "errors", len(errs), "| warnings", warn)
for sec, f in errs: print("  ERROR", sec, f.get("code"), f.get("message", "")[:200], f.get("selector", ""))
if errs: sys.exit(1)
if "--no-render" in sys.argv: sys.exit(0)

def gain(path):
    """dB that lifts the mix toward -14 LUFS (YouTube's level) without the true peak passing -1.5 dBFS"""
    e = sh(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); tp = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
    return max(0.0, min(-14.0 - i, -1.5 - tp))

def encode(src, video_copy=False):
    g = gain(src); tmp = OUT + ".tmp.mp4"
    for crf in (20, 22, 24, 26):   # GitHub refuses files over 100 MB: step the quality down until it fits under 95 MB
        v = ["-c:v", "copy"] if video_copy else ["-c:v", "libx264", "-crf", str(crf), "-preset", "slow", "-pix_fmt", "yuv420p"]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, *v, "-af", f"volume={g:.2f}dB", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", tmp], check=True)
        if video_copy or os.path.getsize(tmp) < 95e6: break
        print(f"  {os.path.getsize(tmp) / 1e6:.0f} MB at crf {crf}: too big for GitHub, again with crf {crf + 2}")
    os.replace(tmp, OUT); print(f"audio gain: +{g:.2f} dB")

if ONLY:   # fix the level of a finished file without rendering again
    encode(OUT, video_copy=True)
else:
    raw = f"{P}/renders/raw.mp4"
    r = sh(HF + ["render", "--quality", "delivery", "--fps", "30", "-o", raw, "--quiet"], cwd=P)
    if r.returncode or not os.path.exists(raw): print(r.stdout[-2000:], r.stderr[-2000:]); sys.exit(1)
    encode(raw); os.remove(raw)

# ---- QA ----
pr = json.loads(sh(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,sample_rate,channels:format=duration,size",
                    "-of", "json", OUT]).stdout)
v = next(s for s in pr["streams"] if s["codec_type"] == "video"); a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
print(f"file: {os.path.basename(OUT)} {int(pr['format']['size']) / 1e6:.1f} MB, {float(pr['format']['duration']):.2f} s, "
      f"{v['codec_name']} {v['width']}x{v['height']} @{v['r_frame_rate']}, audio {a and a['codec_name']} {a and a['sample_rate']} Hz x{a and a['channels']}")
dec = sh(["ffmpeg", "-v", "error", "-i", OUT, "-f", "null", "-"]).stderr.strip()
print("decode:", "clean" if not dec else dec[:300])
lo = sh(["ffmpeg", "-hide_banner", "-i", OUT, "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", lo); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", lo)
print("loudness:", I[-1] if I else "?", "LUFS integrated, true peak", TP[-1] if TP else "?", "dBFS")
bd = sh(["ffmpeg", "-hide_banner", "-i", OUT, "-vf", "blackdetect=d=0.3:pix_th=0.05,freezedetect=n=0.003:d=4", "-an", "-f", "null", "-"]).stderr
blacks = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd); frz = re.findall(r"freeze_start: ([\d.]+)", bd)
print("black stretches:", blacks or "none", "| frozen stretches (>4 s):", frz or "none")
n = 12; dur = float(pr["format"]["duration"])
sh(["ffmpeg", "-y", "-loglevel", "error", "-i", OUT, "-vf", f"fps={n / dur:.5f},scale={'360:-1' if FMT == 'full' else '216:-1'},tile=6x2", "-frames:v", "1",
    f"{P}/renders/qa-sheet.jpg"])
print("frame sheet:", f"{P}/renders/qa-sheet.jpg")
