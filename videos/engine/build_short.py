"""Builds <episode>/short/index.html (1080x1920) from episode.json + short/timing.json.

usage: python3 engine/build_short.py <episode dir> [--fake]   (--fake: timing from text, for layout work)
One scene per line: a flat ground (yellow / blue / orange in turn) with rays and dots, the
character, the line's "show" elements in the clear band above it, and word-by-word captions.
Writes short/index.html and short/sfx-cues-plan.json (for sfx.py)."""
import json, os, shutil, sys, wave
from PIL import Image, ImageOps
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import ENGINE, Line, JS_HEAD, SPLIT_C, caption_groups, caption_html, face_xy, project_files, show, split_html, word_times
import broll
from motion import beat_js, check_variety, enter_js, idle_js, pick_enter, pick_idle, plan_acts, talk_js

EP = os.path.abspath(sys.argv[1]); P = f"{EP}/short"
ep = json.load(open(f"{EP}/episode.json")); lines = ep["short"]["lines"]
_prev = [d for d in os.listdir(os.path.dirname(EP)) if d.startswith(f"{ep.get('n', 0) - 1:02d}-") and os.path.exists(f"{os.path.dirname(EP)}/{d}/episode.json")]
check_variety(ep, json.load(open(f"{os.path.dirname(EP)}/{_prev[0]}/episode.json")) if _prev else None)
project_files(P, f"{ep['slug']}-short")
W, H, END_HOLD, TR = 1080, 1920, 2.0, 0.38
if ep.get("loop"): END_HOLD = 1.6     # a loop reel: one short line, no CTA, ends soon so it replays

if "--fake" in sys.argv:
    t = 0.12; timing = []
    for l in lines:
        d = len(l["cap"].split()) / 2.8 + 0.3
        timing.append({"id": l["id"], "start": round(t, 3), "dur": round(d, 3), "speech": [0.1, round(d - 0.1, 3)], "pauses": []}); t += d + 0.2
    VO_LEN = t
else:
    timing = json.load(open(f"{P}/timing.json"))
    with wave.open(f"{P}/assets/voice.wav") as wf: VO_LEN = round(wf.getnframes() / wf.getframerate(), 3)
T = {x["id"]: x for x in timing}
TOTAL = round(timing[-1]["start"] + timing[-1]["speech"][1] + END_HOLD, 2)
WORDS = {l["id"]: word_times(l["cap"], T[l["id"]]) for l in lines}
groups = caption_groups(lines, WORDS, 3, TOTAL, 0.45)
def upright(pose):
    f = f"{ENGINE}/assets/short/{pose}.png"
    if not os.path.exists(f): return False
    w_, h_ = Image.open(f).size; return h_ > w_ * 1.1
# face zooms: a line's fx {"face": "word"}; and, unless episode.json says "autoface": false, a punch-in on
# every other plain line (broll.pick_face)
if ep.get("autoface", True):
    for lid, word in broll.pick_face(lines, lambda i: WORDS[i], upright).items():
        next(l for l in lines if l["id"] == lid).setdefault("fx", []).append({"face": word, "scale": 1.7, "hold": 1.1, "auto": True})
v = {l["id"]: round(T[l["id"]]["start"] + T[l["id"]]["speech"][0], 3) for l in lines}

# grounds in turn; "ground0" (0-4) picks the first one, so a Short's first frame (its cover on the
# Shorts shelf) need not be yellow like the one before it. Old episodes have none and stay as they were.
GROUNDS = ["#FFC531", "#2B9BF0", "#FF6B2C", "#8B5CF6", "#F2545B"]
G0 = ep.get("ground0")
scenes = []
for k, l in enumerate(lines):
    s = 0.0 if k == 0 else v[l["id"]] - 0.12 - TR
    g = GROUNDS[k % 3] if G0 is None else GROUNDS[(G0 + k) % len(GROUNDS)]
    scenes.append({"id": l["id"], "pose": l["pose"], "g": l.get("ground", g), "start": round(s, 3), "split": l.get("split")})
for k, s in enumerate(scenes):
    s["end"] = round(scenes[k + 1]["start"] + TR, 3) if k + 1 < len(scenes) else TOTAL

# character: centred under the text band; size and top per pose.
# Layers: -ac (beats) > -tk (talking bob) > a stack per pose: -en (entrance, shown/hidden) > -bt (swap pop) > -char (idle)
CX = 492
BOX = {"thinking": ("h", 930, 700), "stand": ("h", 880, 735), "squat": ("h", 720, 690), "pushup": ("w", 860, 720),
       "plank": ("w", 860, 790), "plank-neeche": ("w", 860, 752), "plank-upar": ("w", 860, 760), "walking": ("h", 850, 760), "flex": ("h", 860, 770), "explaining": ("h", 880, 735),
       "surprised": ("h", 880, 735), "pointing": ("h", 880, 735), "side-talk": ("h", 880, 735), "waving": ("h", 880, 735), "sitting": ("h", 760, 800),
       "running": ("h", 820, 770), "tired": ("h", 800, 790),
       "patla": ("h", 880, 735), "mota": ("h", 880, 735), "murgi": ("h", 880, 735), "latki": ("w", 860, 700),
       "akda": ("h", 880, 735), "gardan": ("h", 880, 735), "twist": ("h", 800, 760), "edi": ("w", 860, 770), "char-paaye": ("w", 860, 655),
       "jacks": ("h", 940, 690), "ek-taang": ("w", 860, 790)}
SPLIT_SCALE, SPLIT_CX = 0.78, 540
def bx(pose, scl=1.0):
    """(kind, size, top) of a pose, scaled about its feet (a split scene shows the character smaller)."""
    kind, size, top = BOX[pose]
    if scl == 1.0: return kind, size, top
    nw, nh = Image.open(f"{ENGINE}/assets/short/{pose}.png").size
    h = size if kind == "h" else size * nh / nw
    return kind, size * scl, round(top + h - h * scl)
# Body-shape effects on a line ("fx"): a muscle that pumps up with a red ring round it (grow), a
# close-up on it (zoom), a body that starts thin and grey and pops to full size (thin), and a puff of
# cloud with a "poof" on a word (poof: put it on the word where the line swaps to another body shape).
# A region is one or more ellipses on the pose image, as fractions of its size: (cx, cy, rx, ry).
REGIONS = {"stand": {"arms": [(0.115, 0.435, 0.105, 0.062), (0.885, 0.435, 0.105, 0.062)],
                     "legs": [(0.323, 0.785, 0.105, 0.085), (0.676, 0.785, 0.105, 0.085)]},
           "murgi": {"legs": [(0.335, 0.785, 0.08, 0.085), (0.665, 0.785, 0.08, 0.085)]},
           "mota": {"belly": [(0.515, 0.53, 0.30, 0.095)]},
           "latki": {"kamar": [(0.45, 0.70, 0.16, 0.2)]},
           "plank-neeche": {"kamar": [(0.56, 0.72, 0.13, 0.24)]}, "plank-upar": {"kooley": [(0.56, 0.30, 0.13, 0.25)]}, "pushup": {"kohni": [(0.735, 0.60, 0.075, 0.13)]},
           "flex": {"arms": [(0.105, 0.165, 0.085, 0.055)], "biceps": [(0.15, 0.225, 0.1, 0.06)]}}
def region(pose, name, sid):
    r = REGIONS.get(pose, {}).get(name)
    if not r: raise SystemExit(f"{sid}: fx region '{name}' is not drawn on pose '{pose}' (REGIONS: { {k: sorted(v) for k, v in REGIONS.items()} })")
    return r
def grow_layers(sid, pose, img, fx, bw, bh):
    """Copies of the pose over itself, each masked to a soft ellipse round a muscle (they scale up on the word)."""
    out = []
    for j, f in enumerate(e for e in fx if "grow" in e):
        for m, (cx, cy, rx, ry) in enumerate(region(pose, f["grow"], sid)):
            gid = f"{sid}-g{j}{m}"; X, Y = cx * 100, cy * 100
            mask = f"radial-gradient(ellipse {rx * 100:.1f}% {ry * 100:.1f}% at {X:.1f}% {Y:.1f}%,#000 72%,transparent 100%)"
            out.append(f'<div id="{gid}" class="cfill" style="-webkit-mask-image:{mask};mask-image:{mask};transform-origin:{X:.1f}% {Y:.1f}%">'
                       f'<img class="cfill" src="assets/{img}" alt=""></div>')
            if f.get("ring", True):    # drawn in the box's own pixels, so the stroke is even all round
                k = f.get("to", 1.3) * 1.12
                out.append(f'<svg id="{gid}-r" class="cfill ring" viewBox="0 0 {bw:.0f} {bh:.0f}">'
                           f'<ellipse cx="{cx * bw:.1f}" cy="{cy * bh:.1f}" rx="{rx * bw * k:.1f}" ry="{ry * bh * k:.1f}" pathLength="100"/></svg>')
    return "".join(out)
def asset(pose, flip):
    """Copies the pose into the project (mirrored when flip) and returns its file name and size."""
    name = f"{pose}{'-flip' if flip else ''}.png"; im = Image.open(f"{ENGINE}/assets/short/{pose}.png")
    if flip: ImageOps.mirror(im).save(f"{P}/assets/{name}")
    else: shutil.copy(f"{ENGINE}/assets/short/{pose}.png", f"{P}/assets/{name}")
    return name, im.size
def char_html(sid, pose, flip=False, hidden=False, feet=None, scl=1.0, CX=CX, fx=()):
    """feet: stand on this line (a swapped-in pose stands where the scene's own pose stands)."""
    if pose not in BOX: raise SystemExit(f"{sid}: pose '{pose}' has no size in BOX (poses: {sorted(BOX)})")
    name, (nw, nh) = asset(pose, flip); kind, size, top = bx(pose, scl)
    w, h = (size, size * nh / nw) if kind == "w" else (size * nw / nh, size)
    if feet is not None:
        if feet - h < top - 150: w, h = w * (feet - top + 150) / h, feet - top + 150   # not up into the text band
        top = round(feet - h)
    sw = w * (0.92 if kind == "w" else 0.85)
    floor = "" if hidden else f'<div id="{sid}-fl" class="floor" data-layout-ignore style="left:{CX - sw / 2:.0f}px;width:{sw:.0f}px;top:{top + h - 48:.0f}px"></div>'
    return (floor + f'<div id="{sid}-en" class="cbox" style="left:{CX - w / 2:.0f}px;top:{top}px;width:{w:.0f}px;height:{h:.0f}px{";opacity:0" if hidden else ""}">'
            + (f'<div id="{sid}-bt" class="cfill"><div id="{sid}-char" class="cfill"><img class="cfill" src="assets/{name}" alt="">{grow_layers(sid, pose, name, fx, w, h)}</div></div></div>'
               if any("grow" in e for e in fx) else
               f'<div id="{sid}-bt" class="cfill"><img id="{sid}-char" class="cfill" src="assets/{name}" alt=""></div></div>'))

JS, CUES = [], []
LN = {l["id"]: l for l in lines}; HAVE = {f[:-4] for f in os.listdir(f"{ENGINE}/assets/short") if f.endswith(".png")}

# the acting plan: when each scene's character swaps pose, beats and bobs, word by word (motion.py)
for k, sc in enumerate(scenes):
    sid = sc["id"]; l = LN[sid]
    sc["te"] = 0 if k == 0 else sc["start"] + TR * 0.5
    sc["b"] = sc["end"] - (TR + 0.1 if k + 1 < len(scenes) else 0.2)
    L = Line(l, WORDS[sid], v[sid], sc["end"], "short", f"{P}/assets", [], [])
    sc["plan"] = plan_acts([(l, WORDS[sid], L.A, v[sid], sc["b"])], sc["pose"], HAVE, sc["te"] + 0.8, sc["b"])
    sc["stacks"] = {sc["pose"]: sid}
    for t, pose in sc["plan"]["switches"]:
        if pose not in sc["stacks"]: sc["stacks"][pose] = sid + "bcdefgh"[len(sc["stacks"]) - 1]

def actor_html(sc, flip):
    scl, cx = (SPLIT_SCALE, SPLIT_CX) if sc.get("split") else (1.0, CX)
    kind, size, top = bx(sc["pose"], scl); nw, nh = Image.open(f"{ENGINE}/assets/short/{sc['pose']}.png").size
    feet = top + (size if kind == "h" else size * nh / nw)
    o = f"transform-origin:{cx}px {feet:.0f}px"
    fx = LN[sc["id"]].get("fx", [])
    stacks = "".join(char_html(st, pose, flip, st != sc["id"], None if st == sc["id"] else feet, scl, cx, fx if st == sc["id"] else ())
                     for pose, st in sc["stacks"].items())
    inner = (f'<div id="{sc["id"]}-ac" class="actor" style="{o}"><div id="{sc["id"]}-tk" class="actor" style="{o}">'
             f'{stacks}</div></div>')
    if not fx: return inner
    w = size if kind == "w" else size * nw / nh; h = feet - top; left = cx - w / 2
    zx, zy = cx, top + h * 0.4
    for e in fx:
        if "zoom" in e:
            r = region(sc["pose"], e["zoom"], sc["id"])
            zx = left + w * sum(c[0] for c in r) / len(r); zy = top + h * sum(c[1] for c in r) / len(r)
        if "face" in e:
            fxf, fyf = face_xy(f"{ENGINE}/assets/short/{sc['pose']}.png", sc["pose"])
            zx, zy = left + w * fxf, top + h * fyf
    sc["fxo"] = (zx, zy, cx, feet, top + h * 0.45)
    poof = f'<div id="{sc["id"]}-pf" class="poof" data-layout-ignore style="left:{cx - 380:.0f}px;top:{top + h * 0.42 - 310:.0f}px"></div>'
    return (f'<div id="{sc["id"]}-zm" class="actor" style="transform-origin:{zx:.0f}px {zy:.0f}px">{poof}'
            f'<div id="{sc["id"]}-sh" class="actor" style="transform-origin:{cx}px {feet:.0f}px">{inner}</div></div>')

scene_html = []
for k, (l, sc) in enumerate(zip(lines, scenes)):
    L = Line(l, WORDS[l["id"]], v[l["id"]], sc["end"] - (TR if k + 1 < len(scenes) else 0), "short", f"{P}/assets", JS, CUES)
    sp = l.get("split")
    if sp and l.get("show"): raise SystemExit(f"{l['id']}: a split line shows its two panels only (no 'show' list)")
    body = split_html(L, sp) if sp else show(L, l.get("show", []))
    ground = f"--g:linear-gradient(90deg,{sp['L'].get('c', SPLIT_C[0])} 0 50%,{sp['R'].get('c', SPLIT_C[1])} 50% 100%)" if sp else f"--g:{sc['g']}"
    scene_html.append(f'''
      <div id="sc-{sc['id']}" class="clip scene" data-start="{sc['start']}" data-duration="{round(sc['end'] - sc['start'], 3)}" data-track-index="{1 + k % 2}" data-track-kind="graphics" style="z-index:{k + 1}">
        <div id="{sc['id']}-in" class="inner" style="{ground}">
          <div id="{sc['id']}-rays" class="rays" data-layout-ignore{' style="opacity:.4"' if sp else ''}></div><div class="dots" data-layout-ignore></div>{'<div class="spdiv" data-layout-ignore></div>' if sp else ''}
          {actor_html(sc, l.get("flip", False))}
          {body}
        </div>
      </div>''')

# cutaways (broll.py): story pictures and close-ups over the scenes, under the captions
def _end_of(lid):
    k = next(i for i, l in enumerate(lines) if l["id"] == lid)
    ve = T[lid]["start"] + T[lid]["speech"][1] + 0.3
    return min(ve, v[lines[k + 1]["id"]] - 0.1) if k + 1 < len(lines) else TOTAL - 0.6
broll_html, BR_SPANS = broll.build("short", lines, lambda lid: Line(LN[lid], WORDS[lid], v[lid], TOTAL, "short", f"{P}/assets", [], []),
                                   _end_of, EP, P, JS, CUES, W, H, 45)

# scenes: transitions (iris / slide in turn), rays, then the character acts (motion.py):
# an entrance that changes scene to scene, an idle loop, and the words acted out (swaps, beats, bobs)
SJ = []; N = ep.get("n", 0); prev_enter = None
for k, sc in enumerate(scenes):
    sid, t0, dur = sc["id"], sc["start"], sc["end"] - sc["start"]; l = LN[sid]
    SJ.append(f'tl.fromTo("#{sid}-rays",{{rotation:0}},{{rotation:{dur * 4:.1f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    if k:
        prev = scenes[k - 1]["id"]
        if k % 2:
            SJ.append(f'tl.fromTo("#{sid}-in",{{clipPath:"circle(0% at 50% 45%)"}},{{clipPath:"circle(78% at 50% 45%)",duration:{TR},ease:"power2.inOut"}},{t0:.3f});')
        else:
            SJ.append(f'tl.fromTo("#{sid}-in",{{xPercent:100}},{{xPercent:0,duration:{TR},ease:"power3.out"}},{t0:.3f});')
            SJ.append(f'tl.to("#{prev}-in",{{xPercent:-45,duration:{TR},ease:"power3.in"}},{t0:.3f});')
        CUES.append((round(t0, 3), "whoosh", f"{sid} in"))
    ent = pick_enter(N, k, prev_enter, l); prev_enter = ent
    te = sc["te"]
    SJ += enter_js(f"#{sid}-en", ent, te)
    if k: SJ.append(f'tl.fromTo("#{sid}-fl",{{scaleX:0,opacity:0}},{{scaleX:1,opacity:1,duration:.35,ease:"power2.out"}},{te + 0.25:.3f});')
    sc["enter"] = ent
    a = max(v[sid] + 0.4, te + 0.75); b = sc["b"]; pl = sc["plan"]; ST = sc["stacks"]
    SJ += idle_js(f"#{sid}-char", pick_idle(sc["pose"], N, k, l), a, b - a)   # runs on, hidden or not
    cur = sc["pose"]; sw = pl["switches"]
    for j, (t, pose) in enumerate(sw):
        SJ.append(f'tl.set("#{ST[cur]}-en",{{opacity:0}},{t:.3f});')
        SJ.append(f'tl.set("#{ST[pose]}-en",{{opacity:1}},{t:.3f});')
        SJ.append(f'tl.fromTo("#{ST[pose]}-bt",{{scaleX:1.15,scaleY:.8}},{{scaleX:1,scaleY:1,duration:.45,ease:"elastic.out(1,.35)",immediateRender:false}},{t:.3f});')
        if pose != sc["pose"]:
            t1 = sw[j + 1][0] if j + 1 < len(sw) else b
            SJ += idle_js(f"#{ST[pose]}-char", pick_idle(pose, N, k + j + 1, {}), t + 0.45, t1 - t - 0.5)
            CUES.append((round(t, 3), "pop", f"{sid} {pose}"))
        cur = pose
    for t, kind in pl["beats"]: SJ += beat_js(f"#{sid}-ac", kind, t)
    for t, st in pl["talk"]: SJ += talk_js(f"#{sid}-tk", t, st)
    LA = Line(l, WORDS[sid], v[sid], sc["end"], "short", f"{P}/assets", [], [])
    for j, e in enumerate(x for x in l.get("fx", []) if "grow" in x):
        t = LA.A(e["at"], -0.05); to = e.get("to", 1.3)
        if any(ts > t for ts, _ in pl["switches"]): print(f"  warning {sid}: a pose swap after the grow hides it; drop the act/pose2 on this line")
        for m in range(len(region(sc["pose"], e["grow"], sid))):
            g = f"#{sid}-g{j}{m}"
            SJ.append(f'tl.fromTo("{g}",{{scale:1}},{{scale:1.12,duration:.14,ease:"power2.out",immediateRender:false}},{t:.3f});')
            SJ.append(f'tl.to("{g}",{{scale:1.02,duration:.12,ease:"power2.in"}},{t + 0.14:.3f});')
            SJ.append(f'tl.to("{g}",{{scale:{to},duration:.6,ease:"elastic.out(1,.45)"}},{t + 0.26:.3f});')
            if e.get("ring", True):
                SJ.append(f'tl.fromTo("{g}-r ellipse",{{strokeDashoffset:100,opacity:1}},{{strokeDashoffset:0,opacity:1,duration:.4,ease:"power2.out",immediateRender:false}},{t + 0.3:.3f});')
        CUES.append((round(t, 3), "pump", f"{sid} grow"))
    for e in l.get("fx", []):
        if "zoom" in e:
            zx, zy = sc["fxo"][:2]; t = LA.A(e["at"], -0.1); hold = e.get("hold", 1.4); S = e.get("scale", 1.8)
            SJ.append(f'tl.to("#{sid}-zm",{{scale:{S},x:{540 - zx:.0f},y:{e.get("y", 1120) - zy:.0f},duration:.4,ease:"power3.out"}},{t:.3f});')
            SJ.append(f'tl.to("#{sid}-zm",{{scale:1,x:0,y:0,duration:.45,ease:"power3.inOut"}},{min(t + hold, sc["b"] - 0.5):.3f});')
            CUES.append((round(t, 3), "whoosh", f"{sid} zoom"))
        if "face" in e:
            zx, zy = sc["fxo"][:2]; t = LA.A(e["face"], -0.12); hold = e.get("hold", 1.3); S = e.get("scale", 2.0)
            if min(t + hold, sc["b"] - 0.45) - t < 0.6:
                print(f"  warning {sid}: face zoom on '{e['face']}' is too near the scene's end; skipped"); continue
            SJ.append(f'tl.to("#{sid}-zm",{{scale:{S},x:{540 - zx:.0f},y:{e.get("y", 870) - zy:.0f},duration:.32,ease:"power3.out"}},{t:.3f});')
            SJ.append(f'tl.to("#{sid}-zm",{{scale:1,x:0,y:0,duration:.4,ease:"power3.inOut"}},{min(t + hold, sc["b"] - 0.45):.3f});')
            if not e.get("auto"): CUES.append((round(t, 3), "whoosh", f"{sid} face"))
        if "poof" in e:
            t = LA.A(e["poof"], -0.05)
            SJ.append(f'tl.fromTo("#{sid}-pf",{{scale:.3,opacity:.95}},{{scale:1.5,opacity:0,duration:.55,ease:"power2.out",immediateRender:false}},{t - 0.05:.3f});')
            CUES.append((round(t - 0.05, 3), "poof", f"{sid} poof"))
        if "thin" in e:
            t = LA.A(e["thin"], -0.05)
            SJ.append(f'tl.set("#{sid}-sh",{{scaleX:.68,scaleY:1.03,filter:"saturate(.25) brightness(1.06)"}},{max(0.0, sc["start"] - 0.01):.3f});')
            SJ.append(f'tl.to("#{sid}-sh",{{scaleX:1,scaleY:1,filter:"saturate(1) brightness(1)",duration:.7,ease:"elastic.out(1,.4)"}},{t:.3f});')
            SJ.append(f'tl.fromTo("#{sid}-pf",{{scale:.3,opacity:.95}},{{scale:1.5,opacity:0,duration:.55,ease:"power2.out",immediateRender:false}},{t - 0.05:.3f});')
            CUES.append((round(t - 0.05, 3), "poof", f"{sid} thin->full"))
print("short acting:", " ".join(f"{sc['id']}:{sc['pose']}/{sc['enter']}" for sc in scenes))
for sc in scenes:
    pl = sc["plan"]; at = lambda t: min(WORDS[sc["id"]], key=lambda w: abs(w[1] - 0.05 - t))[0]
    print(f"  {sc['id']}:", ", ".join([f"{at(t)}->{p}" for t, p in pl["switches"]] + [f"{at(t)}~{b}" for t, b in pl["beats"]]),
          f"| {len(pl['talk'])} bobs")

css = open(f"{ENGINE}/short.css").read() + open(f"{ENGINE}/elements.css").read() + broll.CSS
data = json.dumps({"groups": groups, "total": TOTAL})
page = f'''<!doctype html>
<html lang="en" data-composition-variables='[{{"id":"color-accent","type":"color","label":"Accent","default":"#E8262A"}},{{"id":"color-word","type":"color","label":"Active caption word","default":"#B8F23A"}}]'>
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>{css}</style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{TOTAL}" data-width="{W}" data-height="{H}">
      <audio id="vo" src="assets/voice.wav" data-start="0" data-duration="{min(TOTAL, VO_LEN)}" data-volume="1" data-track-index="0"></audio>
      <audio id="sfx" src="assets/sfx.wav" data-start="0" data-duration="{TOTAL}" data-volume="0.8" data-track-index="5"></audio>
      {''.join(scene_html)}
      {broll_html}
      <div id="captions" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="4" data-track-kind="captions" style="z-index:50">
        {caption_html(groups)}
      </div>
    </div>
    <script>
      window.__DATA = {data};
(function () {{
  const D = window.__DATA;
  const tl = gsap.timeline({{ paused: true }});
{JS_HEAD}
  const fit = window.__hyperframes && window.__hyperframes.fitTextFontSize;
  D.groups.forEach((g, i) => {{
    const el = q("#cg" + i); if (!el || !fit) return;
    const r = fit(g.words.map((w) => w[0]).join(" ").toUpperCase(), {{ fontFamily: "Archivo Black", fontWeight: 400, maxWidth: 776 / 1.12, baseFontSize: 80, minFontSize: 56, step: 2 }});
    if (r && r.fontSize) el.style.fontSize = Math.min(r.fontSize, 86) + "px";
  }});
  {chr(10).join("  " + j for j in SJ)}
  {chr(10).join("  " + j for j in JS)}
  D.groups.forEach((g, i) => {{
    const el = "#cg" + i;
    tl.set(el, {{ visibility: "visible" }}, g.start);
    tl.fromTo(el, {{ opacity: 0, y: 18, scale: 0.94 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.1, ease: "power2.out" }}, g.start);
    g.words.forEach((w, j) => {{
      const ws = "#w" + i + "_" + j;
      tl.set(ws, {{ color: "var(--word)", scale: 1.16 }}, w[1]);
      tl.to(ws, {{ scale: 1, duration: 0.16, ease: "power2.out" }}, w[1]);
      const nextStart = j + 1 < g.words.length ? g.words[j + 1][1] : g.end;
      tl.set(ws, {{ color: "#ffffff" }}, Math.min(nextStart, g.end - 0.001));
    }});
    tl.to(el, {{ opacity: 0, duration: 0.08, ease: "power2.in" }}, g.end - 0.08);
    tl.set(el, {{ opacity: 0, visibility: "hidden" }}, g.end);
  }});
  window.__timelines = window.__timelines || {{}};
  window.__timelines["main"] = tl;
  tl.seek(0);
}})();
    </script>
  </body>
</html>'''
open(f"{P}/index.html", "w").write(page)
json.dump(sorted(CUES), open(f"{P}/sfx-cues-plan.json", "w"), indent=0)
# Dec 23 analytics: every Short stalled near 1,200 views; aim at 20-25 s so more people watch to the end
if TOTAL > 27 and not ep.get("loop"): print(f"  warning: the Short is {TOTAL:.1f} s; aim at 20-25 s (cut words or lines)")
print("short: total", TOTAL, "scenes", len(scenes), "groups", len(groups), "cues", len(CUES), "cutaways", len(BR_SPANS),
      "face zooms", sum(1 for l in lines for e in l.get("fx", []) if "face" in e))
