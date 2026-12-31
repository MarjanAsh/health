"""Character acting, shared by build_short.py and build_full.py.

Every Short scene and every full-video stage gets an entrance, an idle loop while the line plays,
and optional beats. Nothing repeats by habit:
- the entrance comes from ENTERS, picked by episode number and scene index, never the same twice
  in a row (a line can name one: "enter": "drop");
- the first scene of a Short uses a FIRST entrance: frame 0 is the Short's cover, so the
  character must already be on screen there;
- each pose has one to three idle loops, picked the same way ("idle": "sway-x" picks one);
- the character acts the words it says (plan_acts): every word gets a small talking bob, and a word
  in WORD_ACTS gets an action that means it, on that word: "squat" -> the squat pose for a moment,
  "nahi" -> a head shake, "sardi" -> a shiver, "dard" -> a wince, "aap" -> pointing at the viewer;
- "act": [["word", "hop"], ...] names an action on a word by hand: a beat (BEATS) or a pose name
  (the character takes that pose on the word, then comes back); "act" wins over WORD_ACTS;
- "pose2": ["word", "surprised"] swaps to a second pose on a word and stays in it;
- "auto": false on a line turns WORD_ACTS off for it (the talking bob stays).

Layers, outside in: -en (entrance, exit) > -ac (beats) > -tk (talking bob) > one stack per pose
(the stacks swap on words; each has its own idle loop). Each layer has its own tweens, so they
never fight over one property."""
import re

ENTERS = ["pop", "slide-l", "drop", "spin", "rise", "hop", "slide-r", "zoom", "flip"]
FIRST = ["settle", "tilt", "bounce", "lean", "squash"]
IDLE = {"thinking": ["sway", "scratch"], "stand": ["breathe", "sway-x", "proud"], "flex": ["pump", "breathe"],
        "walking": ["walk"], "squat": ["squat"], "pushup": ["pushup"], "plank": ["shake"], "plank-neeche": ["shake"], "plank-upar": ["shake"],
        "explaining": ["wag", "nodding"], "surprised": ["jitter"], "pointing": ["jab", "lean"],
        "waving": ["wave"], "sitting": ["breathe-slow", "nodding"], "side-talk": ["wag", "nodding"], "running": ["run"], "tired": ["pant"],
        "patla": ["shake", "breathe"], "mota": ["breathe-slow", "jitter"], "murgi": ["proud", "breathe"], "latki": ["shake"],
        "akda": ["jitter"], "gardan": ["breathe-slow"], "twist": ["breathe-slow"], "edi": ["breathe-slow"], "char-paaye": ["breathe-slow"],
        "jacks": ["squat", "pump"], "ek-taang": ["sway", "breathe"]}
BEATS = {"hop", "shake", "nod", "zoom", "spin", "squash", "jump", "shiver", "wince", "puff", "tilt"}


def pick_enter(n, k, prev, line):
    """Entrance for scene k of episode n (prev: the scene before's entrance)."""
    if line.get("enter"):
        e = line["enter"]
        if e not in ENTERS + FIRST: raise SystemExit(f"{line['id']}: unknown entrance '{e}' (one of {ENTERS + FIRST})")
        return e
    if k == 0: return FIRST[n % len(FIRST)]
    i = (n * 4 + k * 5) % len(ENTERS)
    while ENTERS[i] == prev: i = (i + 1) % len(ENTERS)
    return ENTERS[i]


def enter_js(sel, kind, t, big=1.0):
    """Tweens that bring the layer `sel` in at time t. big scales the travel (1 = Short)."""
    d = lambda v: f"{v * big:.0f}"
    J = {
        "pop": f'tl.fromTo("{sel}",{{scale:.55,y:{d(140)},opacity:0}},{{scale:1,y:0,opacity:1,duration:.5,ease:"back.out(1.7)"}},{t:.3f});',
        "slide-l": f'tl.fromTo("{sel}",{{x:{d(-900)},rotation:-14,opacity:1}},{{x:0,rotation:0,duration:.55,ease:"back.out(1.3)"}},{t:.3f});',
        "slide-r": f'tl.fromTo("{sel}",{{x:{d(900)},rotation:14,opacity:1}},{{x:0,rotation:0,duration:.55,ease:"back.out(1.3)"}},{t:.3f});',
        "drop": f'tl.fromTo("{sel}",{{y:{d(-1400)},opacity:1}},{{y:0,duration:.7,ease:"bounce.out"}},{t:.3f});',
        "rise": f'tl.fromTo("{sel}",{{y:{d(1000)},opacity:1}},{{y:0,duration:.6,ease:"power3.out"}},{t:.3f});',
        "spin": f'tl.fromTo("{sel}",{{rotation:-360,scale:.2,opacity:0}},{{rotation:0,scale:1,opacity:1,duration:.65,ease:"back.out(1.4)"}},{t:.3f});',
        "zoom": f'tl.fromTo("{sel}",{{scale:2.1,opacity:0}},{{scale:1,opacity:1,duration:.45,ease:"power3.out"}},{t:.3f});',
        "flip": f'tl.fromTo("{sel}",{{scaleX:0,opacity:1}},{{scaleX:1,duration:.45,ease:"back.out(2.2)"}},{t:.3f});',
        "hop": (f'tl.fromTo("{sel}",{{y:{d(300)},scaleX:.85,scaleY:1.2,opacity:0}},{{y:{d(-90)},scaleX:.97,scaleY:1.05,opacity:1,duration:.3,ease:"power2.out"}},{t:.3f});'
                f'tl.to("{sel}",{{y:0,scaleX:1.1,scaleY:.86,duration:.18,ease:"power2.in"}},{t + 0.3:.3f});'
                f'tl.to("{sel}",{{scaleX:1,scaleY:1,duration:.3,ease:"back.out(3)"}},{t + 0.48:.3f});'),
        # first scene: the character is on screen at frame 0
        "settle": f'tl.fromTo("{sel}",{{scale:1.1,y:10}},{{scale:1,y:0,duration:.6,ease:"back.out(2)"}},{t:.3f});',
        "tilt": f'tl.fromTo("{sel}",{{rotation:-9}},{{rotation:0,duration:.9,ease:"elastic.out(1,.4)"}},{t:.3f});',
        "bounce": f'tl.fromTo("{sel}",{{y:-70}},{{y:0,duration:.75,ease:"bounce.out"}},{t:.3f});',
        "lean": f'tl.fromTo("{sel}",{{x:-50,rotation:-6}},{{x:0,rotation:0,duration:.75,ease:"back.out(2)"}},{t:.3f});',
        "squash": f'tl.fromTo("{sel}",{{scaleX:1.12,scaleY:.84}},{{scaleX:1,scaleY:1,duration:.7,ease:"elastic.out(1,.35)"}},{t:.3f});',
    }
    return [J[kind]]


def pick_idle(pose, n, k, line):
    opts = IDLE.get(pose, ["breathe"])
    if line.get("idle"):
        if line["idle"] not in IDLE_KINDS: raise SystemExit(f"{line['id']}: unknown idle '{line['idle']}' (one of {sorted(IDLE_KINDS)})")
        return line["idle"]
    return opts[(n + k) % len(opts)]


def idle_js(sel, kind, a, span, amp=1.0, travel=60):
    """A loop on `sel` from a for span seconds; it always ends back at rest."""
    if span < 0.6: return []
    def rep(cycle): return max(1, int(span / cycle)) * 2 - 1
    def loop(frm, to, dur, delay=0.0):
        r = max(1, int(span / (2 * (dur + delay)))) * 2 - 1
        dl = f",repeatDelay:{delay}" if delay else ""
        return f'tl.fromTo("{sel}",{{{frm}}},{{{to},duration:{dur},ease:"sine.inOut",yoyo:true,repeat:{r}{dl}}},{a:.3f});'
    A = lambda v: f"{v * amp:.3g}"
    if kind == "walk":
        return [f'tl.fromTo("{sel}",{{x:{-travel}}},{{x:{travel},duration:{span:.3f},ease:"none"}},{a:.3f});',
                f'tl.fromTo("{sel}",{{y:0}},{{y:{A(-16)},duration:.16,ease:"sine.out",yoyo:true,repeat:{rep(0.32)}}},{a:.3f});']
    if kind == "run":
        return [f'tl.fromTo("{sel}",{{x:{-travel // 2}}},{{x:{travel // 2},duration:{span:.3f},ease:"none"}},{a:.3f});',
                f'tl.fromTo("{sel}",{{y:0}},{{y:{A(-20)},duration:.12,ease:"sine.out",yoyo:true,repeat:{rep(0.24)}}},{a:.3f});']
    if kind == "jitter":   # a shocked tremble, then still
        n = max(1, int(min(span, 1.2) / 0.16)) * 2 - 1
        return [f'tl.fromTo("{sel}",{{rotation:{A(-1.6)}}},{{rotation:{A(1.6)},duration:.08,ease:"sine.inOut",yoyo:true,repeat:{n}}},{a:.3f});',
                f'tl.to("{sel}",{{rotation:0,duration:.15}},{a + (n + 1) * 0.08:.3f});']
    L = {
        "sway": (f"rotation:{A(-2)}", f"rotation:{A(2)}", .9, 0),
        "scratch": ("rotation:0,y:0", f"rotation:{A(-3)},y:{A(-6)}", .5, .35),
        "breathe": ("scaleY:1", f"scaleY:{1 + .015 * amp:.4f}", 1.4, 0),
        "breathe-slow": ("scaleY:1", f"scaleY:{1 + .02 * amp:.4f}", 2.0, 0),
        "sway-x": (f"x:{A(-9)}", f"x:{A(9)}", 1.2, 0),
        "proud": ("y:0", f"y:{A(-14)}", .25, .6),
        "pump": ("scale:1", f"scale:{1 + .045 * amp:.4f}", .2, .55),
        "squat": ("y:0,scaleY:1", f"y:{A(30)},scaleY:.965", .55, 0),
        "pushup": ("y:0", f"y:{A(26)}", .45, 0),
        "shake": (f"x:{A(-3)}", f"x:{A(3)}", .07, 0),
        "wag": (f"rotation:{A(-3)}", f"rotation:{A(3)}", .35, 0),
        "nodding": ("y:0", f"y:{A(9)}", .28, .45),
        "jab": ("scale:1", f"scale:{1 + .05 * amp:.4f}", .2, .7),
        "lean": ("rotation:0", f"rotation:{A(3)}", 1.2, 0),
        "wave": (f"rotation:{A(-3)}", f"rotation:{A(3)}", .3, 0),
        "pant": ("scaleY:1", f"scaleY:{1 + .03 * amp:.4f}", .45, 0),
    }
    frm, to, dur, delay = L[kind]
    return [loop(frm, to, dur, delay)]


IDLE_KINDS = {"walk", "run", "jitter", "sway", "scratch", "breathe", "breathe-slow", "sway-x", "proud", "pump", "squat",
              "pushup", "shake", "wag", "nodding", "jab", "lean", "wave", "pant"}


def beat_js(sel, kind, t, amp=1.0):
    A = lambda v: f"{v * amp:.3g}"
    J = {
        "hop": (f'tl.to("{sel}",{{y:{A(-70)},duration:.16,ease:"power2.out",yoyo:true,repeat:1}},{t:.3f});'),
        "jump": (f'tl.to("{sel}",{{scaleY:.85,scaleX:1.08,duration:.1,ease:"power2.in"}},{t:.3f});'
                 f'tl.to("{sel}",{{y:{A(-130)},scaleY:1.06,scaleX:.96,duration:.22,ease:"power2.out"}},{t + 0.1:.3f});'
                 f'tl.to("{sel}",{{y:0,scaleY:1,scaleX:1,duration:.3,ease:"bounce.out"}},{t + 0.32:.3f});'),
        "shake": f'tl.fromTo("{sel}",{{x:{A(-14)}}},{{x:0,duration:.5,ease:"elastic.out(1.2,.2)"}},{t:.3f});',
        "nod": f'tl.to("{sel}",{{rotation:{A(4)},duration:.14,ease:"power1.out",yoyo:true,repeat:3}},{t:.3f});',
        "zoom": f'tl.to("{sel}",{{scale:1.12,duration:.16,ease:"power2.out",yoyo:true,repeat:1}},{t:.3f});',
        "spin": (f'tl.fromTo("{sel}",{{rotation:0}},{{rotation:360,duration:.6,ease:"back.inOut(1.4)"}},{t:.3f});'
                 f'tl.set("{sel}",{{rotation:0}},{t + 0.61:.3f});'),
        # shivering with cold
        "shiver": (f'tl.fromTo("{sel}",{{x:{A(-7)}}},{{x:{A(7)},duration:.05,ease:"none",yoyo:true,repeat:9,immediateRender:false}},{t:.3f});'
                   f'tl.to("{sel}",{{x:0,duration:.06}},{t + 0.5:.3f});'),
        # a flinch of pain
        "wince": (f'tl.to("{sel}",{{scaleY:.93,scaleX:1.04,rotation:{A(-5)},duration:.12,ease:"power2.out"}},{t:.3f});'
                  f'tl.to("{sel}",{{scaleY:1,scaleX:1,rotation:0,duration:.4,ease:"back.out(2)"}},{t + 0.2:.3f});'),
        # a puffed-out belly (tond, wazan)
        "puff": (f'tl.to("{sel}",{{scaleX:1.12,scaleY:.97,duration:.2,ease:"power2.out"}},{t:.3f});'
                 f'tl.to("{sel}",{{scaleX:1,scaleY:1,duration:.45,ease:"elastic.out(1,.4)"}},{t + 0.3:.3f});'),
        # a puzzled head tilt (questions)
        "tilt": (f'tl.to("{sel}",{{rotation:{A(-6)},duration:.18,ease:"power2.out"}},{t:.3f});'
                 f'tl.to("{sel}",{{rotation:0,duration:.45,ease:"back.out(2)"}},{t + 0.4:.3f});'),
        "squash": (f'tl.to("{sel}",{{scaleY:.82,scaleX:1.12,duration:.1,ease:"power2.in"}},{t:.3f});'
                   f'tl.to("{sel}",{{scaleY:1,scaleX:1,duration:.5,ease:"elastic.out(1,.3)"}},{t + 0.1:.3f});'),
    }
    if kind not in J: raise SystemExit(f"unknown beat '{kind}' (one of {sorted(J)})")
    return [J[kind]]


def talk_js(sel, t, strength=1.0, amp=1.0):
    """The talking bob: a small lift on one spoken word."""
    return [f'tl.to("{sel}",{{y:{-6 * strength * amp:.3g},scaleY:{1 + 0.016 * strength:.4f},duration:.08,ease:"sine.out",yoyo:true,repeat:1}},{t:.3f});']


# ---------- word-synced acting ----------
# A caption word (lower case, no punctuation) -> the action that means it. A pose name swaps the
# character into that pose on the word for a moment; anything else is a beat (beat_js).
_W = {
    "squat": "squat squats baitho baith baithiye uthak-baithak",
    "pushup": "pushup pushups push-up push-ups dand",
    "plank": "plank planks",
    "walking": "chalo chalna chalein chaliye chalta chalti paidal walk walking qadam seedhiyan sair",
    "running": "daud daudna daudo daudte bhaago bhaagna run running jogging treadmill",
    "flex": "mazboot taqat taqatwar muscle muscles fit strong power pehlwan kasrat",
    "pointing": "aap aapka aapki aapke aapko tum tumhara tumhari tumhe comment follow subscribe",
    "thinking": "kyun kyon socho sochiye sawal sawaal shayad kaise raaz",
    "surprised": "achanak hairan hairat tadaak toot toota tooti wow kamaal sachmuch dhamaka maut khatra khatarnak",
    "waving": "salaam assalam assalamualaikum hello alvida bye",
    "tired": "thak thaka thake thaki thakan thakawat haanp haanpna susti sust kamzor",
    "explaining": "samjho samjhiye dekho dekhiye yaad dhyan matlab yaani suniye suno",
    "sitting": "aaram baithe office sofa kursi",
    "shake": "nahi nahin mat ghalat galat ghalti ghaltiyan ruko band mana",
    "nod": "haan sahi theek bilkul zaroor acha achha ji jee",
    "jump": "upar oopar uth utho uthna uthen uthiye jump kood koodo chadhna chadho",
    "squash": "neeche gir gira girna girte bhaari zameen dabao",
    "zoom": "bada badi bade zyada zyaada bohat bahut kaafi double dugna hazaar lakh zaroori sabse",
    "hop": "ek teen chaar char paanch pehla pehli doosra doosri teesra teesri khush mazaa maza shabash wah",
    "shiver": "thand thandi thanda sardi sardiyon sardiyan sard baraf thithur kaanp kaanpna",
    "wince": "dard dukh dukhte dukhta dukhti chot takleef khinchaav akad akdi akda sujan",
    "puff": "tond pet mota moti motapa wazan charbi",
    "spin": "ghoom ghoomo ghumao round chakkar palat",
}
WORD_ACTS = {w: act for act, ws in _W.items() for w in ws.split()}
POSES = set(IDLE)
# poses with no art yet stand in with one that has art, or with a beat
FALLBACK = {"running": "walking", "waving": "hop", "sitting": "squash", "tired": "squash"}
GAP, SWAP_GAP, HOLD = 0.7, 1.1, 1.6


def _key(w): return re.sub(r"[^a-z0-9-]", "", w.lower())


def word_act(words, i):
    """The action for word i of a line ([[word, start, end], ...]), or None."""
    w = words[i][0]; k = _key(w)
    if k == "do" and i and _key(words[i - 1][0]) == "number": return "hop"
    if re.fullmatch(r"\d+", k): return "hop"
    if k in WORD_ACTS: return WORD_ACTS[k]
    if w.endswith("?"): return "tilt"
    return None


def plan_acts(lines, base, have, lo, hi):
    """Plans one character's acting over a Short scene or a full-video stage.
    lines: [(line, words, A, start, end)] in order; base: the pose on screen; have: poses with art;
    lo, hi: actions fall inside this window (after the entrance, before the exit).
    Returns {"switches": [(t, pose)], "beats": [(t, kind)], "talk": [(t, strength)]}:
    a switch shows that pose's stack from t on (a return to the base is a switch too)."""
    ev = []   # (t, action, explicit, stays)
    for l, words, A, s0, s1 in lines:
        for at, kind in l.get("act", []): ev.append((A(at, -0.05), kind, True, False))
        if l.get("pose2"): ev.append((A(l["pose2"][0], -0.05), l["pose2"][1], True, True))
        if l.get("auto", True):
            for i in range(len(words)):
                a = word_act(words, i)
                if a: ev.append((round(words[i][1] - 0.05, 3), a, False, False))
    ex = [e[0] for e in ev if e[2]]
    ev.sort(key=lambda e: (e[0], not e[2]))
    kept, last, last_sw = [], -9.0, -9.0
    for t, a, explicit, stays in ev:
        if a in FALLBACK and a not in have: a = FALLBACK[a]
        if a in POSES and a not in have: continue
        if a not in POSES and a not in BEATS: raise SystemExit(f"unknown action '{a}' (a pose or one of {sorted(BEATS)})")
        swap = a in POSES
        if explicit and swap and t < lo: t = lo        # not in the middle of the entrance
        if not explicit:
            if t < lo or t > hi - (0.9 if swap else 0.45): continue
            if t - last < GAP or (swap and t - last_sw < SWAP_GAP): continue
            if any(0 < x - t < GAP for x in ex): continue
        kept.append((t, a, stays)); last = t
        if swap: last_sw = t
    starts = [s0 for l, w, A, s0, s1 in lines[1:]]
    switches, beats = [], []; cur, home = base, base
    sw = [(t, a, st) for t, a, st in kept if a in POSES]
    for t, a, st in kept:
        if a not in POSES: beats.append((t, a)); continue
        i = sw.index((t, a, st))
        if switches and switches[-1][0] > t: continue          # a return already passed this word
        if a == cur:
            if not any(abs(t - b) < GAP for b, _ in beats): beats.append((t, "zoom"))
            continue
        switches.append((t, a)); cur = a
        nxt = sw[i + 1][0] if i + 1 < len(sw) else hi
        if st:      # "pose2": stays to the end of its line; the next line in the stage starts on the base pose
            nl = [x - 0.05 for x in starts if x > t + 0.3]
            if nl and nl[0] < nxt - 0.3 and nl[0] < hi - 0.4: switches.append((round(nl[0], 3), base)); cur = home = base
            else: home = a
            continue
        back = min([t + HOLD] + [x - 0.05 for x in starts if x > t + 0.3])
        if back < nxt - 0.6 and back < hi - 0.4 and cur != home:
            switches.append((round(back, 3), home)); cur = home
    talk, lt = [], -9.0
    acted = [t for t, _ in switches] + [t for t, _ in beats]
    for l, words, A, s0, s1 in lines:
        for i, (w, ws, we) in enumerate(words):
            t = round(ws - 0.03, 3)
            if t < lo - 0.6 or t > hi or t - lt < 0.2 or any(abs(t - x) < 0.25 for x in acted): continue
            talk.append((t, 1.6 if i == 0 else 1.0 + min(0.5, len(_key(w)) / 16))); lt = t
    return {"switches": switches, "beats": sorted(beats), "talk": talk}


def check_variety(ep, prev_ep):
    """From episode 5 on: a Short must not open on the old thinking -> stand routine, must not open
    on the pose the previous Short opened on, and must use at least four poses; the full video
    may not lean on thinking + stand for more than half its lines."""
    if ep.get("n", 0) < 5: return
    sp = [l["pose"] for l in ep["short"]["lines"]]
    if sp[:2] == ["thinking", "stand"]:
        raise SystemExit("short: opens thinking -> stand again (the routine every reel had); open on another pose")
    if prev_ep and sp[0] == prev_ep["short"]["lines"][0]["pose"]:
        raise SystemExit(f"short: opens on '{sp[0]}' like the previous episode's Short; pick another opening pose")
    if len(set(sp)) < 4 and not ep.get("loop"): raise SystemExit(f"short: only {len(set(sp))} poses ({sorted(set(sp))}); use at least 4")
    if "full" not in ep: return       # a Short-only episode (a part 2)
    fp = [l["pose"] for l in ep["full"]["lines"]]
    share = sum(p in ("thinking", "stand") for p in fp) / max(1, len(fp))
    if share > 0.5: raise SystemExit(f"full: thinking + stand on {share:.0%} of lines; act the lines out with other poses")
