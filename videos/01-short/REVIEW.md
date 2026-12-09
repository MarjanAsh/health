# Review: Short #1 "Roz 100 crunches"

## Checks run
- `npx hyperframes check`: ok. 0 errors.
  - Lint warnings left on purpose: the scenes live in one root file instead of sub-compositions (`nested_structure_needs_subcomposition`, `timeline_track_too_dense`). The film renders the same either way.
  - Safe-area warnings left on purpose: four caption groups reach TikTok's right rail. Every text sits inside the YouTube Shorts band (y 288 to 1248, x 104 to 880).
- `snapshot --review`: looked at the beat sheet, seams and phone sheet.
- Render: 1080x1920, 30 fps, H.264 + AAC 48 kHz stereo, 42.6 s, full decode clean. Loudness about -14.5 LUFS (YouTube's target is -14).

## Fixed during review
- Text sat under the Shorts top bar, the bottom title area and the right action rail. All text was moved into the clear band, with captions at the bottom of it.
- Pills overlapped each other and the captions (push-ups, plank, walk). They are now laid out in rows and columns above the character.
- Caption words ran together ("PHIRBHIPET"). The cause was the pop tween's from-state (scale 1.16) holding on words not yet spoken. It is now a `set` + `to`, and captions use a flex gap.
- The "100" punch did nothing because the span was inline. It is now `inline-block`.
- The CTA overlapped the last captions. It now sits under the headline.

## Sound
- Voice: Gemini TTS, each line transcribed back to confirm the words.
- Effects (`tools/sfx.py`, synthesised in code, seeded):
  - 6 whooshes on transitions, 20 pops on text, 1 thud on the MYTH stamp.
  - 10 to 18 dB under the voice at every cue (measured).
  - An audio model's opinion: no harsh or masking effects, 9/10. Its timestamps were off, so this is weak evidence. A person should listen once.
- No music on purpose: the uploader adds a trending track in the YouTube app at 10 to 15%.
