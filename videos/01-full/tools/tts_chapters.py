"""Records the voice one chapter per request (fewer requests, so the free quota lasts),
with a clear pause between lines. Writes audio/chNN.wav. Skips chapters already recorded."""
import json, os, subprocess, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "gemini_tts.py")
MODEL = sys.argv[1] if len(sys.argv) > 1 else "gemini-3.8-flash-tts"
PROMPT = ("Read this like a friendly, energetic desi fitness coach explaining clearly to a friend, at a lively pace. "
          "Take a clear one-second pause between paragraphs.\n\n")
lines = json.load(open(f"{ROOT}/script.json"))
for ch in sorted({l["ch"] for l in lines}):
    out = f"{ROOT}/audio/ch{ch:02d}"
    if os.path.exists(out + ".wav"): continue
    text = "\n\n".join(l["tts"] for l in lines if l["ch"] == ch)
    subprocess.run(["python3", TTS, MODEL, "Puck", PROMPT + text, out])
    if os.path.exists(out + ".pcm"): os.remove(out + ".pcm")
    ok = os.path.exists(out + ".wav")
    print(f"ch{ch:02d}", "ok" if ok else "FAILED", flush=True)
    if not ok: sys.exit(1)
