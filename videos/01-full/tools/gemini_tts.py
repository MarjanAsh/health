"""Gemini text-to-speech: python3 gemini_tts.py <model> <voice> "<text>" <out>  ->  <out>.wav (24 kHz mono).
The API key is added by the network proxy; none is stored here."""
import json, sys, base64, subprocess, time
model, voice, text, out = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
body = {"contents":[{"parts":[{"text":text}]}],
        "generationConfig":{"responseModalities":["AUDIO"],"speechConfig":{"voiceConfig":{"prebuiltVoiceConfig":{"voiceName":voice}}}}}
for attempt in range(4):
    r = subprocess.run(["curl","-s",f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        "-H","x-goog-api-key: dummy","-H","Content-Type: application/json","-d",json.dumps(body)],capture_output=True,text=True)
    d = json.loads(r.stdout)
    try:
        b = base64.b64decode(d["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
        open(out+".pcm","wb").write(b)
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","s16le","-ar","24000","-ac","1","-i",out+".pcm",out+".wav"])
        print("ok", out); sys.exit(0)
    except Exception:
        print("retry", attempt, r.stdout[:300]); time.sleep(20)
sys.exit(1)
