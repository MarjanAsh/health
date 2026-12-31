"""Builds <episode>/full/index.html (1920x1080) from episode.json + full/timing.json.

usage: python3 engine/build_full.py <episode dir> [--fake]   (--fake: timing from text, for layout work)
The character stands on the left (one stage per run of lines with the same chapter and pose),
each line's "show" elements fill the column on the right, a title card opens every chapter
that has a title, a pill names the chapter, captions run along the bottom.
Writes full/index.html, full/chapters.json (YouTube chapters) and full/sfx-cues-plan.json."""
import json, os, shutil, sys, wave
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import ENGINE, Line, JS_HEAD, caption_groups, caption_html, esc, face_xy, flask, project_files, show, word_times
import broll
from PIL import Image
from motion import beat_js, enter_js, idle_js, pick_enter, pick_idle, plan_acts, talk_js

EP = os.path.abspath(sys.argv[1]); P = f"{EP}/full"
ep = json.load(open(f"{EP}/episode.json")); script = ep["full"]["lines"]
CH = {c["n"]: c for c in ep["full"]["chapters"]}
project_files(P, f"{ep['slug']}-full")
W, H, END_HOLD = 1920, 1080, 3.0
_pj = json.load(open(f"{ENGINE}/assets/full/poses.json")); POSES = _pj["poses"]

def has_card(ch): return bool(CH.get(ch, {}).get("title")) and CH[ch].get("card", True)

if "--fake" in sys.argv:
    t = 0.35; timing = []; prev = 0
    for l in script:
        if l["ch"] != prev: t += 1.45 if has_card(l["ch"]) else 0.7; prev = l["ch"]
        d = len(l["cap"].split()) / 2.6 + 0.4
        timing.append({"id": l["id"], "ch": l["ch"], "start": round(t, 3), "dur": round(d, 3), "speech": [0.2, round(d - 0.2, 3)], "pauses": []}); t += d + 0.32
    VO_LEN = t
else:
    timing = json.load(open(f"{P}/timing.json"))
    with wave.open(f"{P}/assets/voice.wav") as wf: VO_LEN = round(wf.getnframes() / wf.getframerate(), 3)
T = {x["id"]: x for x in timing}
TOTAL = round(timing[-1]["start"] + timing[-1]["speech"][1] + END_HOLD, 2)
WORDS = {l["id"]: word_times(l["cap"], T[l["id"]]) for l in script}
groups = caption_groups(script, WORDS, 4, TOTAL, 0.5)
def upright(pose):
    f = f"{ENGINE}/assets/full/{pose}.png"
    if not os.path.exists(f): return False
    w_, h_ = Image.open(f).size; return h_ > w_ * 1.1
if ep.get("autoface", True):
    for lid, word in broll.pick_face(script, lambda i: WORDS[i], upright).items():
        next(l for l in script if l["id"] == lid).setdefault("fx", []).append({"face": word, "scale": 1.8, "hold": 1.2, "auto": True})

GROUND = ["#FFC531", "#2B9BF0", "#FF6B2C"]
# a line "starts" when its voice starts and "ends" when its voice ends (files carry silent edges)
slot = {l["id"]: round(T[l["id"]]["start"] + T[l["id"]]["speech"][0], 3) for l in script}
ends = {l["id"]: round(T[l["id"]]["start"] + T[l["id"]]["speech"][1], 3) for l in script}
cards = []
for i, l in enumerate(script):
    if i and l["ch"] != script[i - 1]["ch"] and has_card(l["ch"]):
        c0 = ends[script[i - 1]["id"]] + 0.05; c1 = slot[l["id"]] + 0.12
        cards.append({"id": f"card{l['ch']}", "ch": l["ch"], "start": round(c0, 3), "end": round(c1, 3), "line": l["id"]})
card_at = {c["line"]: c for c in cards}
stages = []
for i, l in enumerate(script):
    if stages and stages[-1]["ch"] == l["ch"] and stages[-1]["pose"] == l["pose"]:
        stages[-1]["lines"].append(l["id"]); continue
    if i == 0: st = 0.0
    elif l["id"] in card_at: st = card_at[l["id"]]["start"] + 0.4
    else: st = slot[l["id"]] - 0.35
    stages.append({"id": f"st{len(stages) + 1}", "ch": l["ch"], "pose": l["pose"], "start": round(st, 3), "lines": [l["id"]], "card": l["id"] in card_at})
for k, s in enumerate(stages):
    s["end"] = round(stages[k + 1]["start"] + 0.4, 3) if k + 1 < len(stages) else TOTAL

# ---------- character placement ----------
FLOOR = 868
BOX = {"thinking": ("h", 760), "stand": ("h", 760), "flex": ("h", 700), "walking": ("h", 720), "squat": ("h", 600),
       "pushup": ("w", 700), "plank": ("w", 700), "plank-neeche": ("w", 700), "plank-upar": ("w", 700), "explaining": ("h", 760), "surprised": ("h", 760), "pointing": ("h", 760), "side-talk": ("h", 760),
       "waving": ("h", 760), "sitting": ("h", 640), "running": ("h", 700), "tired": ("h", 660),
       "patla": ("h", 760), "mota": ("h", 760), "murgi": ("h", 760), "latki": ("w", 700),
       "akda": ("h", 760), "gardan": ("h", 760), "twist": ("h", 680), "edi": ("w", 700), "char-paaye": ("w", 700),
       "jacks": ("h", 780), "ek-taang": ("h", 620)}
def place(pose):
    if pose not in BOX or pose not in POSES: raise SystemExit(f"pose '{pose}' is not in BOX / assets/full/poses.json")
    Pz = POSES[pose]; kind, size = BOX[pose]
    w, h = (size * Pz["w"] / Pz["h"], size) if kind == "h" else (size, size * Pz["h"] / Pz["w"])
    cx = 470 if kind == "w" else 440
    pad = Pz["pad"] * h / Pz["h"]
    return {"left": cx - w / 2, "top": FLOOR - h + pad, "w": w, "h": h, "cx": cx}

JS, CUES = [], []
LN = {l["id"]: l for l in script}; N = ep.get("n", 0)

def stage_html(k, s):
    o = f"transform-origin:{place(s['pose'])['cx']:.0f}px {FLOOR}px"
    def stack(pose, st):
        b = place(pose); shutil.copy(f"{ENGINE}/assets/full/{pose}.png", f"{P}/assets/{pose}.png")
        ob = f"transform-origin:{b['cx']:.0f}px {FLOOR}px"
        img = (f'<img id="{st}-char" class="char" src="assets/{pose}.png" style="left:{b['left']:.0f}px;top:{b['top']:.0f}px;'
               f'width:{b['w']:.0f}px;height:{b['h']:.0f}px;transform-origin:50% 100%" alt="">')
        if st == s["id"]: return f'<div id="{st}-cw" class="cw" style="{ob}">{img}</div>'
        return f'<div id="{st}" class="cw" style="{ob};opacity:0"><div id="{st}-cw" class="cw" style="{ob}">{img}</div></div>'
    stacks = "".join(stack(pose, st) for pose, st in s["stacks"].items())
    return f'''
      <div id="{s['id']}" class="clip stage" data-start="{s['start']}" data-duration="{round(s['end'] - s['start'], 3)}" data-track-index="1" data-track-kind="graphics" style="z-index:{10 + k}">
        <div id="{s['id']}-zm" class="cw" style="transform-origin:0px 0px"><div id="{s['id']}-en" class="cw" style="{o}"><div id="{s['id']}-ac" class="cw" style="{o}"><div id="{s['id']}-tk" class="cw" style="{o}">
          {stacks}
        </div></div></div></div>
      </div>'''

# the character acts (motion.py): layers -en (entrance, exit) > -ac (beats) > -tk (talking bob) >
# a stack per pose (base: -cw; swapped-in poses: -x1, -x2 ... > -cw) > -char (swap pop); idle loops on -cw
_prev_enter = [None]
def stage_js(k, s):
    sid = s["id"]; out = []; l0 = LN[s["lines"][0]]
    g = GROUND[s["ch"] % 3]
    if k and g != GROUND[stages[k - 1]["ch"] % 3]:
        out.append(f'tl.to("#bg",{{"--g":"{g}",duration:.6,ease:"power1.inOut"}},{s["start"]:.3f});')
    t0 = s["start"] + (0.5 if s["start"] > 0 else 0.2)
    ent = pick_enter(N, k, _prev_enter[0], l0); _prev_enter[0] = ent; s["enter"] = ent
    out += enter_js(f"#{sid}-en", ent, t0 - 0.3 if s["start"] > 0 else 0, big=0.8)
    span = s["end"] - t0 - 0.4
    out += idle_js(f"#{sid}-cw", pick_idle(s["pose"], N, k, l0), t0 + 0.4, span - 0.4, amp=0.75, travel=40)
    # the words acted out: pose swaps, beats and a talking bob, word by word
    lines = [(LN[lid], WORDS[lid], Line(LN[lid], WORDS[lid], slot[lid], ends[lid], "full", f"{P}/assets", [], []).A, slot[lid], ends[lid])
             for lid in s["lines"]]
    pl = plan_acts(lines, s["pose"], HAVE, t0 + 0.5, s["end"] - 0.55)
    ST = s["stacks"]; sw = pl["switches"]; cur = s["pose"]
    box = lambda pose: f"#{ST[pose]}" if ST[pose] != sid else f"#{sid}-cw"
    for j, (t, pose) in enumerate(sw):
        out.append(f'tl.set("{box(cur)}",{{opacity:0}},{t:.3f});')
        out.append(f'tl.set("{box(pose)}",{{opacity:1}},{t:.3f});')
        out.append(f'tl.fromTo("#{ST[pose]}-char",{{scaleX:1.12,scaleY:.84}},{{scaleX:1,scaleY:1,duration:.45,ease:"elastic.out(1,.35)",immediateRender:false}},{t:.3f});')
        if pose != s["pose"]:
            t1 = sw[j + 1][0] if j + 1 < len(sw) else s["end"] - 0.5
            out += idle_js(f"#{ST[pose]}-cw", pick_idle(pose, N, k + j + 1, {}), t + 0.45, t1 - t - 0.5, amp=0.75, travel=40)
            CUES.append((round(t, 3), "pop", f"{sid} {pose}"))
        cur = pose
    for t, kind in pl["beats"]: out += beat_js(f"#{sid}-ac", kind, t, amp=0.75)
    for t, st in pl["talk"]: out += talk_js(f"#{sid}-tk", t, st, amp=0.8)
    # face zooms ({"face": "word"} in a line's fx, or automatic): the stage scales about its face
    b = place(s["pose"])
    for lid in s["lines"]:
        for e in LN[lid].get("fx", []):
            if "face" not in e: continue
            fxf, fyf = face_xy(f"{ENGINE}/assets/full/{s['pose']}.png", s["pose"])
            px, py = b["left"] + b["w"] * fxf, b["top"] + b["h"] * fyf
            S = e.get("scale", 1.9); TX, TY = e.get("x", 470), e.get("y", 400)
            t = Line(LN[lid], WORDS[lid], slot[lid], ends[lid], "full", f"{P}/assets", [], []).A(e["face"], -0.12)
            t_back = min(t + e.get("hold", 1.3), s["end"] - 0.6)
            if t_back - t < 0.6: continue
            out.append(f'tl.to("#{sid}-zm",{{scale:{S},x:{TX - S * px:.0f},y:{TY - S * py:.0f},duration:.32,ease:"power3.out"}},{t:.3f});')
            out.append(f'tl.to("#{sid}-zm",{{scale:1,x:0,y:0,duration:.4,ease:"power3.inOut"}},{t_back:.3f});')
            if not e.get("auto"): CUES.append((round(t, 3), "whoosh", f"{sid} face"))
    s["plan"] = pl
    if k + 1 < len(stages) and not stages[k + 1]["card"]:
        out.append(f'tl.to("#{sid}-en",{{opacity:0,duration:.3,ease:"power2.in"}},{s["end"] - 0.45:.3f});')
    return out

# chapter pills (one clip per chapter)
def pill(ch):
    c = CH.get(ch, {})
    return c.get("pill") or (f"{ch} · {c['title']}" if c.get("title") else "KASRAT LAB")
kicks = []
for ch in sorted({l["ch"] for l in script}):
    first = next(x for x in stages if x["ch"] == ch)
    nxt = next((x for x in stages if x["ch"] > ch), None)
    k0 = 0.0 if first["start"] == 0 else first["start"] + 0.2
    k1 = (nxt["start"] - 0.1 if nxt["card"] else nxt["start"] + 0.3) if nxt else TOTAL
    kicks.append((ch, round(k0, 3), round(k1, 3)))
kick_html = "".join(f'''
      <div id="kick{ch}" class="clip kicks" data-start="{a}" data-duration="{round(b - a, 3)}" data-track-index="7" data-track-kind="graphics" style="z-index:90">
        <div id="kick{ch}-in" class="kick">{esc(pill(ch))}</div>
      </div>''' for ch, a, b in kicks)
kick_js = [f'pop("#kick{ch}-in",{a + 0.25:.3f},{{x:-30}});' for ch, a, b in kicks if a > 0]

panels_html = []
for i, l in enumerate(script):
    st = slot[l["id"]] - 0.15
    en = slot[script[i + 1]["id"]] - 0.1 if i + 1 < len(script) else TOTAL
    if i + 1 < len(script) and script[i + 1]["id"] in card_at: en = card_at[script[i + 1]["id"]]["start"] + 0.4
    L = Line(l, WORDS[l["id"]], slot[l["id"]], en - 0.25, "full", f"{P}/assets", JS, CUES)
    body = show(L, l.get("show", []))
    panels_html.append(f'''
      <div id="p-{l['id']}" class="clip panel" data-start="{st:.3f}" data-duration="{en - st:.3f}" data-track-index="{2 + i % 2}" data-track-kind="graphics" style="z-index:{100 + i}">
        <div id="p-{l['id']}-in" class="pin">{body}</div>
      </div>''')
    JS.append(f'tl.fromTo("#p-{l["id"]}-in",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.3,ease:"power2.out"}},{st + 0.05:.3f});')
    if i + 1 < len(script) and en < TOTAL:
        JS.append(f'tl.to("#p-{l["id"]}-in",{{opacity:0,y:-16,duration:.22,ease:"power2.in"}},{en - 0.24:.3f});')

cards_html = []
for c in cards:
    title, label = CH[c["ch"]]["title"], CH[c["ch"]].get("label", f"HISSA {c['ch']}")
    cards_html.append(f'''
      <div id="{c['id']}" class="clip card" data-layout-allow-occlusion data-start="{c['start']}" data-duration="{round(c['end'] - c['start'], 3)}" data-track-index="4" data-track-kind="graphics" style="z-index:300">
        <div id="{c['id']}-in" class="cin" style="--g:{GROUND[c['ch'] % 3]}"><div class="crays" data-layout-ignore></div><div class="dots" data-layout-ignore></div><div id="{c['id']}-n" class="cnum">{c['ch']}</div>
          <div class="ctit"><div id="{c['id']}-k" class="k">{esc(label)}</div><div id="{c['id']}-t" class="t">{esc(title)}</div></div>
          <div id="{c['id']}-bar" class="cbar"></div></div>
      </div>''')
    s, e = c["start"], c["end"]
    JS.append(f'tl.fromTo("#{c["id"]}-in",{{xPercent:-100}},{{xPercent:0,duration:.35,ease:"power3.out"}},{s:.3f});')
    JS.append(f'pop("#{c["id"]}-n",{s + 0.2:.3f},{{rotation:-40}});')
    JS.append(f'tl.fromTo("#{c["id"]}-t",{{x:80,opacity:0}},{{x:0,opacity:1,duration:.35,ease:"power3.out"}},{s + 0.3:.3f});')
    JS.append(f'tl.fromTo("#{c["id"]}-k",{{opacity:0}},{{opacity:1,duration:.3}},{s + 0.25:.3f});')
    JS.append(f'tl.fromTo("#{c["id"]}-bar",{{scaleX:0}},{{scaleX:1,duration:{e - s - 0.5:.2f},ease:"none"}},{s + 0.2:.3f});')
    JS.append(f'tl.to("#{c["id"]}-in",{{xPercent:100,duration:.3,ease:"power3.in"}},{e - 0.32:.3f});')
    CUES.append((round(s, 3), "whoosh", f"{c['id']} in")); CUES.append((round(s + 0.22, 3), "pop", f"{c['id']} number"))
    CUES.append((round(e - 0.32, 3), "whoosh", f"{c['id']} out"))

# cutaways (broll.py): story pictures and close-ups over stage and text column, under chapter cards and captions
def _end_of(lid):
    k = next(i for i, l in enumerate(script) if l["id"] == lid)
    if k + 1 < len(script):
        nx = script[k + 1]["id"]
        return min(ends[lid] + 0.3, (card_at[nx]["start"] if nx in card_at else slot[nx]) - 0.1)
    return TOTAL - 0.8
broll_html, BR_SPANS = broll.build("full", script, lambda lid: Line(LN[lid], WORDS[lid], slot[lid], ends[lid], "full", f"{P}/assets", [], []),
                                   _end_of, EP, P, JS, CUES, W, H, 250)

HAVE = set(POSES)
def plan_stacks(s):
    """Which poses a stage swaps into (a dry run of the plan; stage_js makes the real one)."""
    lines = [(LN[lid], WORDS[lid], Line(LN[lid], WORDS[lid], slot[lid], ends[lid], "full", f"{P}/assets", [], []).A, slot[lid], ends[lid])
             for lid in s["lines"]]
    t0 = s["start"] + (0.5 if s["start"] > 0 else 0.2)
    s["stacks"] = {s["pose"]: s["id"]}
    for t, pose in plan_acts(lines, s["pose"], HAVE, t0 + 0.5, s["end"] - 0.55)["switches"]:
        if pose not in s["stacks"]: s["stacks"][pose] = f"{s['id']}-x{len(s['stacks'])}"
for s in stages: plan_stacks(s)
stage_js_all = [j for k, s in enumerate(stages) for j in stage_js(k, s)] + kick_js
css = open(f"{ENGINE}/full.css").read() + open(f"{ENGINE}/elements.css").read() + broll.CSS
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
      <audio id="sfx" src="assets/sfx.wav" data-start="0" data-duration="{TOTAL}" data-volume="0.8" data-track-index="6"></audio>
      <div id="bgc" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="1" data-track-kind="graphics" style="position:absolute;inset:0;z-index:0">
        <div id="bg"><div id="rays" class="rays" data-layout-ignore></div><div class="dots" data-layout-ignore></div>
          <div class="floor" data-layout-ignore style="left:125px;width:640px;top:{FLOOR - 50}px"></div></div>
      </div>
      <div id="wmc" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="8" data-track-kind="graphics" style="position:absolute;inset:0;z-index:95">
        <div class="wm" data-layout-ignore>{flask()}<span>KASRAT LAB</span></div>
      </div>
      {''.join(stage_html(k, s) for k, s in enumerate(stages))}
      {kick_html}
      {''.join(panels_html)}
      {broll_html}
      {''.join(cards_html)}
      <div id="captions" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="5" data-track-kind="captions" style="z-index:400">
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
    const r = fit(g.words.map((w) => w[0]).join(" ").toUpperCase(), {{ fontFamily: "Archivo Black", fontWeight: 400, maxWidth: 1500 / 1.12, baseFontSize: 58, minFontSize: 44, step: 2 }});
    if (r && r.fontSize) el.style.fontSize = Math.min(r.fontSize, 60) + "px";
  }});
  tl.fromTo("#rays",{{rotation:0}},{{rotation:{TOTAL * 3:.1f},duration:{TOTAL},ease:"none"}},0);
  {chr(10).join("  " + j for j in stage_js_all)}
  {chr(10).join("  " + j for j in JS)}
  D.groups.forEach((g, i) => {{
    const el = "#cg" + i;
    tl.set(el, {{ visibility: "visible" }}, g.start);
    tl.fromTo(el, {{ opacity: 0, y: 14 }}, {{ opacity: 1, y: 0, duration: 0.1, ease: "power2.out" }}, g.start);
    g.words.forEach((w, j) => {{
      const ws = "#w" + i + "_" + j;
      tl.set(ws, {{ color: "var(--word)" }}, w[1]);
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
chapters = []
for ch in sorted(CH):
    c = CH[ch]; first = next((l for l in script if l["ch"] == ch), None)
    if first is None: continue
    t = 0.0 if first is script[0] else (card_at[first["id"]]["start"] if first["id"] in card_at else slot[first["id"]] - 0.6)
    chapters.append({"t": round(t, 1), "title": c.get("yt") or (c.get("title") or "").title()})
json.dump(chapters, open(f"{P}/chapters.json", "w"), indent=1)
print("full acting:", " ".join(f"{x['id']}:{x['pose']}/{x.get('enter')}" for x in stages))
for x in stages:
    ws = [w for lid in x["lines"] for w in WORDS[lid]]; at = lambda t: min(ws, key=lambda w: abs(w[1] - 0.05 - t))[0]
    pl = x["plan"]
    print(f"  {x['id']}:", ", ".join([f"{at(t)}->{p}" for t, p in pl["switches"]] + [f"{at(t)}~{b}" for t, b in pl["beats"]]),
          f"| {len(pl['talk'])} bobs")
print("full: total", TOTAL, "stages", len(stages), "cards", len(cards), "groups", len(groups), "cues", len(CUES), "cutaways", len(BR_SPANS),
      "face zooms", sum(1 for l in script for e in l.get("fx", []) if "face" in e))
