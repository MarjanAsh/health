"""Makes three thumbnails (1280x720 JPG) from episode.json "thumbs".

usage: python3 engine/thumbs.py <episode dir>
Templates (keep the words true to the video):
  A  yellow myth-bust: character left with a prop, two big lines, a red stamp, a sub line
     {"l1", "l2", "stamp", "sub", "pose", "prop" (glass | an emoji), "name"}
  B  red vs green split: wrong idea left, the truth right
     {"left", "left_tag", "left_pose", "left_prop", "right", "right_tag", "right_pose", "name"}
  C  red with a giant number
     {"num", "top", "word", "chip", "sub", "pose", "name"}
Writes thumbs/index.html (a 3 s HyperFrames page, one template per second) and
thumbnails/<name>.jpg."""
import glob, json, os, shutil, subprocess, sys
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import ENGINE, GLASS, emoji_png, esc, flask, project_files

EP = os.path.abspath(sys.argv[1]); P = f"{EP}/thumbs"
ep = json.load(open(f"{EP}/episode.json")); T = ep["thumbs"]
project_files(P, f"{ep['slug']}-thumbs")


def pose(name, style):
    shutil.copy(f"{ENGINE}/assets/short/{name}.png", f"{P}/assets/{name}.png")
    return f'<img class="abs" src="assets/{name}.png" style="{style}" alt="">'


def prop(p, style):
    if not p: return ""
    if p == "glass": return f'<div class="abs" style="{style}">{GLASS}</div>'
    return f'<img class="abs" src="{emoji_png(p, P + "/assets")}" style="{style};object-fit:contain" alt="">'


def size(name, h):
    w0, h0 = Image.open(f"{ENGINE}/assets/short/{name}.png").size
    return w0 * h / h0


A, B, C = T["A"], T["B"], T["C"]
wa = size(A["pose"], 1500)
wl, wr = size(B["left_pose"], 1000), size(B["right_pose"], 900)
wc = size(C["pose"], 1084)
html = f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1920, height=1080" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      html, body {{ width:1920px; height:1080px; overflow:hidden; background:#000; }}
      #root {{ position:relative; width:1920px; height:1080px; overflow:hidden; font-family:"Archivo Black", sans-serif; color:#fff; }}
      .v {{ position:absolute; inset:0; overflow:hidden; }}
      .rays {{ position:absolute; width:4400px; height:4400px; margin:-2200px 0 0 -2200px; }}
      .abs {{ position:absolute; display:block; }}
      .lg {{ font-family:"League Gothic", sans-serif; text-transform:uppercase; line-height:.86; white-space:nowrap; }}
      .stroke {{ -webkit-text-stroke:var(--sw, 14px) #0b0d11; paint-order:stroke fill; }}
      .glow {{ position:absolute; border-radius:50%; background:radial-gradient(circle, rgba(255,140,30,.95) 0%, rgba(232,38,42,.7) 40%, rgba(232,38,42,0) 70%); }}
      .brand {{ position:absolute; display:flex; align-items:center; gap:10px; font-size:34px; color:#fff; padding:8px 18px 10px 12px; border-radius:16px; background:rgba(11,13,17,.82); white-space:nowrap; }}
      .brand svg {{ width:46px; height:46px; }}
      .fitw {{ display:inline-block; }}
      #A {{ background:radial-gradient(ellipse 70% 80% at 35% 50%, #FFE45C 0%, #FFC400 55%, #F59E00 100%); }}
      #A .rays {{ left:24%; top:55%; background:repeating-conic-gradient(from 4deg, rgba(255,255,255,.28) 0deg 6deg, rgba(255,255,255,0) 6deg 18deg); }}
      #A .t1 {{ position:absolute; left:880px; top:70px; width:990px; font-size:210px; color:#0b0d11; }}
      #A .t1 b {{ color:#E8262A; font-weight:400; }}
      #A .stamp {{ position:absolute; left:905px; top:520px; max-width:960px; font-size:170px; line-height:.9; padding:10px 40px 18px; color:#fff; background:#E8262A; border:12px solid #fff; border-radius:30px; box-shadow:0 22px 0 rgba(0,0,0,.35), 0 0 60px rgba(232,38,42,.45); white-space:nowrap; transform:rotate(-6deg); }}
      #A .sub {{ position:absolute; left:930px; top:850px; font-size:72px; color:#0b0d11; white-space:nowrap; }}
      #B .left {{ position:absolute; inset:0; background:linear-gradient(160deg, #ff4d4d 0%, #b3121b 60%, #5c0509 100%); }}
      #B .right {{ position:absolute; inset:0; background:linear-gradient(160deg, #6CFF6C 0%, #17a34a 55%, #064d22 100%); clip-path:polygon(1030px 0, 1920px 0, 1920px 1080px, 890px 1080px); }}
      #B .seam {{ position:absolute; inset:0; background:#fff; clip-path:polygon(1012px 0, 1048px 0, 908px 1080px, 872px 1080px); }}
      #B .lbl {{ position:absolute; top:44px; font-size:150px; color:#fff; --sw:16px; }}
      #B .tag {{ position:absolute; top:880px; font-size:70px; line-height:1; padding:12px 34px 22px; border:8px solid #fff; border-radius:24px; white-space:nowrap; box-shadow:0 14px 0 rgba(0,0,0,.35); background:#0b0d11; }}
      #B .vs {{ position:absolute; left:880px; top:440px; width:160px; height:160px; border-radius:50%; background:#FFD400; border:10px solid #0b0d11; color:#0b0d11; font-size:72px; line-height:132px; text-align:center; box-shadow:0 10px 30px rgba(0,0,0,.5); }}
      #C {{ background:radial-gradient(ellipse 70% 90% at 72% 55%, #ff5a3c 0%, #d3121c 50%, #6a0207 100%); }}
      #C .rays {{ left:72%; top:55%; background:repeating-conic-gradient(from 0deg, rgba(255,255,255,.12) 0deg 6deg, rgba(255,255,255,0) 6deg 18deg); }}
      #C .big {{ position:absolute; left:70px; top:40px; font-size:860px; color:#FFD400; --sw:26px; text-shadow:0 26px 0 rgba(0,0,0,.35); }}
      #C .top {{ position:absolute; left:470px; top:110px; font-size:150px; color:#fff; --sw:14px; }}
      #C .word {{ position:absolute; left:470px; top:250px; font-size:300px; color:#fff; --sw:18px; }}
      #C .chip {{ position:absolute; left:440px; top:640px; font-size:100px; line-height:1; padding:18px 44px 30px; color:#0b0d11; background:#B8F23A; border:12px solid #0b0d11; border-radius:30px; transform:rotate(-4deg); white-space:nowrap; box-shadow:0 18px 0 rgba(0,0,0,.35); }}
      #C .sub {{ position:absolute; left:470px; top:880px; font-size:110px; --sw:14px; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="3" data-width="1920" data-height="1080">
      <div id="A" class="clip v" data-start="0" data-duration="1">
        <div class="rays"></div>
        <div class="glow" style="left:222px;top:600px;width:340px;height:280px"></div>
        {pose(A["pose"], f"left:{390 - wa / 2:.0f}px;top:10px;width:{wa:.0f}px;height:1500px")}
        {prop(A.get("prop"), "left:560px;top:470px;width:330px;height:420px")}
        <div class="t1 lg stroke" style="--sw:0px"><span class="fitw" data-max="990">{esc(A["l1"])}</span><br><b class="fitw" data-max="990">{esc(A["l2"])}</b></div>
        <div class="stamp lg"><span class="fitw" data-max="880">{esc(A["stamp"])}</span></div>
        <div class="sub"><span class="fitw" data-max="940">{esc(A["sub"])}</span></div>
      </div>
      <div id="B" class="clip v" data-start="1" data-duration="1">
        <div class="left"></div><div class="right"></div><div class="seam"></div>
        <div class="glow" style="left:310px;top:540px;width:300px;height:250px"></div>
        {pose(B["left_pose"], f"left:{460 - wl / 2:.0f}px;top:200px;width:{wl:.0f}px;height:1000px")}
        {prop(B.get("left_prop"), "left:610px;top:430px;width:230px;height:290px")}
        {pose(B["right_pose"], f"left:{1440 - wr / 2:.0f}px;top:220px;width:{wr:.0f}px;height:900px")}
        <div class="lbl lg stroke" style="left:60px"><span class="fitw" data-max="800">{esc(B["left"])}</span></div>
        <div class="lbl lg stroke" style="left:1100px;color:#FFD400"><span class="fitw" data-max="780">{esc(B["right"])}</span></div>
        <svg class="abs" style="left:620px;top:720px;width:220px;height:220px" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="44" fill="#E8262A" stroke="#fff" stroke-width="7"/><path d="M31 31 L69 69 M69 31 L31 69" stroke="#fff" stroke-width="13" stroke-linecap="round"/></svg>
        <svg class="abs" style="left:1650px;top:600px;width:240px;height:240px" viewBox="0 0 100 100">
          <circle cx="50" cy="50" r="44" fill="#22A447" stroke="#fff" stroke-width="7"/><path d="M27 52 L43 68 L74 35" fill="none" stroke="#fff" stroke-width="13" stroke-linecap="round" stroke-linejoin="round"/></svg>
        <div class="tag" style="left:80px">{esc(B["left_tag"])}</div>
        <div class="tag" style="right:90px;color:#B8F23A">{esc(B["right_tag"])}</div>
        <div class="vs">VS</div>
      </div>
      <div id="C" class="clip v" data-start="2" data-duration="1">
        <div class="rays"></div>
        {pose(C["pose"], f"left:{1536 - wc / 2:.0f}px;top:70px;width:{wc:.0f}px;height:1084px")}
        <div class="big lg stroke">{esc(C["num"])}</div>
        <div class="top lg stroke">{esc(C["top"])}</div><div class="word lg stroke"><span class="fitw" data-max="760">{esc(C["word"])}</span></div>
        <div class="chip"><span class="fitw" data-max="900">{esc(C["chip"])}</span></div>
        <div class="sub lg stroke"><span class="fitw" data-max="760">{esc(C["sub"])}</span></div>
      </div>
    </div>
    <script>
      // C: the words start right after the number, however many digits it has
      (() => {{ const C = document.getElementById("C"), big = C.querySelector(".big"), LIMIT = 1640;
        let right = big.offsetLeft + big.offsetWidth;
        if (LIMIT - right - 24 < 560) {{ const k = (LIMIT - 560 - 24 - big.offsetLeft) / big.offsetWidth;
          big.style.fontSize = (parseFloat(getComputedStyle(big).fontSize) * k) + "px"; right = big.offsetLeft + big.offsetWidth; }}
        const L = right + 24;
        C.querySelectorAll(".top,.word,.sub").forEach((e) => e.style.left = L + "px");
        C.querySelector(".chip").style.left = (L - 30) + "px";
        C.querySelectorAll(".word .fitw,.sub .fitw").forEach((e) => e.dataset.max = LIMIT - L);
        C.querySelector(".chip .fitw").dataset.max = LIMIT + 120 - L; }})();
      document.querySelectorAll(".fitw").forEach((el) => {{
        const max = +el.dataset.max, w = el.offsetWidth;
        if (w > max) el.parentElement.style.fontSize = (parseFloat(getComputedStyle(el.parentElement).fontSize) * max / w) + "px"; }});
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>'''
open(f"{P}/index.html", "w").write(html)
r = subprocess.run(["npx", "--yes", "hyperframes@0.10.28", "snapshot", "--at", "0.5,1.5,2.5"], cwd=P, capture_output=True, text=True)
import re
shots = sorted(re.findall(r"(\S+/frame-0[0-2]-at-[\d.]+s\.png)", r.stdout))
if len(shots) != 3: raise SystemExit("snapshot failed:\n" + r.stdout[-1500:] + r.stderr[-1500:])
os.makedirs(f"{EP}/thumbnails", exist_ok=True)
for s, k in zip(shots, "ABC"):
    out = f"{EP}/thumbnails/{T[k]['name']}.jpg"
    Image.open(s).convert("RGB").resize((1280, 720), Image.LANCZOS).save(out, quality=90)
    print(out, os.path.getsize(out) // 1024, "KB")
