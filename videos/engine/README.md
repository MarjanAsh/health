# Kasrat Lab episode engine

One `episode.json` per topic makes both videos (a 9:16 Short and a 16:9 full video), three
thumbnails and the upload text. Everything is in the bright comic style of Video 1 (yellow /
blue / orange grounds, white rays, dots, ink-outlined text) with the final cartoon character
(Hara Pehlwan, `character/poses/`).

## Make an episode

```bash
cd videos
mkdir 03-topic && $EDITOR 03-topic/episode.json        # copy 02-garam-paani/episode.json as a start
python3 engine/build_short.py 03-topic --fake          # optional: layout check before any voice
python3 engine/build_full.py 03-topic --fake
python3 engine/tts.py 03-topic short                   # voice: record (1 request) + cut into lines
python3 engine/tts.py 03-topic full                    # voice: ~3 requests (blocks of whole chapters)
python3 engine/voice.py 03-topic short && python3 engine/voice.py 03-topic full
python3 engine/build_short.py 03-topic && python3 engine/sfx.py 03-topic/short
python3 engine/build_full.py 03-topic && python3 engine/sfx.py 03-topic/full
(cd 03-topic/short && npx --yes hyperframes@0.10.28 snapshot --at 2,8,15)   # look before rendering
python3 engine/finish.py 03-topic short                # check, render, CRF 20 encode, -14 LUFS, QA
python3 engine/finish.py 03-topic full
python3 engine/thumbs.py 03-topic                      # thumbnails/A-…, B-…, C-….jpg
python3 engine/upload.py 03-topic                      # UPLOAD.md (titles, descriptions, chapters, tags)
```

Then mark the topic ✅ in `channel/CONTENT-PLAN.md`, commit and push.

A Short on its own (a part 2 of a Short that did well, e.g. `04b-subah-5-minute-part-2`): an episode.json
with only `short`, and an `n` no real episode has (104); run the Short steps only and write its UPLOAD.md
by hand, with the earlier video as its Related video.

## Voice (Gemini TTS through the proxy, voice "Puck")

- Free tier: **10 requests a day per model**; the day turns at midnight Pacific time
  (1 PM Pakistan in winter, 12 PM in summer). An episode needs about 4 requests.
- `tts.py` tries `gemini-3.8-flash-tts`, then `gemini-3.1-flash-tts-preview`,
  `gemini-2.5-flash-preview-tts`, `gemini-2.5-pro-preview-tts`, `gemini-3.8-flash-lite-tts`.
  When a model's day is used up, the whole format is recorded again with the next one, so
  one video never mixes two voices. The model used is in `audio/<fmt>/model.txt`.
- `gemini-3.8-flash-lite-tts` is a last resort: its intonation is much flatter (pitch spread about
  half of the others'). `tts.py` stops rather than use it (pass `--lite` to allow it): wait for the
  reset (1 PM PKT) and record then. Other use of the same key can use up a day early (seen Dec 11). The 11 AM daily run shares its quota day with anything
  recorded after 1 PM the day before.
- A request sometimes ends with `RECITATION` or `SAFETY` instead of audio; `tts.py` retries,
  and each try counts against the day's 10.
- The voice sometimes reads a passage twice (seen: a whole chapter, block 1.7x as long). The
  full video's blocks are compared by seconds per letter; one outside 0.8-1.25x of the median
  is recorded again by itself (twice at most).
- No style prompt (the model sometimes reads it aloud). Every file ends in a ~0.18 s noise
  burst; the last 0.2 s is dropped.
- Cutting into lines: whisper (local, `hyperframes transcribe`, small model, Hindi) on
  pieces of at most ~22 s gives word times; each line break goes to the pause nearest the
  break whisper heard. `split-report.json` lists each cut and its speaking rate; lines far
  off the median rate are transcribed again on their own and listed for a check. Fix a bad
  cut by hand in episode.json: `"full": {"cuts": {"l15": [24.51, 28.83]}}` (seconds in that
  line's block file; `null` keeps the computed edge; set the next line's start too), then
  `python3 engine/tts.py <ep> full --recut` re-cuts only those lines in a second or two.
- Checking a doubtful break: cut a 5-7 s clip *centred* on it from the block file and run
  `hyperframes transcribe` on it (word times at a clip's very start or end are unreliable),
  then match the words to `silencedetect` pauses. A break between two lines is usually the
  longest pause near it (0.3-0.5 s).
- Do not cut two voices at once (two whispers on this 4-core CPU time out); `tts.py` gives whisper
  20 minutes a piece (HYPERFRAMES_TRANSCRIBE_TIMEOUT_MS).
- Whisper sometimes fails on a piece when the machine is busy (seen while a render ran): `tts.py`
  tries each piece 3 times and does not cache a block whose piece still failed. Its word times
  inside a piece can also drift; when a cut looks wrong, set it by hand at the real pause.
- Whisper is slow on this machine (~4-5x the audio length). The full video's cut takes
  about 25 minutes: run it in the background (not while rendering: they fight for the CPU)
  and build the Short meanwhile. Its words are cached in `audio/<fmt>/words-blkNN.json`.

## episode.json

```jsonc
{
 "n": 2, "slug": "02-garam-paani", "topic": "…",
 "voice": {"name": "Puck"},                       // optional "models": [...] to change the order
 "short": {"lines": [ LINE, … ]},                 // ~7 lines, ~45 s
 "full": {
   "chapters": [{"n": 0, "pill": "KASRAT LAB", "yt": "Shuruaat"},
                {"n": 1, "title": "SACH KYA HAI?", "label": "HISSA 1", "yt": "Kya charbi pighalti hai?"},
                {"n": 8, "pill": "YAAD RAKHO", "yt": "Yaad rakho", "card": false}],
   "lines": [ LINE with "ch", … ]                 // ~30 lines, ~3-4 min
 },
 "thumbs": {"A": {…}, "B": {…}, "C": {…}},       // see thumbs.py
 "upload": {"short": {…}, "full": {…}}            // see upload.py / 02-garam-paani
}
```

A **LINE** is `{"id", "pose", "cap", "tts", "show": [ELEMENT, …]}`:
- `pose`: thinking, stand, flex, walking, squat, pushup, plank, explaining, surprised, pointing, the body shapes
  patla (skinny), mota (round belly), murgi (big arms, thin legs), latki (push-up with sagging hips, the wrong
  form), plank-neeche and plank-upar (plank with the hips too low or too high) (see character/shapes), side-talk, sitting,
  the stretches akda (stiff: hand on neck and lower back), gardan (neck side stretch), twist (seated upper body twist),
  char-paaye (hands and knees) and edi (bottom to heels; the last two are wide side views), jacks (top of a jumping
  jack: arms up in a V, legs apart; with "act" jump beats it reads as jumping jacks), ek-taang (balancing on
  the right leg, left knee up, arms out to the sides; the balance challenge), plus any pose added with
  `add_pose.py` (see `BOX` in the builders and `IDLE` in `motion.py` for the list).
- Acting, all optional (`motion.py`): `"enter"` names the entrance (pop, slide-l, slide-r, drop,
  rise, spin, hop, zoom, flip; first scene: settle, tilt, bounce, lean, squash), otherwise it
  changes every scene by itself; `"idle"` picks the loop while the line plays; `"act": [["word",
  "hop"]]` puts an action on a word by hand: a beat (hop, jump, shake, nod, zoom, spin, squash,
  shiver, wince, puff, tilt) or a pose name (the character takes that pose on the word, then comes
  back); `"pose2": ["word", "surprised"]` switches to a second pose on a word and stays in it;
  `"auto": false` turns the automatic word actions off for a line; `"flip": true` mirrors the pose (Short).
- The character acts the words by itself (`plan_acts` in `motion.py`, Short and full): every
  spoken word gets a small talking bob, and a word in `WORD_ACTS` gets an action that means it,
  on that word: squat/baitho -> squat pose, chalo/qadam -> walking, mazboot/taqat -> flex,
  aap/comment/subscribe -> pointing, kyun/shayad -> thinking, achanak/tadaak -> surprised,
  nahi/ghalat/ruko -> head shake, haan/sahi -> nod, upar/utho -> jump, neeche/zameen -> squash,
  sardi/thand -> shiver, dard/akdi -> wince, tond/wazan -> puff, numbers -> hop, a "?" -> tilt.
  A swapped pose lasts about 1.6 s (or until the next line), then the line's own pose returns;
  actions keep 0.7 s apart (swaps 1.1 s) and stay clear of the entrance and the exit. The build
  prints what each scene does ("squat->squat, ruko~shake"); read it, and add words to
  `WORD_ACTS` or an `"act"` when a key word got nothing. Poses with no art yet (waving,
  sitting, running, tired) stand in with walking or a beat until they are made.
- `cap`: the caption in Roman Urdu (what is shown, word by word). `tts`: the same words in
  Devanagari (what the voice reads; write numbers as words: "आठ से नौ").
- Every element appears on a word of `cap`: `"at": "garam"`, `"garam#2"` (second time),
  `"kharch+0.6"`, or `"@"` (the line's first word; headings at `"@"` blur in). Offsets need
  a decimal point. A word that is not in the caption stops the build with a message.

### Elements (`show`)

| Element | Example |
|---|---|
| heading | `{"h1": "GARAM [PAANI]", "at": "@", "xl": true}` (`h2`, `h3`; `[ ]` = lime) |
| chip | `{"chip": "PET BHARA", "c": "red\|green\|dark\|lime", "at": "bhar"}` |
| pills | `{"pills": [["LIVER", "liver"], ["MEETHA", "meetha", "no"]]}` |
| checklist | `{"items": [["STRAW SE PIYO", "straw", "ok\|no\|n\|#hex"]]}` (n = numbered) |
| food tags | `{"foods": [["ANDA", "anda", "ok\|no"]]}` |
| struck myth | `{"strike": ["DRINK =", "CHARBI GAYAB"], "at": "@", "x": "nahi", "stamp": "MYTH", "stamp_at": "sakti"}` |
| numbered title | `{"num": 1, "title": "CHEENI KI JAGAH", "at": "number"}` |
| counter | `{"count": 4200, "fmt": "= {n}", "big": true, "style": "h1 xl lime", "at": "4000"}` |
| sticker | `{"sticker": "glass", "dumbbell" or "🍋", "at": "nimbu"}` (beside the character; any emoji; glass and dumbbell are drawn) |
| versus | `{"vs": [{"e": "🔥", "label": "GARAM", "val": "…", "c": "red", "at": "garam"}, {…}], "mid": "VS", "mid_at": "dono"}` |
| energy bars | `{"bars": true, "in": "khane", "out": "kharch"}` |
| meter | `{"meter": "FARQ", "fill": 0.07, "at": "farq"}` |
| doctor | `{"plus": true, "at": "@"}` |
| call to action | `{"cta": "follow\|subscribe", "at": "kasrat", "bump": "follow"}` |
| next page | `{"next": "comment"}` (the column so far leaves; the rest comes in on that word) |

Elements stack in one column (above the character in the Short, right of it in the full
video). Text wider than the column shrinks; a column taller than its box scales down. Keep
it to 3-4 elements per line, the Short to about 3.

### Split-screen line (Shorts: the "Myth Busted" series)

A Short line can be a split screen instead of a `show` column: two coloured halves with a
white divider, each half a label, an icon in a circle, a number that counts up on its word,
and a unit chip; a badge between the numbers, an optional stamp; the character stands smaller
on the divider. A split line has no `show` list (put `[]`).

```json
"split": {"L": {"label": "SAFEDI", "icon": "css:white", "val": "3.6", "unit": "GRAM PROTEIN", "at": "3.6", "c": "#FF6B2C"},
          "R": {"label": "ZARDI", "icon": "css:yolk", "val": "2.7", "unit": "GRAM PROTEIN", "at": "2.7", "c": "#2B9BF0"},
          "mid": "VS", "mid_at": "aur", "stamp": "MYTH", "stamp_at": "busted!"}
```

- `icon`: any emoji, or a drawn icon `css:white`, `css:yolk`, `css:egg`, `css:ghee` (jar), `css:oil` (bottle), `css:almond`, `css:gud` (jaggery lump), `css:cheeni` (two sugar cubes) (add more in short.css `.spi`).
- `val`: the number as said in the caption (the build stops if the line does not say it); `"?"` for a hook.
  Decimals count up with the same decimals ("3.6").
- Halves default to orange (left) and blue (right); `c` changes one. A label longer than 8 letters
  ("MOONGPHALI") is set smaller by itself so it stays inside its half.
- A number said as the line's last word has little time on screen before the next scene: anchor its
  side on an earlier word (it counts up for 0.7 s) and/or give the line `"rest": 0.3` (extra seconds after its words).
- The series: hook question on a split ("?" on both sides), 1-2 split lines with the numbers,
  a normal line with the meaning, "Myth busted!", and an end on a comment question plus
  "Agla sawaal: …? Kasrat Lab follow karo!" (the next Short of the series answers it).

### Short length and first ground (Dec 23 analytics)

Every Short stalled near 1,200 views, and only about 1 viewer in 1,500 subscribed. From Dec 24 a Short is
**20-25 s**: 4-5 short lines, about 50-58 spoken (Devanagari `tts`) words at this voice's ~0.4 s a word.
build_short.py warns when a Short (not a loop reel) runs past 27 s. Put a body change (`fx` grow / thin /
poof) in the first line, so something happens in the first 2 seconds.

`"ground0": 0-4` in episode.json picks the first scene's ground; the rest follow in turn from
yellow, blue, orange, purple, red (`#FFC531 #2B9BF0 #FF6B2C #8B5CF6 #F2545B`). The first frame is the
Short's cover on the Shorts shelf, so give each new Short a different `ground0` from the one before.
Episodes without it keep the old yellow / blue / orange turn. A line's `"ground"` still overrides its scene.

### Loop reel (one line that replays)

`"loop": true` in episode.json makes a reel of one short line (e.g. only "Gym jao!"): the four-pose rule is
off, the end hold is 1.6 s, and with no `cta` nothing is added at the end, so the reel replays. A heading can be
made bigger with `"px"`: `{"h1": "GYM", "xl": true, "px": 230, "at": "gym"}`.

### Body-shape effects (`fx`, Shorts)

A Short line can change the character's body on a word, the way fitness Shorts show a
muscle working. `fx` is a list on the line, next to `show`:

```json
"fx": [{"thin": "teen"},
       {"grow": "arms", "at": "kalaiyan#2", "to": 1.32, "ring": true},
       {"zoom": "arms", "at": "teen", "hold": 1.5, "scale": 1.7, "y": 1120}]
```

- `thin`: the character starts the scene thin and grey, then pops to full size on the word,
  with a cloud behind it and a "poof" sound.
- `grow`: that part of the body pumps up (masked copies of the pose, 1 → 1.12 → `to`) and a
  red ring draws round it; "pump" sound. `ring: false` drops the ring. A pose swap later on
  the same line hides the grow (the build warns), so put the grow after the last act word.
- `zoom`: the camera punches in on the part for `hold` seconds, then back; whoosh sound.
- `poof`: `{"poof": "word"}` puffs the cloud with a "poof" on that word; put it on the word where an
  `act` or `pose2` swaps the body shape (patla → mota → murgi, murgi → stand).
- Parts are ellipses on the pose picture, set in `REGIONS` in build_short.py: `stand` arms
  (both forearms) and legs, `flex` arms (the raised forearm) and biceps, `murgi` legs, `mota` belly,
  `latki` kamar (the sagging hips), `plank-neeche` kamar, `plank-upar` kooley (the raised hips),
  `pushup` kohni (the elbow). Add a part there, then check a
  snapshot that the ring sits on it.
- Give the grow time to be seen: at least about a second before the scene ends.

- `face` (Shorts and long videos): `{"face": "word", "hold": 1.2, "scale": 2.0}` punches the camera in
  on the character's face on that word, then back. The face is found from the red headband
  (`lib.face_xy`); lying poses need an entry in `lib.FACE_FIX`. Unless episode.json has
  `"autoface": false`, every other plain line (no fx, no broll, not a split) gets a gentle face
  zoom by itself (`broll.pick_face`); `"face": false` on a line keeps it off that line.

### Cutaways (`broll`, Shorts and long videos)

The user asked (20 Dec) for B-rolls of the characters, close-ups and more characters, so the
videos are not one stage all the way through. A line's `broll` list cuts away from the stage
for part of the line; captions stay on top:

```json
"broll": [{"img": "br-selfie", "at": "selfie!"},
          {"img": "br-treadmill", "at": "@", "to": "wazan,", "move": "left"},
          {"close": "pehlwan-close-shock", "at": "itni"}]
```

- `img`: a story picture from the episode's `broll/` folder (or `engine/assets/broll/`), cover-cropped
  to the frame. It drifts slowly (`move`: in, out, left, right, up; by default they take turns).
  Make Short pictures 9:16 (action in the middle, captions sit at about 60% of the height) and
  long-video pictures 16:9. The cropped copy in `<fmt>/assets/br-<img>.jpg` is made again whenever
  the picture in `broll/` is newer, so a placeholder can be swapped for the real picture.
- `close`: a close-up of the Pehlwan over a coloured ground with rays, punching in
  (`engine/assets/close/`: pehlwan-close-laugh, -shock, -serious, -facepalm, -ouch, -cold, -relief; add more with
  `add_close.py <name> <white-background png>`).
- `at` / `to`: first and last word on screen (default end: the next cutaway, else the line's end);
  `enter`: punch, slide, flash or iris (they take turns; back-to-back cutaways cut with a flash).
- A cutaway must stay at least 0.6 s; it covers the stage and its text, so keep the line's key number
  or heading outside it (anchor the text before `at` or after `to`).
- Pictures: made on the owner's Google Ultra route (Muse VPS `google_ultra`, mode create) with the
  character pictures as references by their raw GitHub links: `character/canva-export/stand_2.png`
  (Pehlwan) and `character/naveed/naveed-sheet.png` (Naveed bhai, the everyman of the stories:
  chubby, blue track suit). Ask for "no text anywhere"; check every picture before use.
- New poses from the same route: `side-talk` (three-quarter view, explaining), `sitting` (on a bench).

## Files

| File | Does |
|---|---|
| `lib.py` | caption timing, anchors, the element library, stickers (emoji → PNG with a white border), the flask logo |
| `build_short.py`, `build_full.py` | write `<fmt>/index.html` (+ `sfx-cues-plan.json`; the full one also `chapters.json`) |
| `short.css`, `full.css`, `elements.css` | the look; element sizes come from each format's `:root` variables |
| `tts.py`, `voice.py` | voice: record + cut, then lay on one track (`timing.json`, `assets/voice.wav`) |
| `sfx.py` | whoosh / pop / thud / pump / poof synthesised on the cue times (`assets/sfx.wav`) |
| `finish.py` | check → render → encode → QA |
| `thumbs.py`, `upload.py` | thumbnails and UPLOAD.md |
| `motion.py` | the character's acting: entrances, idle loops, beats, pose swaps, and the variety check |
| `add_pose.py` | adds a pose from a white-background picture (cut out, outlined, padded for both formats) |
| `broll.py`, `add_close.py` | cutaways (story pictures, close-ups) and automatic face zooms; adds a close-up picture |
| `assets/short`, `assets/full` | the character: raw poses (Short, thumbnails) and padded, shadowed poses (full; push-up mirrored) |

Big generated audio (`voice.wav`, `sfx.wav`, the raw blocks) is not committed; the line
files are, so a video can be rebuilt without new voice requests.

## Rules that stay

- Health claims must be true and safe; every episode ends with the doctor line.
- Thumbnails and titles only promise what the video shows.
- A big number on screen is the number being said. A numbered title (`num`) must be said in its
  line ("number 2", "doosra", "teesra"...) and its title holds no other number; to show a
  quantity ("do minute", "teen round") use a heading with the number in it (`"h1": "[2] MINUTE"`).
  A numbered list (`"n"`) item must not start with a number of its own ("1 · 30 SEC"): use ticks.
  The build stops with a message on either.
- The character acts the line out, and no two reels move alike. From episode 5 on the build stops
  if a Short opens thinking -> stand (the old routine), opens on the same pose as the previous
  Short, or uses fewer than 4 poses; or if thinking + stand fill more than half the full video.
  Pick poses for what is said (surprised on a twist, pointing at "aap", sitting for "baithe
  rehna", tired after effort) and add a beat or a pose swap on the line's key word.
- Captions in Roman Urdu; voice in Hindi script so the voice model pronounces it.

### whisper-cli crashes with SIGILL (Dec 25)

If `tts.py` prints `whisper-cli crashed (SIGILL)`, the cached whisper build was compiled for another CPU. Rebuild it once for this machine, then run `tts.py` again (it reuses the recorded blocks, so no voice quota is spent):

```
cd ~/.cache/hyperframes/whisper/whisper.cpp
cmake -S . -B build -DGGML_NATIVE=OFF -DGGML_AVX=ON -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON -DCMAKE_BUILD_TYPE=Release
cmake --build build -j4 --config Release
```

Cuts made while whisper was crashing are guesses: check the report's rates and the end-of-block lines by hand.
