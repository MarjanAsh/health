"""Builds index.html for Short #1 from timing.json + script.json (voice timings)."""
import json, re, html, wave
import os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
timing = json.load(open(f"{ROOT}/timing.json"))
script = {s["id"]: s for s in json.load(open(f"{ROOT}/../01-crunches-myth/script.json"))}

W, H = 1080, 1920
END_HOLD = 2.0
last = timing[-1]
TOTAL = round(last["start"] + last["speech"][1] + END_HOLD, 2)
with wave.open(f"{ROOT}/assets/voice.wav") as wf:
    VO_LEN = round(wf.getnframes() / wf.getframerate(), 3)

# ---------- caption word timings ----------
def weight(w):
    core = re.sub(r"[^\w-]", "", w)
    return (4 if core.isdigit() else len(core)) + 1.5

def word_times(t):
    cap = script[t["id"]]["cap"]
    phrases = [p.strip() for p in re.split(r"(?<=[,.:?!])\s+", cap) if p.strip()]
    s0, s1 = t["speech"]
    bounds = [s0] + [x for p in t["pauses"] for x in p] + [s1]
    segs = [(bounds[i], bounds[i + 1]) for i in range(0, len(bounds), 2)]
    out = []
    def spread(words, a, b):
        ws = [weight(w) for w in words]; tot = sum(ws); c = a
        for w, k in zip(words, ws):
            d = (b - a) * k / tot
            out.append([w, round(t["start"] + c, 3), round(t["start"] + c + d, 3)]); c += d
    if len(phrases) == len(segs):
        for p, (a, b) in zip(phrases, segs):
            spread(p.split(), a, b)
    else:  # spread over speech time, skipping pauses
        words = cap.split(); ws = [weight(w) for w in words]; tot = sum(ws)
        speech_len = sum(b - a for a, b in segs)
        def at(x):  # map speech-time offset x to clip time
            for a, b in segs:
                if x <= b - a: return a + x
                x -= b - a
            return segs[-1][1]
        acc = 0
        for w, k in zip(words, ws):
            d = speech_len * k / tot
            out.append([w, round(t["start"] + at(acc), 3), round(t["start"] + at(acc + d - 1e-6), 3)]); acc += d
    return out

groups = []
for t in timing:
    words = word_times(t); cur = []
    for i, w in enumerate(words):
        # keep the channel name "Kasrat Lab" in one caption group
        name_next = i + 1 < len(words) and w[0] == "Kasrat" and words[i + 1][0].startswith("Lab")
        if name_next and len(cur) >= 2: groups.append(cur); cur = []
        cur.append(w)
        brk = (re.search(r"[,.:?!]$", w[0]) or len(cur) == 3 or i == len(words) - 1) and not name_next
        if brk: groups.append(cur); cur = []
for i, g in enumerate(groups):
    g_start = g[0][1] - 0.05
    nxt = groups[i + 1][0][1] - 0.05 if i + 1 < len(groups) else TOTAL
    g_end = min(nxt, g[-1][2] + 0.45)
    groups[i] = {"words": g, "start": round(max(0.1, g_start), 3), "end": round(g_end, 3)}

# ---------- scenes ----------
GROUNDS = {"y": "#2c3a52", "b": "#1d4140", "o": "#43283a"}
scene_cfg = [
  ("s1", "thinking", "y"), ("s2", "stand", "b"), ("s3", "squat", "o"), ("s4", "pushup", "y"),
  ("s5", "plank", "b"), ("s6", "walking", "o"), ("s7", "flex", "y")]
starts = []
for k, (sid, pose, g) in enumerate(scene_cfg):
    t = timing[k]
    starts.append(0.0 if k == 0 else round(t["start"] - 0.1, 3))
TR = 0.38  # transition length (incoming scene overlaps previous)
scenes = []
for k, (sid, pose, g) in enumerate(scene_cfg):
    s = starts[k] - (TR if k else 0)
    e = starts[k + 1] if k + 1 < len(starts) else TOTAL
    scenes.append({"id": sid, "pose": pose, "g": GROUNDS[g], "start": round(s, 3), "end": round(e, 3), "vo": timing[k]["start"]})

def esc(x): return html.escape(x)

# per-scene inner markup (top tag + character + extras)
# Text lives inside the Shorts clear band: y 288-1248, x 104-880 (column centre CX).
CX, COL_L, COL_W = 492, 104, 776
POSES = json.load(open(f"{ROOT}/assets/poses.json"))
STAND_BOX = ("h", 900, 730)
POSE_BOX = {  # name: (size kind, size px, top px), sized for the real pose; a fallback pose uses STAND_BOX
  "thinking": ("h", 960, 650), "stand": STAND_BOX, "squat": ("h", 800, 540), "pushup": ("w", 1000, 730),
  "plank": ("w", 1000, 800), "walking": ("h", 900, 720), "flex": ("h", 900, 740)}
# muscle callouts: scene -> (text, point in the cutout as fractions of its w/h, side the label goes)
MLABEL = {
  "s3": ("THIGHS", 0.60, 0.60, "r", 56),
  "s4": ("CHEST", 0.256, 0.50, "r", 44),
  "s5": ("CORE", 0.334, 0.47, "r", 44),
}
PLACED = {}

def char_html(sid, pose):
    P = POSES[pose]; nw, nh = P["w"], P["h"]
    kind, size, top = POSE_BOX[pose] if P["real"] else STAND_BOX
    w, h = (size, size * nh / nw) if kind == "w" else (size * nw / nh, size)
    left = CX - w / 2
    PLACED[sid] = (left, top, w, h)
    pad = P["pad"] * w / nw
    sw = (w - 2 * pad) * (0.95 if kind == "w" else 0.9)
    shadow = f'<div id="{sid}-shadow" class="floor" data-layout-ignore style="left:{CX - sw/2:.0f}px;width:{sw:.0f}px;top:{top + h - pad - 62:.0f}px"></div>'
    img = (f'<img id="{sid}-char" class="char" src="assets/{pose}.png" '
           f'style="left:{left:.0f}px;top:{top}px;width:{w:.0f}px;height:{h:.0f}px" alt="">')
    return shadow + "\n          " + img

def mlabel_html(sid):
    if sid not in MLABEL or sid not in PLACED: return ""
    text, fx, fy, side, ln = MLABEL[sid]
    left, top, w, h = PLACED[sid]
    px, py = left + fx * w, top + fy * h
    # label box: dot at the muscle, a line, then the tag; anchored so the dot sits on (px, py)
    if side == "r":
        style = f"left:{px - 13:.0f}px;top:{py - 30:.0f}px"
        inner = f'<span class="dot"></span><span id="{sid}-mline" class="line" style="width:{ln}px"></span><span id="{sid}-mtxt" class="txt">{text}</span>'
        cls = "mlabel"
    else:
        style = f"right:{1080 - px - 13:.0f}px;top:{py - 30:.0f}px"
        inner = f'<span class="dot"></span><span id="{sid}-mline" class="line" style="width:{ln}px"></span><span id="{sid}-mtxt" class="txt">{text}</span>'
        cls = "mlabel rev"
    return f'<div id="{sid}-ml" class="{cls}" style="{style};height:60px">{inner}</div>'

def scene_html(sc):
    sid = sc["id"]
    extra = {
      "s1": '''<div class="tag top"><div id="s1-l1" class="big xl">ROZ <span id="s1-num" class="num">100</span></div>
                <div id="s1-l1b" class="big xl">CRUNCHES</div>
                <div id="s1-l2" class="chip red">PHIR BHI PET WAHIN?</div></div>
               <div id="s1-q" class="qmarks" data-layout-allow-occlusion data-layout-allow-overlap style="left:575px;top:690px;z-index:5"><span data-layout-allow-occlusion>?</span><span data-layout-allow-occlusion>?</span><span data-layout-allow-occlusion>?</span></div>''',
      "s2": '''<div class="tag top"><div id="s2-l1" class="stack" data-layout-allow-overlap data-layout-allow-occlusion>
                  <div class="big strike-wrap" data-layout-allow-overlap data-layout-allow-occlusion>CRUNCHES =<span id="s2-strike" class="strike"></span></div>
                  <div class="big strike-wrap" data-layout-allow-overlap data-layout-allow-occlusion>FLAT PET<span id="s2-strike2" class="strike"></span></div></div>
                <div id="s2-stamp" class="stamp" data-layout-allow-overlap>MYTH</div>
                <div id="s2-l2" class="chip green">CHARBI POORE JISM<br>SE JAATI HAI</div></div>''',
      "s3": '''<div class="tag top row"><div id="s3-n" class="bignum">1</div><div><div id="s3-t" class="big">SQUATS</div><div id="s3-c" class="chip dark">15 × 3 SETS</div></div></div>
''',
      "s4": '''<div class="tag top row"><div id="s4-n" class="bignum">2</div><div><div id="s4-t" class="big">PUSH-UPS</div><div id="s4-c" class="chip dark">10 × 3 SETS</div></div></div>
               <div class="pills row"><div id="s4-p1" class="pill">SEENA</div><div id="s4-p2" class="pill">KANDHE</div><div id="s4-p3" class="pill">BAAZU</div></div>''',
      "s5": '''<div class="tag top row"><div id="s5-n" class="bignum">3</div><div><div id="s5-t" class="big">PLANK</div><div id="s5-c" class="chip dark">30 SEC HOLD</div></div></div>
               <div class="pills col"><div id="s5-p1" class="pill">PET MAZBOOT</div><div id="s5-p2" class="pill">KAMAR SEEDHI</div></div>''',
      "s6": '''<div class="tag top row"><div id="s6-n" class="bignum">4</div><div><div id="s6-t" class="big">WALK</div><div id="s6-c" class="chip dark">ROZ <span id="s6-steps" class="num steps">0</span> QADAM</div></div></div>
               <div class="pills col"><div id="s6-p1" class="pill no">MEETHA KAM</div><div id="s6-p2" class="pill no">TALA HUA KAM</div></div>''',
      "s7": '''<div class="tag top"><div id="s7-l1" class="big">PET ANDAR,</div><div id="s7-l2" class="big">JOSH BAHAR!</div></div>
               <div id="s7-cta" class="cta"><span class="cta-btn">FOLLOW</span><span class="cta-name">KASRAT LAB</span></div>''',
    }[sid]
    return f'''
      <div id="{sid}" class="clip scene" data-start="{sc['start']}" data-duration="{round(sc['end']-sc['start'],3)}" data-track-index="{1 + (int(sid[1]) % 2)}" data-track-kind="graphics" style="z-index:{int(sid[1])}">
        <div id="{sid}-in" class="inner" style="--g:{sc['g']}">
          <div id="{sid}-rays" class="rays" data-layout-ignore></div>
          <div class="dots" data-layout-ignore></div>
          {char_html(sid, sc["pose"])}
          {extra}
          {mlabel_html(sid)}
        </div>
      </div>'''

cap_html = []
for i, g in enumerate(groups):
    spans = "".join(f'<span id="w{i}_{j}" class="w">{esc(w[0])}</span> ' for j, w in enumerate(g["words"]))
    cap_html.append(f'<div id="cg{i}" class="cg">{spans.strip()}</div>')

css = open(f"{ROOT}/tools/style.css").read()
js_data = json.dumps({"scenes": scenes, "groups": groups, "total": TOTAL, "tr": TR})
js = open(f"{ROOT}/tools/timeline.js").read()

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
      {''.join(scene_html(s) for s in scenes)}
      <div id="captions" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="4" data-track-kind="captions" style="z-index:50">
        {''.join(cap_html)}
      </div>
    </div>
    <script>
      window.__DATA = {js_data};
{js}
    </script>
  </body>
</html>'''
open(f"{ROOT}/index.html", "w").write(page)
print("total", TOTAL, "groups", len(groups))
for s in scenes: print(s["id"], s["start"], s["end"])
