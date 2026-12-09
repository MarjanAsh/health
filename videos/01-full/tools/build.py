"""Builds index.html for the full (16:9) video from script.json + timing.json + assets/poses.json.
Every on-screen beat is keyed to the word that says it; the same times feed sfx-cues.json.
usage: python3 tools/build.py [--fake]   (--fake: estimate timing from text, for layout work)"""
import json, re, html, os, sys, wave
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1920, 1080
END_HOLD = 3.0
script = json.load(open(f"{ROOT}/script.json"))
_pj = json.load(open(f"{ROOT}/assets/poses.json")); POSES = _pj["poses"]; CHARACTER = _pj["char"]

if "--fake" in sys.argv:
    t = 0.35; timing = []; prev = 0
    for l in script:
        if l["ch"] != prev: t += 1.45 if l["ch"] < 9 else 0.7; prev = l["ch"]
        d = len(l["cap"].split()) / 2.6 + 0.4
        timing.append({"id": l["id"], "ch": l["ch"], "start": round(t, 3), "dur": round(d, 3), "speech": [0.2, round(d - 0.2, 3)], "pauses": []}); t += d + 0.32
    VO_LEN = t
else:
    timing = json.load(open(f"{ROOT}/timing.json"))
    with wave.open(f"{ROOT}/assets/voice.wav") as wf: VO_LEN = round(wf.getnframes() / wf.getframerate(), 3)
T = {x["id"]: x for x in timing}
TOTAL = round(timing[-1]["start"] + timing[-1]["speech"][1] + END_HOLD, 2)

# ---------- word timings (caption words spread over each line's speech, pauses respected) ----------
def weight(w):
    core = re.sub(r"[^\w-]", "", w)
    return (4 if core.isdigit() else len(core)) + 1.5

def word_times(l):
    t = T[l["id"]]; cap = l["cap"]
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
        for p, (a, b) in zip(phrases, segs): spread(p.split(), a, b)
    else:
        words = cap.split(); ws = [weight(w) for w in words]; tot = sum(ws)
        speech_len = sum(b - a for a, b in segs)
        def at(x):
            for a, b in segs:
                if x <= b - a: return a + x
                x -= b - a
            return segs[-1][1]
        acc = 0
        for w, k in zip(words, ws):
            d = speech_len * k / tot
            out.append([w, round(t["start"] + at(acc), 3), round(t["start"] + at(acc + d - 1e-6), 3)]); acc += d
    return out

WORDS = {l["id"]: word_times(l) for l in script}
norm = lambda s: re.sub(r"[^a-z0-9-]", "", s.lower())

groups = []
for l in script:
    words = WORDS[l["id"]]; cur = []
    for i, w in enumerate(words):
        name_next = i + 1 < len(words) and w[0] == "Kasrat" and words[i + 1][0].startswith("Lab")
        if name_next and len(cur) >= 2: groups.append(cur); cur = []
        cur.append(w)
        brk = (re.search(r"[,.:?!]$", w[0]) or len(cur) == 4 or i == len(words) - 1) and not name_next
        if brk: groups.append(cur); cur = []
for i, g in enumerate(groups):
    g_start = g[0][1] - 0.05
    nxt = groups[i + 1][0][1] - 0.05 if i + 1 < len(groups) else TOTAL
    g_end = min(nxt, g[-1][2] + 0.5)
    groups[i] = {"words": g, "start": round(max(0.1, g_start), 3), "end": round(g_end, 3)}

# ---------- slots, chapter cards, stages ----------
CH_TITLE = {1: ("CRUNCHES KA SACH", "HISSA 1"), 2: ("ASAL FORMULA", "HISSA 2"), 3: ("SQUATS", "HISSA 3 · KAAM 1"), 4: ("PUSH-UPS", "HISSA 4 · KAAM 2"),
            5: ("PLANK", "HISSA 5 · KAAM 3"), 6: ("WALK", "HISSA 6 · KAAM 4"), 7: ("KHANA", "HISSA 7"), 8: ("HAFTE KA PLAN", "HISSA 8")}
CH_KICK = {0: "KASRAT LAB", 1: "1 · CRUNCHES KA SACH", 2: "2 · ASAL FORMULA", 3: "KAAM 1 · SQUATS", 4: "KAAM 2 · PUSH-UPS",
           5: "KAAM 3 · PLANK", 6: "KAAM 4 · WALK", 7: "KHANA", 8: "HAFTE KA PLAN", 9: "YAAD RAKHO"}
GROUND = ["#FFC531", "#2B9BF0", "#FF6B2C"]  # same flat grounds as the Short
# a line "starts" when its voice starts and "ends" when its voice ends (files carry silent edges)
slot = {l["id"]: round(T[l["id"]]["start"] + T[l["id"]]["speech"][0], 3) for l in script}
ends = {l["id"]: round(T[l["id"]]["start"] + T[l["id"]]["speech"][1], 3) for l in script}
cards = []
for i, l in enumerate(script):
    if i and l["ch"] != script[i - 1]["ch"] and l["ch"] in CH_TITLE:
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
       "pushup": ("w", 700), "plank": ("w", 700)}
def place(pose):
    P = POSES[pose]; kind, size = BOX[pose] if P["real"] else BOX["stand"]
    w, h = (size * P["w"] / P["h"], size) if kind == "h" else (size, size * P["h"] / P["w"])
    cx = 470 if kind == "w" else 440
    pad = P["pad"] * h / P["h"]
    return {"left": cx - w / 2, "top": FLOOR - h + pad, "w": w, "h": h, "cx": cx, "pad": pad, "pts": P["pts"]}
def pt(pose, key):
    b = place(pose); fx, fy = b["pts"][key]
    return b["left"] + fx * b["w"], b["top"] + fy * b["h"]

esc = html.escape
FLASK = open(f"{ROOT}/../../channel/art-src/kasrat-lab-icon.svg").read()
# light-ground variant: white glass and an ink outline so the lime flask reads on yellow/blue/orange
_OUT = 'd="M346,130 L346,262 L208,452 Q190,478 206,496 Q216,506 236,506 L564,506 Q584,506 594,496 Q610,478 592,452 L454,262 L454,130 Z"'
FLASK = (FLASK.replace('<svg ', '<svg style="overflow:visible" ', 1)
         .replace('fill="rgba(184,242,58,.10)"', 'fill="#fff"')
         .replace(f'<path {_OUT} fill="none" stroke="#B8F23A"', f'<path {_OUT} fill="none" stroke="#141414" stroke-width="52" stroke-linejoin="round"/>\n  <path {_OUT} fill="none" stroke="#B8F23A"')
         .replace('<rect x="316" y="100" width="168" height="36" rx="18" fill="#B8F23A"/>', '<rect x="316" y="100" width="168" height="36" rx="18" fill="#B8F23A" stroke="#141414" stroke-width="12"/>')
         .replace('fill="#B8F23A"/><circle', 'fill="#B8F23A" stroke="#141414" stroke-width="5"/><circle').replace('r="6" fill="#B8F23A"/>', 'r="6" fill="#B8F23A" stroke="#141414" stroke-width="5"/>'))
assert FLASK.count('stroke="#141414"') == 5, FLASK.count('stroke="#141414"')
_fk = [0]
def flask():
    _fk[0] += 1; return FLASK.replace('id="fl"', f'id="fl{_fk[0]}"').replace("url(#fl)", f"url(#fl{_fk[0]})")
CHECK = '<svg viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CROSS = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></svg>'

JS, CUES = [], []
class Line:
    def __init__(self, l):
        self.l = l; self.id = l["id"]; self.words = WORDS[l["id"]]
        self.v = T[l["id"]]["start"] + T[l["id"]]["speech"][0]
        self.html = []
    def A(self, tok, n=1, off=0.0):
        hits = [w[1] for w in self.words if norm(w[0]) == tok]
        if len(hits) < n: raise SystemExit(f"{self.id}: anchor '{tok}' #{n} not in: {self.l['cap']}")
        return round(hits[n - 1] + off, 3)
    def add(self, h): self.html.append(h)
    def sel(self, s): return f"#{self.id}-{s}"
    # animations (absolute times); each can drop a sound cue
    def pop(self, s, t, frm="{}", snd=True):
        JS.append(f'pop("{self.sel(s)}",{t:.3f},{frm});')
        if snd: CUES.append((round(t + 0.02, 3), "pop", f"{self.id} {s}"))
    def blur(self, s, t):
        JS.append(f'blurIn("{self.sel(s)}",{t:.3f});')
    def js(self, code): JS.append(code)

def item(id_, text, kind="ok", n=None):
    icon = CHECK if kind == "ok" else CROSS if kind == "no" else str(n)
    return f'<div id="{id_}" class="item"><span class="ic {kind}">{icon}</span><span>{text}</span></div>'

def col(L, inner, top=176, height=690):
    L.add(f'<div class="col" style="top:{top}px;height:{height}px">{inner}</div>')

def mlabel(L, pose, text, up=False):
    x, y = pt(pose, "muscle")
    if up:
        L.add(f'<div id="{L.id}-ml" class="mlabel" data-layout-allow-overflow style="left:{x - 13:.0f}px;top:{y - 150:.0f}px;flex-direction:column-reverse;width:26px;overflow:visible">'
              f'<span class="dot"></span><span id="{L.id}-mline" class="line" style="width:5px;height:80px;transform-origin:50% 100%"></span>'
              f'<span id="{L.id}-mtxt" class="txt" style="position:absolute;bottom:106px;left:50%;transform:translateX(-50%)">{text}</span></div>')
    else:
        L.add(f'<div id="{L.id}-ml" class="mlabel" style="left:{x - 13:.0f}px;top:{y - 30:.0f}px;height:60px"><span class="dot"></span>'
              f'<span id="{L.id}-mline" class="line" style="width:56px"></span><span id="{L.id}-mtxt" class="txt">{text}</span></div>')
    t = L.v + 0.6
    L.js(f'tl.fromTo("#{L.id}-ml .dot",{{scale:0}},{{scale:1,duration:.25,ease:"back.out(3)"}},{t:.3f});')
    L.js(f'tl.fromTo("#{L.id}-mline",{{{"scaleY" if up else "scaleX"}:0}},{{{"scaleY" if up else "scaleX"}:1,duration:.22,ease:"power2.out"}},{t + 0.12:.3f});')
    L.js(f'tl.fromTo("#{L.id}-mtxt",{{opacity:0}},{{opacity:1,duration:.25,ease:"power2.out"}},{t + 0.28:.3f});')
    CUES.append((round(t + 0.3, 3), "pop", f"{L.id} muscle label"))

# ---------- the devices, one per line ----------
def d_l01(L):
    col(L, '<div id="l01-a" class="h1 xl">ROZ <span id="l01-n" class="num">100</span></div><div id="l01-b" class="h1 xl">CRUNCHES</div>'
           '<div id="l01-c" class="chip red">PHIR BHI PET WAHIN?</div><div id="l01-d" class="chip green">AAP AKELE NAHI HO</div>')
    b = place("thinking")
    qmarks = not (CHARACTER == "cartoon" and POSES["thinking"]["real"])  # the cartoon's thinking pose draws its own
    if qmarks:
        L.add(f'<div id="l01-q" class="qmarks" style="left:{b["cx"] + 70:.0f}px;top:{b["top"] - 10:.0f}px"><span>?</span><span>?</span><span>?</span></div>')
    L.pop("a", L.v - 0.1, "{y:-40}"); L.pop("b", L.A("crunches") - 0.05, "{y:-40}")
    L.js(f'tl.to("#l01-n",{{scale:1.3,duration:.12,yoyo:true,repeat:1}},{L.A("100"):.3f});')
    L.pop("c", L.A("phir") - 0.05, "{y:30}"); L.pop("d", L.A("aap") - 0.05, "{y:30}")
    if qmarks:
        L.js(f'tl.fromTo("#l01-q span",{{scale:0,opacity:0,y:30}},{{scale:1,opacity:1,y:0,duration:.35,ease:"back.out(2.5)",stagger:.12}},{L.v + 0.3:.3f});')
        for i in range(3): CUES.append((round(L.v + 0.32 + 0.12 * i, 3), "pop", f"l01 ?{i}"))

def d_l02(L):
    col(L, '<div id="l02-h" class="h3">IS VIDEO MEIN</div><div class="items">'
           + item("l02-i1", "AISA KYUN HOTA HAI?", "n", 1) + item("l02-i2", "ASAL TAREEQA", "n", 2) + item("l02-i3", "GHAR PAR, BINA GYM", "n", 3) + '</div>')
    L.blur("h", L.v - 0.1)
    L.pop("i1", L.A("kyun") - 0.1, "{x:-40}"); L.pop("i2", L.A("asal") - 0.1, "{x:-40}"); L.pop("i3", L.A("ghar") - 0.1, "{x:-40}")

def d_l03(L):
    cells = "".join(f'<div class="mcell"><div id="l03-m{i}" class="mfill"></div></div>' for i in range(7))
    col(L, f'<div id="l03-h" class="h3">AAKHIR MEIN</div><div id="l03-t" class="h1">HAFTE KA PLAN</div><div class="mini">{cells}</div>'
           '<div id="l03-c" class="chip red">AAKHIR TAK DEKHNA!</div>')
    L.blur("h", L.v - 0.1); L.pop("t", L.A("hafte") - 0.1, "{y:30}")
    L.js(f'tl.fromTo("#l03-mini .mfill, [id^=l03-m]",{{scaleY:0}},{{scaleY:1,duration:.18,ease:"power2.out",stagger:.07}},{L.A("plan"):.3f});')
    L.pop("c", L.A("to") - 0.05, "{y:30}")

def d_l04(L):
    col(L, '<div id="l04-s" class="chip dark">SPOT REDUCTION</div>'
           '<div id="l04-a" class="h1 strike-wrap">PET KI EXERCISE<span id="l04-x1" class="strike"></span></div>'
           '<div id="l04-b" class="h2 strike-wrap">= SIRF PET KI CHARBI KAM<span id="l04-x2" class="strike"></span></div>')
    L.add('<div id="l04-st" class="stamp" style="left:1330px;top:700px">MYTH</div>')
    L.blur("a", L.v - 0.1); L.blur("b", L.A("sirf") - 0.1)
    L.pop("s", L.A("spot") - 0.05, "{y:-30}")
    t = L.A("science")
    L.js(f'tl.fromTo(["#l04-x1","#l04-x2"],{{scaleX:0}},{{scaleX:1,duration:.24,ease:"power3.inOut",stagger:.14}},{t:.3f});')
    ts = L.A("sach") - 0.05
    L.js(f'tl.fromTo("#l04-st",{{scale:2.4,rotation:-4,opacity:0}},{{scale:1,rotation:-10,opacity:1,duration:.2,ease:"power4.in"}},{ts:.3f});')
    CUES.append((round(ts + 0.196, 3), "thud", "l04 MYTH stamp"))

BLOB = {"face": 120, "armL": 130, "armR": 130, "belly": 200, "thighL": 140, "thighR": 140}
def d_l05(L):
    for k, d in BLOB.items():
        x, y = pt("stand", k)
        L.add(f'<div id="l05-b{k}" class="blob" style="left:{x - d / 2:.0f}px;top:{y - d / 2:.0f}px;width:{d}px;height:{d}px"></div>')
    col(L, '<div id="l05-h" class="h2">CHARBI KAHAN JALTI HAI?</div><div class="pills" style="flex-wrap:wrap;max-width:760px">'
           '<div id="l05-p1" class="pill">CHEHRA</div><div id="l05-p2" class="pill">BAAZU</div><div id="l05-p3" class="pill">TAANGEIN</div><div id="l05-p4" class="pill no">PET BHI</div></div>'
           '<div id="l05-c" class="chip green">POORE JISM SE</div>')
    L.blur("h", L.v - 0.1)
    L.js(f'tl.fromTo("[id^=l05-b]",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:.4,ease:"back.out(2)",stagger:.06}},{L.A("jama") - 0.2:.3f});')
    CUES.append((round(L.A("jama") - 0.18, 3), "pop", "l05 fat spots"))
    for p, tok, keys in [("p1", "chehra", ["face"]), ("p2", "baazu", ["armL", "armR"]), ("p3", "taangein", ["thighL", "thighR"]), ("p4", "pet", ["belly"])]:
        t = L.A(tok) - 0.08; L.pop(p, t, "{y:30}")
        L.js(f'tl.to({json.dumps(["#l05-b" + k for k in keys])},{{scale:1.25,duration:.15,yoyo:true,repeat:1}},{t:.3f});')
    t = L.A("thodi")
    L.js(f'tl.to("[id^=l05-b]",{{scale:.55,opacity:.7,duration:.9,ease:"power2.inOut"}},{t:.3f});')
    L.pop("c", L.A("har") - 0.05, "{y:30}")

def d_l06(L):
    col(L, '<div id="l06-h" class="h2">PEHLE KAHAN SE KAM HOGI?</div><div id="l06-g" class="h1 xl lime">GENES</div>'
           '<div id="l06-t" class="chip dark">TAY KARTE HAIN</div><div id="l06-c" class="chip green">PET AAKHIR MEIN? BILKUL NORMAL</div>')
    L.blur("h", L.v - 0.1); L.pop("g", L.A("genes") - 0.1, "{scale:.5}"); L.pop("t", L.A("tay") - 0.08, "{y:30}")
    L.pop("c", L.A("kisi") - 0.05, "{y:30}")

def d_l07(L):
    abs_ = "".join(f'<div class="ab"></div>' for _ in range(6))
    col(L, '<div id="l07-h" class="h2">CRUNCHES BEKAAR? <span class="lime">NAHI!</span></div>'
           '<div class="layers-wrap"><div id="l07-L" class="layers">'
           '<div id="l07-skin" class="lay skin"></div><div id="l07-fat" class="lay fat"></div>'
           f'<div id="l07-mus" class="lay mus">{abs_}</div></div>'
           '<div id="l07-l1" class="laylbl" style="top:2px">KHAAL</div><div id="l07-l2" class="laylbl" style="top:110px">CHARBI KI TAH</div>'
           '<div id="l07-l3" class="laylbl lime" style="top:300px">PET KE MUSCLES</div></div>', top=170)
    L.pop("h", L.v - 0.1, "{y:-30}")
    L.js(f'tl.fromTo("#l07-L",{{opacity:0,y:40}},{{opacity:1,y:0,duration:.4,ease:"power3.out"}},{L.A("ye") - 0.2:.3f});')
    L.pop("l1", L.A("ye") + 0.1, "{x:-20}", snd=False)
    t = L.A("mazboot"); L.pop("l3", t - 0.1, "{x:-20}")
    L.js(f'tl.to("#l07-mus .ab",{{backgroundColor:"#ff6b6b",duration:.2,yoyo:true,repeat:3,stagger:.04}},{t:.3f});')
    t = L.A("chhupe"); L.pop("l2", t - 0.1, "{x:-20}")
    L.js(f'tl.to("#l07-fat",{{filter:"brightness(1.25)",duration:.25,yoyo:true,repeat:3}},{t:.3f});')
    t = L.A("kam")
    L.js(f'tl.to("#l07-fat",{{scaleY:.28,duration:1.1,ease:"power2.inOut"}},{t:.3f});')
    L.js(f'tl.to(["#l07-mus","#l07-l3"],{{y:-128,duration:1.1,ease:"power2.inOut"}},{t:.3f});')
    L.js(f'tl.to("#l07-l2",{{y:-64,opacity:.6,duration:1.1,ease:"power2.inOut"}},{t:.3f});')
    t = L.A("nazar")
    L.js(f'tl.to("#l07-mus .ab",{{backgroundColor:"#ff7a7a",boxShadow:"0 0 26px rgba(184,242,58,.9)",duration:.3,stagger:.05}},{t:.3f});')
    CUES.append((round(t + 0.02, 3), "pop", "l07 abs show"))

def bars(L, gap=False):
    gb = '<div id="%s-gap" class="gapbox" style="left:0;right:0;bottom:62%%;height:22%%"></div>' % L.id if gap else ""
    return (f'<div class="bars"><div class="barc"><div class="bart"><div id="{L.id}-bi" class="barf in"></div>{gb}</div><div class="barl lime">KHANA (ANDAR)</div></div>'
            f'<div class="barc"><div class="bart"><div id="{L.id}-bo" class="barf out"></div></div><div class="barl" style="color:#ff8a5a">KHARCH (BAHAR)</div></div></div>')
def d_l08(L):
    col(L, '<div id="l08-h" class="h2">ASAL FORMULA</div>' + bars(L) + '<div id="l08-c" class="chip lime">KHARCH &gt; KHANA</div>', top=150, height=720)
    L.blur("h", L.v - 0.1)
    L.js(f'tl.fromTo("#l08-bi",{{scaleY:0}},{{scaleY:1,duration:.7,ease:"power2.out"}},{L.A("energy") - 0.1:.3f});')
    L.js(f'tl.fromTo("#l08-bo",{{scaleY:0}},{{scaleY:1,duration:.8,ease:"power2.out"}},{L.A("kharch") - 0.15:.3f});')
    CUES.append((round(L.A("energy") - 0.08, 3), "pop", "l08 bar in")); CUES.append((round(L.A("kharch") - 0.13, 3), "pop", "l08 bar out"))
    L.pop("c", L.A("kharch") + 0.5, "{y:30}", snd=False)

def d_l09(L):
    col(L, bars(L, gap=True) + '<div id="l09-c" class="h1 lime">CALORIE DEFICIT</div>', top=150, height=720)
    L.js(f'tl.fromTo("#l09-gap",{{opacity:0,scaleY:0}},{{opacity:1,scaleY:1,duration:.5,ease:"back.out(2)",transformOrigin:"50% 100%"}},{L.A("kami") - 0.1:.3f});')
    CUES.append((round(L.A("kami") - 0.08, 3), "pop", "l09 gap"))
    L.js(f'tl.to("#l09-gap",{{backgroundColor:"rgba(243,198,79,.75)",duration:.3,yoyo:true,repeat:3}},{L.A("charbi"):.3f});')
    L.pop("c", L.A("deficit") - 0.35, "{scale:.5}")

def d_l10(L):
    col(L, '<div id="l10-a" class="h1 strike-wrap">BHOOKA RAHNA<span id="l10-x" class="strike"></span></div><div class="items">'
           + item("l10-i1", "THODA KAM, SAHI KHANA") + item("l10-i2", "ROZ THODA ZYADA HILNA JULNA") + '</div>')
    L.blur("a", L.v - 0.1)
    L.js(f'tl.fromTo("#l10-x",{{scaleX:0}},{{scaleX:1,duration:.25,ease:"power3.inOut"}},{L.A("nahi") - 0.05:.3f});')
    L.pop("i1", L.A("thoda") - 0.1, "{x:-40}"); L.pop("i2", L.A("roz") - 0.1, "{x:-40}")

def d_l11(L):
    tiles = ""
    for i, (p, name) in enumerate([("squat", "SQUATS"), ("pushup", "PUSH-UPS"), ("plank", "PLANK"), ("walking", "WALK")], 1):
        P = POSES[p]; hmax, wmax = 180, 300
        k = min(hmax / P["h"], wmax / P["w"])
        tiles += (f'<div id="l11-t{i}" class="tile"><div class="tn">{i}</div><img src="assets/{p}.png" style="width:{P["w"] * k:.0f}px;height:{P["h"] * k:.0f}px" alt="">'
                  f'<div class="tl">{name}</div></div>')
    col(L, f'<div id="l11-h" class="h2">CHAAR KAAM</div><div class="tiles">{tiles}</div>', top=150, height=720)
    t = L.A("chaar") - 0.1; L.pop("h", t, "{y:-30}")
    for i in range(1, 5): L.pop(f"t{i}", t + 0.2 + 0.22 * i, "{y:40}")
    L.js(f'tl.to("[id^=l11-t] img",{{y:-14,duration:.16,yoyo:true,repeat:1,stagger:.1}},{L.A("dekhte"):.3f});')

def ex_title(L, n, title, pills, chip, pose, mtxt, up=False, chip_tok=None):
    ph = "".join(f'<div id="{L.id}-p{i}" class="pill">{p}</div>' for i, (p, _) in enumerate(pills))
    col(L, f'<div class="row"><div id="{L.id}-n" class="bignum">{n}</div><div id="{L.id}-t" class="h1 xl">{title}</div></div>'
           f'<div class="pills">{ph}</div>' + (f'<div id="{L.id}-c" class="chip dark">{chip}</div>' if chip else ""))
    L.pop("n", L.A("number") - 0.05, "{rotation:-30}"); L.blur("t", L.A("number") + 0.3)
    for i, (_, tok) in enumerate(pills): L.pop(f"p{i}", L.A(tok) - 0.08, "{y:30}")
    if chip: L.pop("c", L.A(chip_tok) - 0.1, "{y:30}")
    if mtxt: mlabel(L, pose, mtxt, up)

def d_l12(L): ex_title(L, 1, "SQUATS", [("TAANGEIN", "taangein"), ("KULHE", "kulhe")], "BADE MUSCLES = ZYADA KHARCH", "squat", "TAANGEIN", chip_tok="yani")
def d_l16(L): ex_title(L, 2, "PUSH-UPS", [("SEENA", "seena"), ("KANDHE", "kandhe"), ("BAAZU", "baazu")], "TEENO EK SAATH", "pushup", "SEENA", up=True, chip_tok="teeno")
def d_l20(L): ex_title(L, 3, "PLANK", [("PET", "pet"), ("KAMAR", "kamar")], "ANDAR WALE MUSCLES", "plank", "PET", up=True, chip_tok="andar")

def form(L, title, rows):
    col(L, f'<div id="{L.id}-h" class="h3">{title}</div><div class="items">' + "".join(item(f"{L.id}-i{i}", txt, kind, i + 1) for i, (txt, kind, _) in enumerate(rows)) + '</div>')
    L.blur("h", L.v - 0.1)
    for i, (_, _, tok) in enumerate(rows): L.pop(f"i{i}", L.A(tok) - 0.1, "{x:-40}")
def d_l13(L): form(L, "SAHI TAREEQA", [("PAON KANDHON JITNE KHULE", "ok", "paon"), ("SEENA SEEDHA", "ok", "seena"), ("KURSI KI TARAH NEECHE BAITHO", "ok", "neeche")])
def d_l14(L): form(L, "DHYAN RAKHO", [("GHUTNE UNGLIYON KI SEEDH MEIN", "ok", "ghutne"), ("AEDI ZAMEEN PAR", "ok", "aedi")])
def d_l17(L): form(L, "SAHI TAREEQA", [("HAATH KANDHON SE THODE KHULE", "ok", "haath"), ("SAR SE AEDI TAK SEEDHI LINE", "ok", "sar"), ("KAMAR NA LATKE", "no", "kamar")])
def d_l21(L): form(L, "SAHI TAREEQA", [("KOHNIYAN KANDHON KE NEECHE", "ok", "kohniyan"), ("KULHE NA UPAR, NA NEECHE", "ok", "kulhe"), ("SAANS NA ROKO", "no", "saans")])
def d_l24(L): form(L, "ZYADA QADAM KAISE?", [("PHONE PAR BAAT? CHALTE CHALTE", "n", "phone"), ("KHANE KE BAAD 10 MIN WALK", "n", "khane"), ("LIFT NAHI, SEEDHIYAN", "n", "lift")])

def reps(L, n, rest_tok=None):
    sets = "".join(f'<div class="set"><div id="{L.id}-s{i}" class="setf"></div></div>' for i in range(3))
    col(L, f'<div class="reps"><span id="{L.id}-r" class="num">0</span> × 3</div><div class="sets">{sets}</div><div class="h3">SETS</div>'
           + (f'<div id="{L.id}-c" class="chip dark">SET KE BEECH 1 MINUTE AARAM</div>' if rest_tok else ""))
    t = L.v - 0.05
    L.js(f'count("#{L.id}-r",{t:.3f},0,{n},.8);')
    L.js(f'tl.fromTo("[id^={L.id}-s]",{{scale:0}},{{scale:1,duration:.25,ease:"back.out(2.5)",stagger:.18}},{L.A("teen") - 0.05:.3f});')
    for i in range(3): CUES.append((round(L.A("teen") - 0.03 + 0.18 * i, 3), "pop", f"{L.id} set {i}"))
    if rest_tok: L.pop("c", L.A(rest_tok) - 0.1, "{y:30}")
def d_l15(L): reps(L, 15, "har")
def d_l19(L): reps(L, 10)

def d_l18(L):
    col(L, '<div id="l18-h" class="h3">MUSHKIL LAGE? ASAAN SE SHURU KARO</div><div class="items" style="gap:20px">'
           + item("l18-i1", "DEEWAR KE SAATH", "n", 1) + item("l18-i2", "GHUTNE ZAMEEN PAR", "n", 2) + item("l18-i3", "POORA PUSH-UP", "n", 3) + '</div>'
           '<div id="l18-c" class="chip green">SAB AISE HI SHURU KARTE HAIN</div>')
    L.blur("h", L.v - 0.1)
    L.pop("i2", L.A("ghutne") - 0.1, "{x:-40}"); L.pop("i1", L.A("deewar") - 0.1, "{x:-40}")
    L.pop("i3", L.A("deewar") + 0.7, "{x:-40}"); L.pop("c", L.A("sab") - 0.1, "{y:30}")

def d_l22(L):
    r = 160; c = 2 * 3.14159 * r
    col(L, f'<div class="timer"><svg viewBox="0 0 360 360"><circle cx="180" cy="180" r="{r}" fill="none" stroke="rgba(255,255,255,.15)" stroke-width="22"/>'
           f'<circle id="l22-ring" cx="180" cy="180" r="{r}" fill="none" stroke="#B8F23A" stroke-width="22" stroke-linecap="round" stroke-dasharray="{c:.1f}" stroke-dashoffset="{c:.1f}"/></svg>'
           f'<div class="tv"><span id="l22-v">0</span><small>SECOND</small></div></div>'
           '<div id="l22-c" class="chip dark">HAR HAFTE THODA ZYADA</div><div id="l22-g" class="chip lime">MANZIL: 1 MINUTE</div>')
    t = L.A("tees") - 0.05
    L.js(f'tl.to("#l22-ring",{{attr:{{"stroke-dashoffset":{c / 2:.1f}}},duration:1.6,ease:"power1.inOut"}},{t:.3f});')
    L.js(f'count("#l22-v",{t:.3f},0,30,1.6);')
    L.pop("c", L.A("badhao") - 0.15, "{y:30}")
    t2 = L.A("ek") - 0.1
    L.js(f'tl.to("#l22-ring",{{attr:{{"stroke-dashoffset":0}},duration:1.2,ease:"power1.inOut"}},{t2:.3f});')
    L.js(f'count("#l22-v",{t2:.3f},30,60,1.2);')
    L.pop("g", t2, "{y:30}")

def d_l23(L):
    col(L, '<div class="row"><div id="l23-n" class="bignum">4</div><div id="l23-t" class="h1 xl">WALK</div></div>'
           '<div id="l23-a" class="chip green">SAB SE AASAAN</div>'
           '<div id="l23-c" class="h1">ROZ <span id="l23-s" class="num" style="width:4.3em;text-align:center">0</span></div><div class="h3">QADAM (KAM SE KAM 8,000)</div>')
    L.pop("n", L.A("number") - 0.05, "{rotation:-30}"); L.pop("t", L.A("chalna") - 0.15, "{y:30}")
    L.pop("a", L.A("aasaan") - 0.1, "{y:30}")
    t = L.A("8") - 0.1; L.pop("c", t, "{y:30}", snd=False)
    L.js(f'count("#l23-s",{t:.3f},0,10000,1.5,true);')

def d_l25(L):
    blks = [("PHONE PAR WALK", "#2c4a7a"), ("KHANE KE BAAD WALK", "#2d5b4f"), ("SEEDHIYAN", "#5a3550")]
    b = "".join(f'<div id="l25-k{i}" class="blk" style="background:{c}">{t}</div>' for i, (t, c) in enumerate(blks))
    col(L, f'<div id="l25-h" class="h2">CHHOTI CHHOTI CHEEZEIN</div><div class="stack">{b}</div><div id="l25-c" class="chip red">= BOHAT CALORIES!</div>')
    L.blur("h", L.v - 0.1)
    for i in range(3): L.pop(f"k{i}", L.A("chhoti", 2) + 0.15 + 0.3 * i, "{y:-120}")
    L.pop("c", L.A("bohat") - 0.1, "{scale:.5}")

def d_l26(L):
    col(L, '<div id="l26-h" class="h2">KHANA = SAB SE BADA HISSA</div><div id="l26-k" class="h3" style="color:#ff6b6b">KAM KARO</div>'
           '<div class="foods"><div id="l26-f1" class="food no">MEETHA</div><div id="l26-f2" class="food no">COLD DRINKS</div><div id="l26-f3" class="food no">TALI HUI CHEEZEIN</div></div>')
    L.pop("h", L.A("khana") - 0.1, "{y:-30}"); L.blur("k", L.A("meetha") - 0.3)
    L.pop("f1", L.A("meetha") - 0.08, "{y:30}"); L.pop("f2", L.A("cold") - 0.08, "{y:30}"); L.pop("f3", L.A("tali") - 0.08, "{y:30}")

def d_l27(L):
    col(L, '<div id="l27-k" class="h3">ZYADA KARO</div><div id="l27-p" class="h1 lime">PROTEIN</div>'
           '<div class="foods"><div id="l27-f1" class="food ok">DAAL</div><div id="l27-f2" class="food ok">ANDA</div><div id="l27-f3" class="food ok">DAHI</div><div id="l27-f4" class="food ok">CHICKEN</div><div id="l27-f5" class="food ok">SABZIYAN</div></div>'
           '<div id="l27-c" class="chip dark">PET DER TAK BHARA</div>')
    L.blur("k", L.v - 0.1); L.pop("p", L.A("protein") - 0.1, "{scale:.5}")
    for i, tok in enumerate(["daal", "anda", "dahi", "chicken", "sabziyan"], 1): L.pop(f"f{i}", L.A(tok) - 0.08, "{y:30}")
    L.pop("c", L.A("der") - 0.1, "{y:30}")

def d_l28(L):
    col(L, '<div class="stats"><div id="l28-a" class="stat"><div class="sv">PAANI</div><div class="sl">KHOOB PIYO</div></div>'
           '<div id="l28-b" class="stat"><div class="sv">7-8 GH.</div><div class="sl">NEEND</div></div></div>'
           '<div id="l28-c" class="chip red">KAM NEEND = ZYADA BHOOK</div>')
    L.pop("a", L.A("paani") - 0.1, "{y:40}"); L.pop("b", L.A("neend") - 0.3, "{y:40}"); L.pop("c", L.A("bhook") - 0.15, "{y:30}")

DAYS = ["PEER", "MANGAL", "BUDH", "JUMERAAT", "JUMA", "HAFTA", "ITWAAR"]
def week(L, workouts_now, walk_tok=None, rest_tok=None):
    cells = ""
    for i, d in enumerate(DAYS):
        w = f'<div id="{L.id}-w{i}" class="tagw">WORKOUT</div>' if i in (0, 2, 4) else ""
        k = f'<div id="{L.id}-k{i}" class="tagk">WALK</div>' if walk_tok else ""
        r = f'<div id="{L.id}-r" class="tagr">AARAM</div>' if (rest_tok and i == 6) else ""
        cells += f'<div class="day"><div class="dn">{d}</div>{w}{k}{r}</div>'
    col(L, f'<div id="{L.id}-h" class="h2">HAFTE KA PLAN</div>'
           + ('<div class="h3">WORKOUT = SQUATS + PUSH-UPS + PLANK</div>' if not walk_tok else "")
           + f'<div class="week">{cells}</div>', top=160, height=700)
    return cells
def d_l29(L):
    week(L, True); L.blur("h", L.v - 0.1)
    for i, tok in [(0, "peer"), (2, "budh"), (4, "juma")]: L.pop(f"w{i}", L.A(tok) - 0.08, "{scale:.3}")
def d_l30(L):
    week(L, True, walk_tok="walk", rest_tok="itwaar")
    L.js(f'tl.fromTo("[id^=l30-k]",{{scale:0,opacity:0}},{{scale:1,opacity:1,duration:.3,ease:"back.out(2.2)",stagger:.08}},{L.A("walk") - 0.15:.3f});')
    CUES.append((round(L.A("walk") - 0.12, 3), "pop", "l30 walks"))
    L.pop("r", L.A("itwaar") - 0.05, "{scale:.3}")
    L.js(f'tl.to("#l30-w0, #l30-w2, #l30-w4",{{opacity:1,duration:.01}},{L.v:.3f});')

def d_l31(L):
    col(L, '<div id="l31-h" class="h3">FARQ KAB DIKHEGA?</div><div id="l31-a" class="h1 xl lime">4-8 HAFTE</div>'
           '<div id="l31-c" class="chip dark">WAZAN + KAMAR KA NAAP</div>')
    L.blur("h", L.v - 0.1); L.pop("a", L.A("4") - 0.1, "{scale:.5}"); L.pop("c", L.A("kamar") - 0.1, "{y:30}")

def d_l32(L):
    col(L, '<div id="l32-h" class="h2">CHARBI POORE JISM SE JAATI HAI</div><div class="items">'
           + item("l32-i1", "THODA KAM KHAO") + item("l32-i2", "ROZ HILO") + item("l32-i3", "SABR RAKHO") + '</div>')
    L.pop("h", L.A("poore") - 0.1, "{y:-30}")
    for i, tok in [(1, "khao"), (2, "hilo"), (3, "sabr")]: L.pop(f"i{i}", L.A(tok) - 0.25, "{x:-40}")

def d_l33(L):
    col(L, '<div id="l33-p" class="plus"></div><div id="l33-a" class="h2">BIMARI YA CHOT?</div><div id="l33-b" class="chip green">PEHLE DOCTOR SE MASHWARA</div>')
    L.pop("p", L.v - 0.1, "{scale:.3}"); L.blur("a", L.A("bimari") - 0.1); L.pop("b", L.A("doctor") - 0.15, "{y:30}")

def d_l34(L):
    col(L, '<div id="l34-q" class="chip dark" style="font-size:32px">COMMENT: AAP ROZ KITNE QADAM CHALTE HO?</div>'
           f'<div id="l34-b" class="brand">{flask()}<span>KASRAT <span class="lime">LAB</span></span></div>'
           '<div id="l34-s" class="sub">SUBSCRIBE</div><div id="l34-e" class="h1" style="font-size:70px">PET ANDAR, <span class="lime">JOSH BAHAR!</span></div>')
    L.pop("q", L.A("comment") - 0.1, "{y:30}"); L.pop("b", L.A("kasrat") - 0.15, "{scale:.5}")
    L.pop("s", L.A("subscribe") - 0.15, "{scale:.5}")
    L.js(f'tl.to("#l34-s",{{scale:1.12,duration:.16,yoyo:true,repeat:3}},{L.A("subscribe") + 0.4:.3f});')
    L.pop("e", L.A("pet") - 0.1, "{y:30}")

DEV = {k[2:]: v for k, v in globals().items() if k.startswith("d_l")}

# ---------- assemble ----------
def stage_html(k, s):
    b = place(s["pose"])
    return f'''
      <div id="{s['id']}" class="clip stage" data-start="{s['start']}" data-duration="{round(s['end'] - s['start'], 3)}" data-track-index="1" data-track-kind="graphics" style="z-index:{10 + k}">
        <div id="{s['id']}-cw" class="cw" style="transform-origin:{b['cx']:.0f}px {FLOOR}px">
          <img id="{s['id']}-char" class="char" src="assets/{s['pose']}.png" style="left:{b['left']:.0f}px;top:{b['top']:.0f}px;width:{b['w']:.0f}px;height:{b['h']:.0f}px;transform-origin:50% 100%" alt="">
        </div>
      </div>'''

def stage_js(k, s):
    d = s["end"] - s["start"]; sid = s["id"]; out = []
    g = GROUND[s["ch"] % 3]
    if k and g != GROUND[stages[k - 1]["ch"] % 3]:
        out.append(f'tl.to("#bg",{{"--g":"{g}",duration:.6,ease:"power1.inOut"}},{s["start"]:.3f});')
    t0 = s["start"] + (0.5 if s["start"] > 0 else 0.2)
    if s["start"] > 0:
        out.append(f'tl.fromTo("#{sid}-char",{{scale:.7,y:90,opacity:0}},{{scale:1,y:0,opacity:1,duration:.5,ease:"back.out(1.7)"}},{t0 - 0.3:.3f});')
    span = s["end"] - t0 - 0.4
    p = s["pose"]
    def rep(cycle): return max(1, int(span / cycle)) * 2 - 1
    if p == "squat": out.append(f'tl.fromTo("#{sid}-cw",{{y:0}},{{y:22,duration:.6,ease:"sine.inOut",yoyo:true,repeat:{rep(1.2)}}},{t0:.3f});')
    elif p == "pushup": out.append(f'tl.fromTo("#{sid}-cw",{{y:0}},{{y:16,duration:.5,ease:"sine.inOut",yoyo:true,repeat:{rep(1.0)}}},{t0:.3f});')
    elif p == "walking":
        out.append(f'tl.fromTo("#{sid}-cw",{{x:-40}},{{x:40,duration:{span:.3f},ease:"none"}},{t0:.3f});')
        out.append(f'tl.to("#{sid}-char",{{y:-12,duration:.16,ease:"sine.out",yoyo:true,repeat:{rep(0.32)}}},{t0 + 0.3:.3f});')
    else: out.append(f'tl.fromTo("#{sid}-cw",{{scaleY:1}},{{scaleY:1.012,duration:1.5,ease:"sine.inOut",yoyo:true,repeat:{rep(3.0)}}},{t0:.3f});')
    for lid in s["lines"][1:]:
        out.append(f'tl.to("#{sid}-char",{{scale:1.03,duration:.14,yoyo:true,repeat:1}},{slot[lid]:.3f});')
    if k + 1 < len(stages) and not stages[k + 1]["card"]:
        out.append(f'tl.to("#{sid}-char",{{opacity:0,duration:.3,ease:"power2.in"}},{s["end"] - 0.45:.3f});')
    return out

# chapter kick pills (one clip per chapter), global background, watermark
kicks = []
for ch in sorted({l["ch"] for l in script}):
    first = next(x for x in stages if x["ch"] == ch)
    nxt = next((x for x in stages if x["ch"] > ch), None)
    k0 = 0.0 if ch == 0 else first["start"] + 0.2
    k1 = (nxt["start"] - 0.1 if nxt["card"] else nxt["start"] + 0.3) if nxt else TOTAL
    kicks.append((ch, round(k0, 3), round(k1, 3)))
kick_html = "".join(f'''
      <div id="kick{ch}" class="clip kicks" data-start="{a}" data-duration="{round(b - a, 3)}" data-track-index="7" data-track-kind="graphics" style="z-index:90">
        <div id="kick{ch}-in" class="kick">{esc(CH_KICK[ch])}</div>
      </div>''' for ch, a, b in kicks)
kick_js = [f'pop("#kick{ch}-in",{a + 0.25:.3f},{{x:-30}});' for ch, a, b in kicks if a > 0]

panels_html = []
for i, l in enumerate(script):
    L = Line(l); DEV[l["id"]](L)
    st = slot[l["id"]] - 0.15
    en = slot[script[i + 1]["id"]] - 0.1 if i + 1 < len(script) else TOTAL
    if i + 1 < len(script) and script[i + 1]["id"] in card_at: en = card_at[script[i + 1]["id"]]["start"] + 0.4
    panels_html.append(f'''
      <div id="p-{l['id']}" class="clip panel" data-start="{st:.3f}" data-duration="{en - st:.3f}" data-track-index="{2 + i % 2}" data-track-kind="graphics" style="z-index:{100 + i}">
        <div id="p-{l['id']}-in" class="pin">{''.join(L.html)}</div>
      </div>''')
    JS.append(f'tl.fromTo("#p-{l["id"]}-in",{{opacity:0,y:24}},{{opacity:1,y:0,duration:.3,ease:"power2.out"}},{st + 0.05:.3f});')
    if i + 1 < len(script) and en < TOTAL:
        JS.append(f'tl.to("#p-{l["id"]}-in",{{opacity:0,y:-16,duration:.22,ease:"power2.in"}},{en - 0.24:.3f});')

cards_html = []
for c in cards:
    title, kick = CH_TITLE[c["ch"]]
    cards_html.append(f'''
      <div id="{c['id']}" class="clip card" data-start="{c['start']}" data-duration="{round(c['end'] - c['start'], 3)}" data-track-index="4" data-track-kind="graphics" style="z-index:300">
        <div id="{c['id']}-in" class="cin" style="--g:{GROUND[c['ch'] % 3]}"><div class="crays" data-layout-ignore></div><div class="dots" data-layout-ignore></div><div id="{c['id']}-n" class="cnum">{c['ch']}</div>
          <div class="ctit"><div id="{c['id']}-k" class="k">{kick}</div><div id="{c['id']}-t" class="t">{esc(title)}</div></div>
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

stage_js_all = [j for k, s in enumerate(stages) for j in stage_js(k, s)] + kick_js
cap_html = []
for i, g in enumerate(groups):
    spans = "".join(f'<span id="w{i}_{j}" class="w">{esc(w[0])}</span> ' for j, w in enumerate(g["words"]))
    cap_html.append(f'<div id="cg{i}" class="cg">{spans.strip()}</div>')

css = open(f"{ROOT}/tools/style.css").read()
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
      {''.join(cards_html)}
      <div id="captions" class="clip" data-start="0" data-duration="{TOTAL}" data-track-index="5" data-track-kind="captions" style="z-index:400">
        {''.join(cap_html)}
      </div>
    </div>
    <script>
      window.__DATA = {data};
(function () {{
  const D = window.__DATA;
  const tl = gsap.timeline({{ paused: true }});
  const q = (s) => document.querySelector(s);
  const pop = (sel, t, from) => tl.fromTo(sel, Object.assign({{ scale: 0.3, opacity: 0 }}, from || {{}}), {{ scale: 1, opacity: 1, y: 0, x: 0, rotation: 0, duration: 0.42, ease: "back.out(2.2)" }}, t);
  const blurIn = (sel, t) => tl.fromTo(sel, {{ opacity: 0, y: -26, scale: 1.06 }}, {{ opacity: 1, y: 0, scale: 1, duration: 0.28, ease: "power3.out" }}, t);
  const count = (sel, t, a, b, dur, big) => {{ const o = {{ v: a }}; const el = q(sel);
    tl.fromTo(o, {{ v: a }}, {{ v: b, duration: dur, ease: "power2.out", onUpdate: () => {{ const v = Math.round(o.v / (big ? 50 : 1)) * (big ? 50 : 1); el.textContent = big ? v.toLocaleString("en-US") : String(v); }} }}, t); }};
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
open(f"{ROOT}/index.html", "w").write(page)
json.dump(sorted(CUES), open(f"{ROOT}/sfx-cues-plan.json", "w"), indent=0)
chapters = [{"t": 0.0, "title": "Shuruaat"}] + [{"t": round(c["start"], 1), "title": CH_TITLE[c["ch"]][0].title()} for c in cards]
chapters.append({"t": round(slot["l32"] - 0.6, 1), "title": "Yaad Rakho"})
json.dump(chapters, open(f"{ROOT}/chapters.json", "w"), indent=1)
print("total", TOTAL, "stages", len(stages), "cards", len(cards), "groups", len(groups), "cues", len(CUES))
