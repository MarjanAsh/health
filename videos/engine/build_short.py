"""Builds <episode>/short/index.html (1080x1920) from episode.json + short/timing.json.

usage: python3 engine/build_short.py <episode dir> [--fake]   (--fake: timing from text, for layout work)
One scene per line: a flat ground (yellow / blue / orange in turn) with rays and dots, the
character, the line's "show" elements in the clear band above it, and word-by-word captions.
Writes short/index.html and short/sfx-cues-plan.json (for sfx.py)."""
import json, os, shutil, sys, wave
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import ENGINE, Line, JS_HEAD, caption_groups, caption_html, project_files, show, word_times

EP = os.path.abspath(sys.argv[1]); P = f"{EP}/short"
ep = json.load(open(f"{EP}/episode.json")); lines = ep["short"]["lines"]
project_files(P, f"{ep['slug']}-short")
W, H, END_HOLD, TR = 1080, 1920, 2.0, 0.38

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
v = {l["id"]: round(T[l["id"]]["start"] + T[l["id"]]["speech"][0], 3) for l in lines}

GROUNDS = ["#FFC531", "#2B9BF0", "#FF6B2C"]
scenes = []
for k, l in enumerate(lines):
    s = 0.0 if k == 0 else v[l["id"]] - 0.12 - TR
    scenes.append({"id": l["id"], "pose": l["pose"], "g": l.get("ground", GROUNDS[k % 3]), "start": round(s, 3)})
for k, s in enumerate(scenes):
    s["end"] = round(scenes[k + 1]["start"] + TR, 3) if k + 1 < len(scenes) else TOTAL

# character: centred under the text band; size and top per pose
CX = 492
BOX = {"thinking": ("h", 930, 700), "stand": ("h", 880, 735), "squat": ("h", 720, 690), "pushup": ("w", 860, 720),
       "plank": ("w", 860, 790), "walking": ("h", 850, 760), "flex": ("h", 860, 770)}
def char_html(sid, pose):
    nw, nh = Image.open(f"{ENGINE}/assets/short/{pose}.png").size; kind, size, top = BOX[pose]
    w, h = (size, size * nh / nw) if kind == "w" else (size * nw / nh, size)
    sw = w * (0.92 if kind == "w" else 0.85)
    shutil.copy(f"{ENGINE}/assets/short/{pose}.png", f"{P}/assets/{pose}.png")
    return (f'<div class="floor" data-layout-ignore style="left:{CX - sw / 2:.0f}px;width:{sw:.0f}px;top:{top + h - 48:.0f}px"></div>'
            f'<img id="{sid}-char" class="char" src="assets/{pose}.png" style="left:{CX - w / 2:.0f}px;top:{top}px;width:{w:.0f}px;height:{h:.0f}px" alt="">')

JS, CUES = [], []
scene_html = []
for k, (l, sc) in enumerate(zip(lines, scenes)):
    L = Line(l, WORDS[l["id"]], v[l["id"]], sc["end"] - (TR if k + 1 < len(scenes) else 0), "short", f"{P}/assets", JS, CUES)
    body = show(L, l.get("show", []))
    scene_html.append(f'''
      <div id="sc-{sc['id']}" class="clip scene" data-start="{sc['start']}" data-duration="{round(sc['end'] - sc['start'], 3)}" data-track-index="{1 + k % 2}" data-track-kind="graphics" style="z-index:{k + 1}">
        <div id="{sc['id']}-in" class="inner" style="--g:{sc['g']}">
          <div id="{sc['id']}-rays" class="rays" data-layout-ignore></div><div class="dots" data-layout-ignore></div>
          {char_html(sc['id'], sc['pose'])}
          {body}
        </div>
      </div>''')

# scenes: transitions (iris / slide in turn), rays, character entrance and motion
SJ = []
for k, sc in enumerate(scenes):
    sid, t0, dur = sc["id"], sc["start"], sc["end"] - sc["start"]
    SJ.append(f'tl.fromTo("#{sid}-rays",{{rotation:0}},{{rotation:{dur * 4:.1f},duration:{dur:.3f},ease:"none"}},{t0:.3f});')
    ch = f"#{sid}-char"
    if k == 0:
        SJ.append(f'tl.fromTo("{ch}",{{scale:.94,y:16}},{{scale:1,y:0,duration:.6,ease:"back.out(2)"}},0);')
    else:
        prev = scenes[k - 1]["id"]
        if k % 2:
            SJ.append(f'tl.fromTo("#{sid}-in",{{clipPath:"circle(0% at 50% 45%)"}},{{clipPath:"circle(78% at 50% 45%)",duration:{TR},ease:"power2.inOut"}},{t0:.3f});')
        else:
            SJ.append(f'tl.fromTo("#{sid}-in",{{xPercent:100}},{{xPercent:0,duration:{TR},ease:"power3.out"}},{t0:.3f});')
            SJ.append(f'tl.to("#{prev}-in",{{xPercent:-45,duration:{TR},ease:"power3.in"}},{t0:.3f});')
        SJ.append(f'tl.fromTo("{ch}",{{scale:.55,y:140,opacity:0}},{{scale:1,y:0,opacity:1,duration:.5,ease:"back.out(1.7)"}},{t0 + TR * 0.5:.3f});')
        CUES.append((round(t0, 3), "whoosh", f"{sid} in"))
    a = v[sid] + 0.4; b = sc["end"] - (TR + 0.1 if k + 1 < len(scenes) else 0.2); span = b - a
    p = sc["pose"]
    def rep(cycle): return max(1, int(span / cycle)) * 2 - 1
    if span < 0.6: continue
    if p == "thinking": SJ.append(f'tl.fromTo("{ch}",{{rotation:-2}},{{rotation:2,duration:.9,ease:"sine.inOut",yoyo:true,repeat:{rep(1.8)}}},{a:.3f});')
    elif p == "squat": SJ.append(f'tl.fromTo("{ch}",{{y:0,scaleY:1}},{{y:30,scaleY:.965,duration:.55,ease:"sine.inOut",yoyo:true,repeat:{rep(1.1)}}},{a:.3f});')
    elif p == "pushup": SJ.append(f'tl.fromTo("{ch}",{{y:0}},{{y:26,duration:.45,ease:"sine.inOut",yoyo:true,repeat:{rep(0.9)}}},{a:.3f});')
    elif p == "plank": SJ.append(f'tl.fromTo("{ch}",{{x:-3}},{{x:3,duration:.07,ease:"sine.inOut",yoyo:true,repeat:{rep(0.14)}}},{a:.3f});')
    elif p == "walking":
        SJ.append(f'tl.fromTo("{ch}",{{x:-60}},{{x:60,duration:{span:.3f},ease:"none"}},{a:.3f});')
        SJ.append(f'tl.fromTo("{ch}",{{y:0}},{{y:-16,duration:.16,ease:"sine.out",yoyo:true,repeat:{rep(0.32)}}},{a:.3f});')
    else: SJ.append(f'tl.fromTo("{ch}",{{scaleY:1}},{{scaleY:1.015,duration:1.4,ease:"sine.inOut",yoyo:true,repeat:{rep(2.8)}}},{a:.3f});')

css = open(f"{ENGINE}/short.css").read() + open(f"{ENGINE}/elements.css").read()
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
print("short: total", TOTAL, "scenes", len(scenes), "groups", len(groups), "cues", len(CUES))
