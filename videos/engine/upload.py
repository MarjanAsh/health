"""Writes <episode>/UPLOAD.md: copy-paste titles, descriptions (with YouTube chapters), tags,
pinned comments, thumbnails and upload settings for the Short and the full video, in Roman Urdu.

usage: python3 engine/upload.py <episode dir>      (after build_full.py wrote full/chapters.json)"""
import json, os, sys

EP = os.path.abspath(sys.argv[1]); ep = json.load(open(f"{EP}/episode.json"))
U = ep["upload"]; S, F = U["short"], U["full"]; slug = ep["slug"]; n = ep["n"]
chapters = json.load(open(f"{EP}/full/chapters.json"))
T = ep["thumbs"]


def mmss(t): t = int(t); return f"{t // 60}:{t % 60:02d}"


def dur(p):
    import subprocess
    try: return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
    except Exception: return None


sf = f"videos/{slug}/short/renders/kasrat-lab-{slug}-short.mp4"; ff = f"videos/{slug}/full/renders/kasrat-lab-{slug}-full.mp4"
sd = dur(os.path.join(EP, "..", "..", sf)); fd = dur(os.path.join(EP, "..", "..", ff))
POSE = {"thinking": "sochta hua pehlwan", "flex": "baazu dikhata pehlwan", "stand": "khada pehlwan",
        "walking": "chalta hua pehlwan", "squat": "squat karta pehlwan", "pushup": "push-up karta pehlwan",
        "plank": "plank karta pehlwan",
        "akda": "akda hua pehlwan (gardan aur kamar par haath)", "gardan": "gardan stretch karta pehlwan", "mota": "mota pehlwan", "surprised": "hairan pehlwan", "pointing": "ungli dikhata pehlwan"}
thumb_desc = {
    "A": f'Peela background, {POSE.get(T["A"].get("pose"), "pehlwan")}: **"{T["A"]["l1"]} {T["A"]["l2"]} {T["A"]["stamp"]}"** + "{T["A"]["sub"]}"',
    "B": f'Aadha laal ❌ **"{T["B"]["left"]}"** ({T["B"]["left_tag"]}), aadha hara ✅ **"{T["B"]["right"]}"** ({T["B"]["right_tag"]})',
    "C": f'Laal background, bada **"{T["C"]["num"]}"**: **"{T["C"]["top"]} {T["C"]["word"]}"** + "{T["C"]["chip"]}"',
}
# per-episode text (episode.json upload.full), with Video 2's values as the fallback
PREV = F.get("prev", {"n": 1, "about": "pet ki charbi ka asal formula"})
ASK = F.get("ask", "Aap subah sab se pehle kya peete ho?")
PLAYLIST = F.get("playlist", "Fitness Myths Ka Sach")
DOC = "⚠️ Ye video sirf maloomat ke liye hai, ilaaj nahi. Koi bimari ho to pehle apne doctor se mashwara karein."
SRC = f"📚 Source: {F['sources']}\n\n" if F.get("sources") else ""
full_desc = (F["intro"] + "\n\nIs video mein:\n" + "\n".join(f"✅ {p}" for p in F["points"]) + "\n\n" + SRC
             + "\n".join(f"{mmss(c['t'])} {c['title']}" for c in chapters) + "\n\n"
             + f"📌 Pichli video ({PREV['about']}): [yahan Video {PREV['n']} ka link paste karein]\n\n"
             + f"{ASK}{'' if 'comment' in ASK.lower() else ' Comment mein batao!'} 👇\nAisi aur videos ke liye Kasrat Lab ko SUBSCRIBE karo. 💪\n\n"
             + DOC + "\n\n" + " ".join(F["hashtags"]))
short_desc = S["description"] + "\n\n" + " ".join(S["hashtags"])

md = f"""# Video {n} upload: "{ep['topic']}" (copy-paste ke liye)

Is topic ki **do videos** hain: pehle **lambi video**, phir **Short**.

| | File | Lambai |
|---|---|---|
| Lambi video (16:9, Videos section) | `{ff}` | {mmss(fd) if fd else '?'} |
| Short (9:16) | `{sf}` | {round(sd) if sd else '?'} second |

**Thumbnails (lambi video ke liye, folder `videos/{slug}/thumbnails/`):**

| | File | Kya dikhata hai |
|---|---|---|
| ⭐ A | `{T['A']['name']}.jpg` | {thumb_desc['A']} |
| B | `{T['B']['name']}.jpg` | {thumb_desc['B']} |
| C | `{T['C']['name']}.jpg` | {thumb_desc['C']} |

**Sab se pehle A lagayein.** Computer par YouTube Studio ho to **Test & compare** mein A, B, C teeno daal dein. Teeno ki baat video mein sach sabit hoti hai (koi jhoota daawa nahi).

---

## 1) Lambi video

### Title

```
{F['title']}
```

### Description

```
{full_desc}
```

> Timestamps ki wajah se YouTube khud **chapters** bana deta hai. In ko na badlein.
> "[yahan Video {PREV['n']} ka link paste karein]" ki jagah Video {PREV['n']} (lambi) ka link daalein (YouTube par video → Share → Copy link).

### Tags ("Show more" ke andar)

```
{', '.join(F['tags'])}
```

### Upload ke waqt

| Sawal | Jawab |
|---|---|
| Thumbnail | `{T['A']['name']}.jpg` (ya Test & compare: A, B, C) |
| Playlist | **{PLAYLIST}**{F.get("playlist_note", "")} |
| Audience / Made for kids? | **No, it's not made for kids** |
| Altered or synthetic content? | **No** (saaf cartoon character hai) |
| Language / Category | **Hindi** / **Education** |
| End screen | **"1 video, 1 subscribe"** template (Video {PREV['n']} ko "video" mein chunein) |
| Visibility | **Public** |

### Pin wala comment

```
{F['pinned']}
```

---

## 2) Short

### Title

```
{S['title']}
```

### Description

```
{short_desc}
```

### Tags

```
{', '.join(S['tags'])}
```

### Upload ke waqt

| Sawal | Jawab |
|---|---|
| Audience / Made for kids? | **No, it's not made for kids** |
| Altered or synthetic content? | **No** |
| Visibility | **Public** |
| Related video | Upar wali **lambi video** (Video {n}) chunein (feature khulne ke baad) |
| Cover | Cover par tap kar ke **pehla frame** chunein (title wala); warna YouTube beech ka koi frame laga deta hai |
| Sound | Original sound 100%; trending gaana daalein to 10-15% |

### Pin wala comment

```
{S['pinned']}
```

---

⏰ **Waqt:** Short shaam 7 se 9 baje (Pakistan time) ke beech. Lambi video us se pehle ya usi waqt.
Pehle 1 ghante mein har comment ka jawab dein.
"""
open(f"{EP}/UPLOAD.md", "w").write(md)
print("wrote", f"{EP}/UPLOAD.md")
