# Kasrat Lab: YouTube Shorts channel (sehat aur exercise)

👉 **Shuru karne ke liye ye file kholein: [SHURU-YAHAN-SE.md](SHURU-YAHAN-SE.md)**

## Folders

| Folder | Kya hai |
|---|---|
| `character/poses/` | Purane cartoon character (Hara Pehlwan) ke 7 poses (transparent PNG): stand, thinking, squat, pushup, plank, walking, flex |
| `character/canva-export/` | Wahi poses, safed background par (asal Canva export) |
| `channel/` | Logo, banner aur 30 videos ka plan (`CONTENT-PLAN.md`) |
| `videos/01-crunches-myth/` | Video 1 ka script (`script.json`) aur har line ki awaaz |
| `character2/poses/` | Naye 3D character ke 6 poses (transparent PNG): stand, squat, pushup, plank, walking, flex |
| `videos/01-short/` | Video 1, purane cartoon character ke saath: HyperFrames project, final MP4 (`renders/`) aur upload text (`UPLOAD.md`) |
| `videos/01-short-3d/` | Video 1, naye 3D character ke saath: HyperFrames project aur final MP4 (`renders/`) |
| `videos/01-full/` | Video 1 ki **lambi** 16:9 video (3D character): script, awaaz, HyperFrames project, MP4 (`renders/`), thumbnail aur `UPLOAD.md` |

## Video dobara banana (technical)

`videos/01-short` (ya `videos/01-short-3d`) mein:

```bash
python3 tools/build.py      # timing.json + script.json se index.html banata hai
python3 tools/sfx.py        # whoosh/pop/thud effects, timeline ke cue times par (assets/sfx.wav)
npx hyperframes check       # layout, safe area, timing ki jaanch
npx hyperframes render --quality delivery -o renders/kasrat-lab-01-crunches-myth.mp4
```

- Awaaz: Gemini TTS (voice "Puck"), har line transcribe kar ke check ki gayi.
- Captions: lafz ba lafz highlight, YouTube Shorts ke safe area (y 288 se 1248) ke andar.
- Dono characters original hain, kisi asli insaan ki shakal par nahi.

### Lambi video (`videos/01-full`)

```bash
python3 tools/tts_chapters.py                 # har chapter ki awaaz (audio/chNN.wav)
npx hyperframes transcribe audio/chNN.wav --model small --language hi --json   # word-level transcript (audio/transcripts/ mein rakha hai)
python3 tools/split_lines.py audio/transcripts  # chapters ko script ki 34 lines mein kaatna (audio/lNN.wav)
python3 tools/voice.py                        # lines ko ek track par: timing.json + assets/voice.wav
python3 tools/prep_poses.py 3d                # character ke poses (3d ya cartoon)
python3 tools/build.py && python3 tools/sfx.py
npx hyperframes check
npx hyperframes render --quality delivery --fps 30 -o renders/kasrat-lab-01-full.mp4
```

- `assets/voice.wav` aur `assets/sfx.wav` git mein nahi (bohat bade); upar ke `voice.py` aur `sfx.py` se dobara bante hain.
- Har line ko dobara transcribe kar ke script se milaya gaya; jahan whisper ka waqt ghalat tha wahan `split_lines.py` mein haath se cut likhe hain.
