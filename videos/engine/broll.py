"""B-roll cutaways and close-ups, shared by build_short.py and build_full.py.

A line's "broll" list cuts away from the stage to a picture for part of the line:
  {"img": "naveed-selfie", "at": "selfie", "to": "machine"}   a full-frame scene picture (episode's broll/ folder)
  {"close": "pehlwan-close-shock", "at": "aaah"}              a close-up of the Pehlwan (engine assets/close/)
  optional: "to" (last word shown; default: the next cutaway or the line's end), "move" (in/out/left/right/up),
  "enter" (punch/slide/flash/iris), "y" (close-up: top of the bust in px).
Pictures are cover-cropped to the frame; scenes drift slowly (Ken Burns), close-ups punch in.
Captions stay on top; everything else of the stage is covered while a cutaway is on screen."""
import os
from PIL import Image
from lib import ENGINE, norm

MOVES = ["in", "left", "out", "right", "up"]
ENTERS = ["punch", "slide", "flash", "iris"]
CLOSE_G = ["#2B9BF0", "#FF6B2C", "#FFC531", "#8E5CF0"]
CSS = """
.broll { position:absolute; inset:0; }
.brw { position:absolute; inset:0; overflow:hidden; background:#141414; }
.bri { position:absolute; left:0; top:0; width:100%; height:100%; object-fit:cover; transform-origin:50% 50%; }
.brv { position:absolute; inset:0; pointer-events:none; box-shadow:inset 0 0 160px rgba(0,0,0,.45); }
.brf { position:absolute; inset:0; background:#fff; opacity:0; pointer-events:none; }
.brw.close { background:var(--g); }
.brw.close .rays { opacity:.9; }
.brc { position:absolute; display:block; transform-origin:50% 100%; }
"""


def _cover(src, out, W, H, scale=1.0):
    im = Image.open(src).convert("RGB"); tw, th = round(W * scale), round(H * scale)
    r = max(tw / im.width, th / im.height); im = im.resize((round(im.width * r), round(im.height * r)), Image.LANCZOS)
    l, t = (im.width - tw) // 2, (im.height - th) // 2
    im.crop((l, t, l + tw, t + th)).save(out, quality=90)


def _src(EP, name):
    for d, ext in ((f"{EP}/broll", ".png"), (f"{EP}/broll", ".jpg"), (f"{ENGINE}/assets/broll", ".png"), (f"{ENGINE}/assets/broll", ".jpg")):
        if os.path.exists(f"{d}/{name}{ext}"): return f"{d}/{name}{ext}"
    raise SystemExit(f"broll picture '{name}' not found in {EP}/broll/ or engine/assets/broll/")


def build(fmt, lines, L_of, end_of, EP, P, JS, CUES, W, H, z, start_k=0):
    """lines: script lines; L_of(id) -> lib.Line (for anchors); end_of(id) -> time the cutaway must end by.
    Returns (html, list of (t0, t1) spans)."""
    out, spans, k = [], [], start_k
    for l in lines:
        ents = l.get("broll") or []
        if isinstance(ents, dict): ents = [ents]
        L = L_of(l["id"]); times = []
        for e in ents:
            t0 = L.A(e.get("at", "@"), -0.12)
            times.append(t0)
        for j, e in enumerate(ents):
            t0 = times[j]
            if "to" in e: t1 = L.A(e["to"], 0.5)
            elif "dur" in e: t1 = t0 + e["dur"]
            elif j + 1 < len(ents): t1 = times[j + 1]
            else: t1 = end_of(l["id"])
            t1 = min(t1, end_of(l["id"])) if j + 1 == len(ents) else min(t1, times[j + 1])
            if t1 - t0 < 0.6: raise SystemExit(f"{l['id']}: broll {e} is on screen only {t1 - t0:.2f} s; move its 'at'/'to'")
            bid = f"br{k}"; k += 1
            nxt_cut = j + 1 < len(ents) and abs(times[j + 1] - t1) < 0.05
            prev_cut = j > 0 and abs(spans[-1][1] - t0) < 0.05
            enter = e.get("enter", "flash" if prev_cut else ENTERS[k % len(ENTERS)])
            if "img" in e:
                name = f"br-{e['img']}.jpg"
                src, dst = _src(EP, e["img"]), f"{P}/assets/{name}"
                # remake when the picture changed (a placeholder swapped for the real one)
                if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src): _cover(src, dst, W, H, 1.0)
                body = (f'<img id="{bid}-i" class="bri" src="assets/{name}" alt=""><div class="brv" data-layout-ignore></div>')
                move = e.get("move", MOVES[k % len(MOVES)]); d = t1 - t0 + 0.4
                a, b = {"in": ("{scale:1.02}", "{scale:1.14}"), "out": ("{scale:1.16}", "{scale:1.03}"),
                        "left": ("{scale:1.12,xPercent:3}", "{scale:1.12,xPercent:-3}"), "right": ("{scale:1.12,xPercent:-3}", "{scale:1.12,xPercent:3}"),
                        "up": ("{scale:1.12,yPercent:3}", "{scale:1.12,yPercent:-3}")}[move]
                JS.append(f'tl.fromTo("#{bid}-i",{a},{{{b[1:-1]},duration:{d:.2f},ease:"none"}},{t0:.3f});')
                cls, style = "brw", ""
            else:
                src = f"{ENGINE}/assets/close/{e['close']}.png"
                if not os.path.exists(src): raise SystemExit(f"{l['id']}: close-up '{e['close']}' not in engine/assets/close/")
                im = Image.open(src); top = e.get("y", 300 if fmt == "short" else 90)
                h = H - top + 4; w = h * im.width / im.height
                if fmt == "short" and w > W * 1.25: w = W * 1.25; h = w * im.height / im.width; top = H - h + 4
                left = W / 2 - w / 2 if fmt == "short" else W * 0.5 - w / 2
                name = f"cl-{e['close']}.png"
                if not os.path.exists(f"{P}/assets/{name}"): im.save(f"{P}/assets/{name}")
                al = im.split()[3]; cut = max(al.crop((0, 0, 3, im.height)).getextrema()[1], al.crop((im.width - 3, 0, im.width, im.height)).getextrema()[1]) > 200
                mask = (";-webkit-mask-image:linear-gradient(90deg,transparent 0,#000 9%,#000 91%,transparent 100%);mask-image:linear-gradient(90deg,transparent 0,#000 9%,#000 91%,transparent 100%)"
                        if cut and w < W * 1.02 else "")
                body = (f'<div id="{bid}-r" class="rays" data-layout-ignore></div><div class="dots" data-layout-ignore></div>'
                        f'<img id="{bid}-i" class="brc" src="assets/{name}" alt="" data-layout-allow-overflow '
                        f'style="left:{left:.0f}px;top:{top:.0f}px;width:{w:.0f}px;height:{h:.0f}px{mask}">')
                cls, style = "brw close", f' style="--g:{e.get("g", CLOSE_G[k % len(CLOSE_G)])}"'
                JS.append(f'tl.fromTo("#{bid}-r",{{rotation:0}},{{rotation:{(t1 - t0) * 5:.1f},duration:{t1 - t0 + 0.4:.2f},ease:"none"}},{t0:.3f});')
                JS.append(f'tl.fromTo("#{bid}-i",{{scale:1.3,y:60}},{{scale:1,y:0,duration:.35,ease:"back.out(1.6)"}},{t0:.3f});')
                JS.append(f'tl.to("#{bid}-i",{{scale:1.06,duration:{max(0.3, t1 - t0 - 0.4):.2f},ease:"none"}},{t0 + 0.36:.3f});')
                enter = e.get("enter", "flash" if prev_cut else "punch")
            out.append(f'''
      <div id="{bid}" class="clip broll" data-layout-allow-occlusion data-start="{t0:.3f}" data-duration="{t1 - t0:.3f}" data-track-index="9" data-track-kind="graphics" style="z-index:{z}">
        <div id="{bid}-w" class="{cls}"{style}>{body}<div id="{bid}-f" class="brf" data-layout-ignore></div></div>
      </div>''')
            w_ = f"#{bid}-w"
            if enter == "punch":
                JS.append(f'tl.fromTo("{w_}",{{scale:1.22}},{{scale:1,duration:.32,ease:"power3.out"}},{t0:.3f});')
                JS.append(f'tl.fromTo("#{bid}-f",{{opacity:.55}},{{opacity:0,duration:.22,ease:"power2.out",immediateRender:false}},{t0:.3f});')
                CUES.append((round(t0, 3), "pop", f"{bid} punch"))
            elif enter == "slide":
                JS.append(f'tl.fromTo("{w_}",{{xPercent:100}},{{xPercent:0,duration:.34,ease:"power3.out"}},{t0:.3f});')
                CUES.append((round(t0, 3), "whoosh", f"{bid} slide"))
            elif enter == "iris":
                JS.append(f'tl.fromTo("{w_}",{{clipPath:"circle(0% at 50% 50%)"}},{{clipPath:"circle(75% at 50% 50%)",duration:.36,ease:"power2.inOut"}},{t0:.3f});')
                CUES.append((round(t0, 3), "whoosh", f"{bid} iris"))
            else:
                JS.append(f'tl.fromTo("#{bid}-f",{{opacity:.85}},{{opacity:0,duration:.25,ease:"power2.out",immediateRender:false}},{t0:.3f});')
                CUES.append((round(t0, 3), "whoosh", f"{bid} flash"))
            if not nxt_cut:
                JS.append(f'tl.to("{w_}",{{opacity:0,duration:.18,ease:"power2.in"}},{t1 - 0.18:.3f});')
            spans.append((round(t0, 3), round(t1, 3)))
    return "".join(out), spans


def pick_face(lines, words_of, upright, every=2):
    """Automatic face zooms: on every other line with no effect or cutaway of its own, on a word that
    ends in ! or ? (else the word about 55% in). Returns {line id: anchor word}."""
    out, n = {}, 0
    for l in lines:
        if l.get("face") is False or l.get("broll") or l.get("split") or not upright(l["pose"]): continue
        if any(k in e for e in l.get("fx", []) for k in ("zoom", "face", "grow", "thin")): continue
        n += 1
        if n % every: continue
        ws = words_of(l["id"])
        if len(ws) < 4: continue
        t_first = ws[0][1]
        hit = next((w for w in ws[2:] if w[0].rstrip('"\'').endswith(("!", "?")) and w[1] - t_first > 0.5), None)
        w = hit or ws[int(len(ws) * 0.55)]
        same = [x for x in ws if norm(x[0]) == norm(w[0])]
        out[l["id"]] = w[0] + (f"#{same.index(w) + 1}" if len(same) > 1 else "")
    return out
