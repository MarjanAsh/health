"""Shared by build_short.py and build_full.py: caption word timings and groups, word anchors,
and the element library that turns an episode.json "show" list into HTML, GSAP calls and
sound cues. See README.md for the element reference."""
import html, json, os, re, shutil
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ENGINE = os.path.dirname(os.path.abspath(__file__))
esc = html.escape
EMOJI_FONT = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"


def norm(s): return re.sub(r"[^a-z0-9-]", "", s.lower())


def mk(text):
    """Escape; [word] -> lime."""
    return re.sub(r"\[(.+?)\]", r'<span class="lime">\1</span>', esc(text))


# ---------- caption words: spread over each line's speech, phrases fitted to its pauses ----------
def _weight(w):
    core = re.sub(r"[^\w-]", "", w)
    return (4 if core.isdigit() else len(core)) + 1.5


def word_times(cap, t):
    phrases = [p.strip() for p in re.split(r"(?<=[,.:?!])\s+", cap) if p.strip()]
    s0, s1 = t["speech"]
    bounds = [s0] + [x for p in t["pauses"] for x in p] + [s1]
    segs = [(bounds[i], bounds[i + 1]) for i in range(0, len(bounds), 2)]
    out = []
    def spread(words, a, b):
        ws = [_weight(w) for w in words]; tot = sum(ws); c = a
        for w, k in zip(words, ws):
            d = (b - a) * k / tot
            out.append([w, round(t["start"] + c, 3), round(t["start"] + c + d, 3)]); c += d
    if len(phrases) == len(segs):
        for p, (a, b) in zip(phrases, segs): spread(p.split(), a, b)
    else:
        words = cap.split(); ws = [_weight(w) for w in words]; tot = sum(ws)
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


def caption_groups(lines, words, per, total, tail):
    groups = []
    for l in lines:
        ws = words[l["id"]]; cur = []
        for i, w in enumerate(ws):
            name_next = i + 1 < len(ws) and w[0] == "Kasrat" and ws[i + 1][0].startswith("Lab")
            if name_next and len(cur) >= 2: groups.append(cur); cur = []
            cur.append(w)
            brk = (re.search(r"[,.:?!]$", w[0]) or len(cur) == per or i == len(ws) - 1) and not name_next
            if brk: groups.append(cur); cur = []
    out = []
    for i, g in enumerate(groups):
        nxt = groups[i + 1][0][1] - 0.05 if i + 1 < len(groups) else total
        out.append({"words": g, "start": round(max(0.1, g[0][1] - 0.05), 3), "end": round(min(nxt, g[-1][2] + tail), 3)})
    return out


def caption_html(groups):
    return "".join('<div id="cg%d" class="cg">%s</div>' % (i, " ".join(
        f'<span id="w{i}_{j}" class="w">{esc(w[0])}</span>' for j, w in enumerate(g["words"]))) for i, g in enumerate(groups))


# ---------- art ----------
def emoji_png(e, dest):
    """A colour emoji as a sticker PNG (white border, ink outline), cached in engine/assets/emoji."""
    name = "e-" + "-".join(f"{ord(c):x}" for c in e if ord(c) != 0xFE0F) + ".png"
    cache = f"{ENGINE}/assets/emoji/{name}"
    if not os.path.exists(cache):
        os.makedirs(os.path.dirname(cache), exist_ok=True)
        im = Image.new("RGBA", (180, 180), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((90, 90), e, font=ImageFont.truetype(EMOJI_FONT, 109), embedded_color=True, anchor="mm")
        im = im.crop(im.getbbox()); im = im.resize((im.width * 2, im.height * 2), Image.LANCZOS)
        pad = 34; W, H = im.width + 2 * pad, im.height + 2 * pad
        A = Image.new("L", (W, H), 0); A.paste(im.split()[3], (pad, pad))
        A = A.point(lambda v: 255 if v > 90 else 0)
        white = A.filter(ImageFilter.MaxFilter(25)); ink = white.filter(ImageFilter.MaxFilter(11))
        out = Image.new("RGBA", (W, H), (20, 20, 20, 0)); out.putalpha(ink)
        wl = Image.new("RGBA", (W, H), (255, 255, 255, 0)); wl.putalpha(white)
        out = Image.alpha_composite(out, wl); out.alpha_composite(im, (pad, pad))
        out.crop(out.getbbox()).save(cache, optimize=True)
    shutil.copy(cache, f"{dest}/{name}")
    return f"assets/{name}"


DUMBBELL = '''<svg viewBox="0 0 240 150" style="overflow:visible;width:100%;height:100%">
  <g stroke="#fff" stroke-width="30" stroke-linejoin="round" fill="#fff">
    <rect x="70" y="62" width="100" height="26" rx="8"/><rect x="18" y="22" width="34" height="106" rx="12"/>
    <rect x="46" y="38" width="24" height="74" rx="9"/><rect x="188" y="22" width="34" height="106" rx="12"/>
    <rect x="170" y="38" width="24" height="74" rx="9"/></g>
  <g stroke="#141414" stroke-width="9" stroke-linejoin="round">
    <rect x="70" y="62" width="100" height="26" rx="8" fill="#B9C2CC"/>
    <rect x="18" y="22" width="34" height="106" rx="12" fill="#3A4049"/><rect x="46" y="38" width="24" height="74" rx="9" fill="#5B636E"/>
    <rect x="188" y="22" width="34" height="106" rx="12" fill="#3A4049"/><rect x="170" y="38" width="24" height="74" rx="9" fill="#5B636E"/></g>
  <rect x="80" y="66" width="80" height="7" rx="3" fill="#fff" opacity=".7"/>
</svg>'''
GLASS = '''<svg viewBox="0 0 230 290" style="overflow:visible;width:100%;height:100%">
  <g fill="none" stroke-linecap="round"><g stroke="#141414" stroke-width="17"><path d="M78,56 C62,40 94,28 78,8"/><path d="M114,50 C98,34 130,22 114,2"/><path d="M150,56 C134,40 166,28 150,8"/></g>
  <g stroke="#fff" stroke-width="8"><path d="M78,56 C62,40 94,28 78,8"/><path d="M114,50 C98,34 130,22 114,2"/><path d="M150,56 C134,40 166,28 150,8"/></g></g>
  <path d="M42,76 L186,76 L171,270 Q170,282 158,282 L70,282 Q58,282 57,270 Z" fill="#fff" stroke="#141414" stroke-width="11" stroke-linejoin="round"/>
  <path d="M52,120 L176,120 L164,262 Q163,270 155,270 L73,270 Q65,270 64,262 Z" fill="#7CCBFF"/>
  <path d="M62,134 L74,252" stroke="#fff" stroke-width="10" stroke-linecap="round" opacity=".75"/>
  <g transform="translate(178,82)"><circle r="42" fill="#FFE14D" stroke="#141414" stroke-width="9"/><circle r="29" fill="#FFF4B0"/>
    <path d="M0,-29 L0,29 M-29,0 L29,0 M-20,-20 L20,20 M20,-20 L-20,20" stroke="#F2C200" stroke-width="5"/></g>
</svg>'''

FLASK_SRC = os.path.join(ENGINE, "..", "..", "channel", "art-src", "kasrat-lab-icon.svg")
_OUT = 'd="M346,130 L346,262 L208,452 Q190,478 206,496 Q216,506 236,506 L564,506 Q584,506 594,496 Q610,478 592,452 L454,262 L454,130 Z"'
_fk = [0]
def flask():
    """The channel's flask logo, outlined in ink so it reads on the bright grounds."""
    s = open(FLASK_SRC).read()
    s = (s.replace('<svg ', '<svg style="overflow:visible" ', 1).replace('fill="rgba(184,242,58,.10)"', 'fill="#fff"')
         .replace(f'<path {_OUT} fill="none" stroke="#B8F23A"', f'<path {_OUT} fill="none" stroke="#141414" stroke-width="52" stroke-linejoin="round"/>\n  <path {_OUT} fill="none" stroke="#B8F23A"')
         .replace('<rect x="316" y="100" width="168" height="36" rx="18" fill="#B8F23A"/>', '<rect x="316" y="100" width="168" height="36" rx="18" fill="#B8F23A" stroke="#141414" stroke-width="12"/>')
         .replace('fill="#B8F23A"/><circle', 'fill="#B8F23A" stroke="#141414" stroke-width="5"/><circle').replace('r="6" fill="#B8F23A"/>', 'r="6" fill="#B8F23A" stroke="#141414" stroke-width="5"/>'))
    _fk[0] += 1
    return s.replace('id="fl"', f'id="fl{_fk[0]}"').replace("url(#fl)", f"url(#fl{_fk[0]})")


CHECK = '<svg viewBox="0 0 24 24"><path d="M4 12.5l5 5L20 6.5" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/></svg>'
CROSS = '<svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round"/></svg>'


# ---------- the element library ----------
class Line:
    """One script line on screen. A(spec): the time an anchor names. Specs: "@" (the line's
    voice start), "word", "word#2" (2nd time it is said), any of these + "+0.4" / "-0.2"."""
    def __init__(self, l, words, v, end, fmt, assets, js, cues):
        self.l, self.id, self.words, self.v, self.end, self.fmt = l, l["id"], words, v, end, fmt
        self.assets, self.JS, self.CUES, self.k, self.stickers = assets, js, cues, 0, 0

    def A(self, spec, off=0.0):
        m = re.match(r"^(.*?)(?:#(\d+))?([+-]\d*\.\d+)?$", spec.strip())
        tok, n, o = m.group(1), int(m.group(2) or 1), float(m.group(3) or 0)
        if tok == "@": return round(self.v + o + off, 3)
        hits = [w[1] for w in self.words if norm(w[0]) == norm(tok)]
        if len(hits) < n: raise SystemExit(f"{self.id}: anchor '{spec}' is not in the caption: {self.l['cap']}")
        return round(hits[n - 1] + o + off, 3)

    def nid(self):
        self.k += 1; return f"{self.id}-e{self.k}"

    def pop(self, sel, t, frm="{y:30}", snd=True):
        self.JS.append(f'pop("{sel}",{t:.3f},{frm});')
        if snd: self.CUES.append((round(t + 0.02, 3), "pop", sel))

    def blur(self, sel, t): self.JS.append(f'blurIn("{sel}",{t:.3f});')

    def enter(self, sel, spec, frm="{y:30}"):
        """Headings said at the line start blur in; everything else pops on its word."""
        if spec.strip() == "@": self.blur(sel, self.v - 0.1)
        else: self.pop(sel, self.A(spec, -0.08), frm)


def _rows(L, rows, cls):
    out = []
    for i, r in enumerate(rows):
        text, at = r[0], r[1]; kind = r[2] if len(r) > 2 else ("ok" if cls == "food" else "")
        rid = f"{L.nid()}"
        if cls == "item":
            if kind.startswith("#"): icon, kc = "", f'n" style="background:{kind}'
            else: icon, kc = (CHECK if kind == "ok" else CROSS if kind == "no" else str(i + 1)), kind or "n"
            if kc == "n" and re.match(r"\W*\d", text):
                raise SystemExit(f"{L.id}: numbered item '{text}' starts with a number, so it reads as "
                                 f"'{i + 1} {text}': mark the items 'ok' (a tick) instead of 'n'")
            out.append(f'<div id="{rid}" class="item"><span class="ic {kc}">{icon}</span><span>{mk(text)}</span></div>')
            L.pop(f"#{rid}", L.A(at, -0.1), "{x:-40}")
        else:
            out.append(f'<div id="{rid}" class="{cls} {kind} fit">{mk(text)}</div>')
            L.pop(f"#{rid}", L.A(at, -0.08), "{y:30}")
    return "".join(out)


SAID = {1: {"1", "pehla", "pehli", "ek", "aik"}, 2: {"2", "doosra", "doosri", "do"},
        3: {"3", "teesra", "teesri", "teen"}, 4: {"4", "chautha", "chauthi", "chaar"},
        5: {"5", "paanchwa", "paanchwi", "paanchwan", "paanch"}, 6: {"6", "chhata", "chhati", "chhe"},
        7: {"7", "saatwa", "saatwan", "saat"}}


def element(L, e):
    """HTML for one element; its animation and sound cues go to L."""
    i = L.nid()
    for h in ("h1", "h2", "h3"):
        if h in e:
            cls = f"{h} fit" + (" xl" if e.get("xl") else "") + (" lime" if e.get("lime") else "")
            st = f' style="--{h}{"xl" if e.get("xl") else ""}:{e["px"]}px"' if e.get("px") else ""   # "px": a bigger heading (a loop reel's one line)
            L.enter(f"#{i}", e["at"]); return f'<div id="{i}" class="{cls}"{st}>{mk(e[h])}</div>'
    if "chip" in e:
        L.enter(f"#{i}", e["at"]); return f'<div id="{i}" class="chip {e.get("c", "dark")} fit">{mk(e["chip"])}</div>'
    if "pills" in e:
        return '<div class="pills">' + "".join(
            (lambda rid: (L.pop(f"#{rid}", L.A(p[1], -0.08), "{y:30}"), f'<div id="{rid}" class="pill {p[2] if len(p) > 2 else ""}">{mk(p[0])}</div>')[1])(L.nid())
            for p in e["pills"]) + "</div>"
    if "items" in e: return f'<div class="items">{_rows(L, e["items"], "item")}</div>'
    if "foods" in e: return f'<div class="foods">{_rows(L, e["foods"], "food")}</div>'
    if "strike" in e:
        rows = e["strike"] if isinstance(e["strike"], list) else [e["strike"]]
        h = "".join(f'<div class="h1 strike-wrap fit" data-layout-allow-overlap>{mk(r)}<span id="{i}-x{k}" class="strike"></span></div>' for k, r in enumerate(rows))
        st = ""
        if e.get("stamp"):
            st = f'<div id="{i}-st" class="stamp" data-layout-allow-overflow data-layout-allow-overlap>{esc(e["stamp"])}</div>'
            ts = L.A(e.get("stamp_at", e["x"]), -0.05)
            L.JS.append(f'tl.fromTo("#{i}-st",{{scale:2.4,rotation:-4,opacity:0}},{{scale:1,rotation:-10,opacity:1,duration:.2,ease:"power4.in"}},{ts:.3f});')
            L.CUES.append((round(ts + 0.196, 3), "thud", f"#{i} stamp"))
        L.enter(f"#{i}", e["at"])
        L.JS.append(f'tl.fromTo({json.dumps([f"#{i}-x{k}" for k in range(len(rows))])},{{scaleX:0}},{{scaleX:1,duration:.24,ease:"power3.inOut",stagger:.14}},{L.A(e["x"], -0.05):.3f});')
        return f'<div id="{i}" class="strikebox{" stamped" if st else ""}" data-layout-allow-overlap>{h}{st}</div>'
    if "num" in e:
        said = {norm(w[0]) for w in L.words}
        if not said & SAID.get(e["num"], {str(e["num"])}):
            raise SystemExit(f"{L.id}: big number {e['num']} is not said in the line (say 'number {e['num']}' or its "
                             f"ordinal, or use a heading): {L.l['cap']}")
        other = [d for d in re.findall(r"\d+", e["title"]) if d != str(e["num"])]
        if other:
            raise SystemExit(f"{L.id}: big number {e['num']} sits beside '{e['title']}' ({', '.join(other)} is another "
                             f"number): a viewer reads the wrong one. Show the said number big instead (h1 '[{other[0]}] ...').")
        t = L.A(e["at"])
        L.pop(f"#{i}-n", t - 0.05, "{rotation:-30}"); L.blur(f"#{i}-t", t + 0.3)
        return f'<div class="row"><div id="{i}-n" class="bignum">{e["num"]}</div><div id="{i}-t" class="h1 xl fit">{mk(e["title"])}</div></div>'
    if "count" in e:
        n = e["count"]; big = e.get("big", False); final = f"{n:,}" if big else str(n)
        pre, post = (mk(x) for x in e.get("fmt", "{n}").split("{n}"))
        t = L.A(e["at"], -0.1); L.pop(f"#{i}", t, "{scale:.5}")
        L.JS.append(f'count("#{i}-v",{t + 0.05:.3f},0,{n},1.2,{str(big).lower()});')
        return (f'<div id="{i}" class="{e.get("style", "h1")} fit">{pre}<span id="{i}-v" class="num cnt" '
                f'style="min-width:{0.66 * len(final):.2f}em">0</span>{post}</div>')
    if "vs" in e:
        cards = []
        for k, c in enumerate(e["vs"]):
            img = emoji_png(c["e"], L.assets) if "e" in c else None
            val = f'<div class="vsv chip {c.get("c", "dark")}">{mk(c["val"])}</div>' if c.get("val") else ""
            cards.append(f'<div id="{i}-c{k}" class="vsc"><img class="vse" src="{img}" alt="">'
                         f'<div class="vsl">{mk(c["label"])}</div>{val}</div>')
            L.pop(f"#{i}-c{k}", L.A(c["at"], -0.08), "{y:40}")
        mid = ""
        if e.get("mid"):
            mid = f'<div id="{i}-m" class="vsm">{esc(e["mid"])}</div>'
            L.pop(f"#{i}-m", L.A(e.get("mid_at", e["vs"][1]["at"]), -0.08), "{scale:.2,rotation:-40}")
        return f'<div class="vs">{cards[0]}{mid}{cards[1]}</div>'
    if "bars" in e:
        lab_in, lab_out = e.get("labels", ["KHANA (ANDAR)", "KHARCH (BAHAR)"])
        L.JS.append(f'tl.fromTo("#{i}-bi",{{scaleY:0}},{{scaleY:1,duration:.7,ease:"power2.out"}},{L.A(e["in"], -0.1):.3f});')
        L.JS.append(f'tl.fromTo("#{i}-bo",{{scaleY:0}},{{scaleY:1,duration:.8,ease:"power2.out"}},{L.A(e["out"], -0.15):.3f});')
        L.CUES.append((L.A(e["in"], -0.08), "pop", f"#{i} in")); L.CUES.append((L.A(e["out"], -0.13), "pop", f"#{i} out"))
        return (f'<div class="bars"><div class="barc"><div class="bart"><div id="{i}-bi" class="barf in"></div></div><div class="barl lime">{mk(lab_in)}</div></div>'
                f'<div class="barc"><div class="bart"><div id="{i}-bo" class="barf out"></div></div><div class="barl" style="color:#ff8a5a">{mk(lab_out)}</div></div></div>')
    if "meter" in e:
        t = L.A(e["at"], -0.1); L.pop(f"#{i}", t, "{y:30}")
        L.JS.append(f'tl.fromTo("#{i}-f",{{scaleX:0}},{{scaleX:1,duration:.6,ease:"power2.out"}},{t + 0.3:.3f});')
        return (f'<div id="{i}" class="meter"><div class="mlab">{mk(e["meter"])}</div><div class="mtrack">'
                f'<div id="{i}-f" class="mfill" style="width:{max(2, e.get("fill", 0.5) * 100):.0f}%"></div></div></div>')
    if "plus" in e:
        L.pop(f"#{i}", L.A(e["at"], -0.1), "{scale:.3}"); return f'<div id="{i}" class="plus"></div>'
    if "cta" in e:
        t = L.A(e["at"], -0.1); L.pop(f"#{i}", t, "{scale:.5}")
        if e.get("bump"):
            L.JS.append(f'tl.to("#{i}-b",{{scale:1.12,duration:.15,yoyo:true,repeat:3}},{L.A(e["bump"]):.3f});')
        if e["cta"] == "follow":
            return f'<div id="{i}" class="cta"><span id="{i}-b" class="cta-btn">FOLLOW</span><span class="cta-name">KASRAT LAB</span></div>'
        return (f'<div id="{i}" class="cta"><div class="brand">{flask()}<span>KASRAT <span class="lime">LAB</span></span></div>'
                f'<div id="{i}-b" class="cta-btn">SUBSCRIBE</div></div>')
    raise SystemExit(f"{L.id}: unknown element {e}")


SPLIT_C = ("#FF6B2C", "#2B9BF0")   # a split scene's halves: left, right


def split_html(L, sp):
    """A split-screen comparison (Shorts): two halves, each with a label, an icon in a circle, a
    number that counts up on its word and a unit; a badge between the numbers; an optional stamp.
    sp: {"L": {"label", "icon" (emoji or css:white / css:yolk / css:egg / css:ghee / css:oil / css:almond / css:gud / css:cheeni), "val" (said in the line, or "?"),
    "unit", "at", "c"}, "R": {...}, "mid": "VS", "mid_at": word, "stamp": text, "stamp_at": word}"""
    i = L.nid(); cap = L.l["cap"]; out = []
    for k, side in enumerate(("L", "R")):
        c = sp[side]; val = str(c.get("val", "?")); sid = f"{i}-{side}"
        if val != "?" and not re.search(rf"(?<![\d.]){re.escape(val)}(?![\d])", cap):
            raise SystemExit(f"{L.id}: split number {val} is not said in the line: {cap}")
        icon = c.get("icon", "")
        ic = (f'<div class="spi {icon[4:]}"></div>' if icon.startswith("css:") else
              f'<img class="spe" src="{emoji_png(icon, L.assets)}" alt="">' if icon else "")
        t0 = max(0.0, L.v - 0.3) + 0.18 * k
        L.pop(f"#{sid}-h", t0, "{y:-30}", snd=False); L.pop(f"#{sid}-c", t0 + 0.06, "{scale:.4}", snd=k == 0)
        t = L.A(c.get("at", "@"), -0.08)
        L.pop(f"#{sid}-n", t, "{scale:.5}")
        if c.get("unit"): L.pop(f"#{sid}-u", t + 0.12, "{y:20}", snd=False)
        if val != "?":
            d = len(val.split(".")[1]) if "." in val else 0
            L.JS.append(f'(function(){{const o={{v:0}},el=q("#{sid}-v");tl.fromTo(o,{{v:0}},{{v:{val},duration:.7,ease:"power2.out",'
                        f'onUpdate:()=>{{el.textContent=o.v.toFixed({d})}}}},{t + 0.04:.3f});}})();')
        zero = "?" if val == "?" else (f"{0:.{len(val.split('.')[1])}f}" if "." in val else "0")
        unit = f'<div id="{sid}-u" class="chip dark spl-u">{mk(c["unit"])}</div>' if c.get("unit") else ""
        # a long label (MOONGPHALI) is set smaller so it stays inside its half (78 px fits about 8 letters)
        n = len(c["label"]); lfs = f' style="font-size:{int(78 * 8.4 / n)}px"' if n > 8 else ""
        out.append(f'<div id="{sid}" class="spl" style="left:{40 + 540 * k}px"><div id="{sid}-h" class="spl-l"{lfs}>{mk(c["label"])}</div>'
                   f'<div id="{sid}-c" class="spl-c">{ic}</div><div id="{sid}-n" class="spl-n"><span id="{sid}-v">{zero}</span></div>{unit}</div>')
    if sp.get("mid"):
        out.append(f'<div id="{i}-m" class="spm">{esc(sp["mid"])}</div>')
        L.pop(f"#{i}-m", L.A(sp.get("mid_at", "@"), -0.08), "{scale:.2,rotation:-40}")
    if sp.get("stamp"):
        ts = L.A(sp["stamp_at"], -0.05)
        out.append(f'<div class="spsw" data-layout-allow-overlap><div id="{i}-st" class="stamp spst">{mk(sp["stamp"])}</div></div>')
        L.JS.append(f'tl.fromTo("#{i}-st",{{scale:2.4,rotation:-4,opacity:0}},{{scale:1,rotation:-10,opacity:1,duration:.2,ease:"power4.in"}},{ts:.3f});')
        L.CUES.append((round(ts + 0.196, 3), "thud", f"#{i} stamp"))
    return "".join(out)


STICKER = {"short": {"x": 795, "y": 870, "size": 200}, "full": {"x": 690, "y": 300, "size": 170}}


def sticker(L, e):
    d = STICKER[L.fmt]; size = e.get("size", d["size"])
    x = e.get("x", d["x"]); y = e.get("y", d["y"] + L.stickers * size * 0.95); L.stickers += 1
    i = L.nid(); s = e["sticker"]
    inner = GLASS if s == "glass" else DUMBBELL if s == "dumbbell" else f'<img src="{emoji_png(s, L.assets)}" alt="" style="width:100%;height:100%;object-fit:contain">'
    t = L.A(e["at"], -0.12)
    L.pop(f"#{i}", t, "{scale:.2,rotation:-25}")
    reps = int((L.end - t - 0.6) / 0.9)
    if reps >= 1:
        L.JS.append(f'tl.fromTo("#{i}-w",{{rotation:-5}},{{rotation:5,duration:.9,ease:"sine.inOut",yoyo:true,repeat:{reps - 1}}},{t + 0.45:.3f});')
    return (f'<div id="{i}" class="sticker" data-layout-allow-overlap style="left:{x - size / 2:.0f}px;top:{y - size / 2:.0f}px;width:{size}px;height:{size}px">'
            f'<div id="{i}-w" class="stw">{inner}</div></div>')


def show(L, items):
    """Pages (split by {"next": word}) of stacked elements, plus free stickers."""
    pages, cur, starts, free = [], [], [None], []
    for e in items:
        if "next" in e: pages.append(cur); cur = []; starts.append(e["next"]); continue
        if "sticker" in e: free.append(sticker(L, e)); continue
        cur.append(element(L, e))
    pages.append(cur)
    out = []
    for k, els in enumerate(pages):
        pid = f"{L.id}-pg{k}"
        out.append(f'<div id="{pid}" class="col"><div class="colz">{"".join(els)}</div></div>')
        if k:
            t = L.A(starts[k], -0.12)
            L.JS.append(f'tl.to("#{L.id}-pg{k - 1}",{{opacity:0,y:-24,duration:.22,ease:"power2.in"}},{t - 0.24:.3f});')
            L.JS.append(f'tl.fromTo("#{pid}",{{opacity:0}},{{opacity:1,duration:.01}},{t - 0.02:.3f});')
    return "".join(out) + "".join(free)


# JS helpers every page carries (before the per-element calls)
JS_HEAD = '''
  const q = (s) => document.querySelector(s);
  const pop = (sel, t, from) => tl.fromTo(sel, Object.assign({ scale: 0.3, opacity: 0 }, from || {}), { scale: 1, opacity: 1, y: 0, x: 0, rotation: 0, duration: 0.42, ease: "back.out(2.2)" }, t);
  const blurIn = (sel, t) => tl.fromTo(sel, { opacity: 0, y: -26, scale: 1.06 }, { opacity: 1, y: 0, scale: 1, duration: 0.28, ease: "power3.out" }, t);
  const count = (sel, t, a, b, dur, big) => { const o = { v: a }; const el = q(sel);
    tl.fromTo(o, { v: a }, { v: b, duration: dur, ease: "power2.out", onUpdate: () => { const v = Math.round(o.v); el.textContent = big ? v.toLocaleString("en-US") : String(v); } }, t); };
  // fit: a line of text wider than its column shrinks; a column taller than its box scales down
  document.querySelectorAll(".colz").forEach((z) => {
    const box = z.parentElement, W = box.clientWidth;
    z.querySelectorAll(".fit").forEach((el) => {
      const row = el.parentElement.classList.contains("row") ? el.parentElement : null;
      const avail = row ? W - (row.offsetWidth - el.offsetWidth) : W, w = el.offsetWidth;
      if (w > avail) el.style.fontSize = (parseFloat(getComputedStyle(el).fontSize) * avail / w * 0.98) + "px"; });
    const k = Math.min(1, box.clientHeight / z.offsetHeight, W / z.offsetWidth); if (k < 1) z.style.transform = "scale(" + k.toFixed(3) + ")";
  });
'''


def project_files(dirp, pid):
    os.makedirs(f"{dirp}/assets", exist_ok=True)
    if not os.path.exists(f"{dirp}/hyperframes.json"):
        json.dump({"$schema": "https://hyperframes.heygen.com/schema/hyperframes.json",
                   "registry": "https://raw.githubusercontent.com/heygen-com/hyperframes/main/registry",
                   "paths": {"blocks": "compositions", "components": "compositions/components", "assets": "assets"},
                   "media": {"autoProxy": True}, "authoringSkill": "hyperframes"}, open(f"{dirp}/hyperframes.json", "w"), indent=2)
        json.dump({"id": pid, "name": pid}, open(f"{dirp}/meta.json", "w"), indent=2)
        json.dump({"name": pid, "private": True, "type": "module", "scripts": {
            "dev": "npx --yes hyperframes@0.10.28 preview", "check": "npx --yes hyperframes@0.10.28 check",
            "render": "npx --yes hyperframes@0.10.28 render"}}, open(f"{dirp}/package.json", "w"), indent=2)


# ---------- face position on a pose picture (for face zooms) ----------
FACE_FIX = {}   # pose -> (fx, fy) when the guess below is wrong (side views, lying poses)
_face_cache = {}
def face_xy(path, pose=None):
    """Centre of the head as fractions of the picture: the top of the figure within the body's
    middle band (raised hands off to the side are skipped), about half a head below it."""
    if pose in FACE_FIX: return FACE_FIX[pose]
    if path in _face_cache: return _face_cache[path]
    import numpy as np
    iw, ih = Image.open(path).size
    if iw > ih * 1.1: raise SystemExit(f"face zoom: pose '{pose or path}' lies down; add it to lib.FACE_FIX or zoom another line")
    rgba = np.asarray(Image.open(path).convert("RGBA")).astype(int); a = rgba[:, :, 3] > 128
    h, w = a.shape; ys, xs = np.nonzero(a)
    y0, y1 = ys.min(), ys.max(); fh = y1 - y0
    R, G, B = rgba[:, :, 0], rgba[:, :, 1], rgba[:, :, 2]
    red = a & (R > 170) & (G < 70) & (B < 70); red[int(y0 + fh * 0.32):] = False   # the Pehlwan's headband
    if red.sum() > 300:
        ry, rx = np.nonzero(red)
        _face_cache[path] = (round(float(rx.mean() / w), 4), round(float((ry.mean() + fh * 0.05) / h), 4))
        return _face_cache[path]
    cx = np.median(xs[ys < y0 + fh * 0.45])            # the upper body's middle
    band = a[:, max(0, int(cx - w * 0.12)):int(cx + w * 0.12)]
    rows = np.nonzero(band.any(axis=1))[0]
    gaps = np.nonzero(np.diff(rows) > 4)[0]              # a gap: floating bits above the head (?, sweat)
    top = rows[gaps[-1] + 1] if len(gaps) and rows[gaps[-1] + 1] < y0 + fh * 0.3 else rows.min()
    fh = y1 - top
    head = a[top:int(top + fh * 0.12)]
    hx = np.nonzero(head)[1]; hx = hx[np.abs(hx - cx) < w * 0.2]
    fx = (hx.mean() if len(hx) else cx) / w; fy = (top + fh * 0.105) / h
    _face_cache[path] = (round(float(fx), 4), round(float(fy), 4))
    return _face_cache[path]
