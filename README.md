# Hara Pehlwan: YouTube Shorts channel (sehat aur exercise)

👉 **Shuru karne ke liye ye file kholein: [SHURU-YAHAN-SE.md](SHURU-YAHAN-SE.md)**

## Folders

| Folder | Kya hai |
|---|---|
| `character/poses/` | Hara Pehlwan ke 7 poses (transparent PNG): stand, thinking, squat, pushup, plank, walking, flex |
| `character/canva-export/` | Wahi poses, safed background par (asal Canva export) |
| `channel/` | Logo, banner aur 30 videos ka plan (`CONTENT-PLAN.md`) |
| `videos/01-crunches-myth/` | Video 1 ka script (`script.json`) aur har line ki awaaz |
| `videos/01-short/` | Video 1 ka HyperFrames project, final MP4 (`renders/`) aur upload text (`UPLOAD.md`) |

## Video dobara banana (technical)

`videos/01-short` mein:

```bash
python3 tools/build.py      # timing.json + script.json se index.html banata hai
python3 tools/sfx.py        # whoosh/pop/thud effects, timeline ke cue times par (assets/sfx.wav)
npx hyperframes check       # layout, safe area, timing ki jaanch
npx hyperframes render --quality delivery -o renders/hara-pehlwan-01-crunches-myth.mp4
```

- Awaaz: Gemini TTS (voice "Puck"), har line transcribe kar ke check ki gayi.
- Captions: lafz ba lafz highlight, YouTube Shorts ke safe area (y 288 se 1248) ke andar.
- Character ek original cartoon hai, kisi asli insaan ki shakal par nahi.
