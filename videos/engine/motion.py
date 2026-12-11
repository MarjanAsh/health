"""Character acting, shared by build_short.py and build_full.py.

Every Short scene and every full-video stage gets an entrance, an idle loop while the line plays,
and optional beats. Nothing repeats by habit:
- the entrance comes from ENTERS, picked by episode number and scene index, never the same twice
  in a row (a line can name one: "enter": "drop");
- the first scene of a Short uses a FIRST entrance: frame 0 is the Short's cover, so the
  character must already be on screen there;
- each pose has one to three idle loops, picked the same way ("idle": "sway-x" picks one);
- "act": [["word", "hop"], ...] adds a beat on a word (hop, shake, nod, zoom, spin, squash, jump);
- "pose2": ["word", "surprised"] swaps to a second pose on a word, mid-line (Short only).

Layers, outside in: #<id>-en (entrance and exit), #<id>-bt (beats), #<id>-char (idle loop).
Each layer has its own tweens, so they never fight over one property."""

ENTERS = ["pop", "slide-l", "drop", "spin", "rise", "hop", "slide-r", "zoom", "flip"]
FIRST = ["settle", "tilt", "bounce", "lean", "squash"]
IDLE = {"thinking": ["sway", "scratch"], "stand": ["breathe", "sway-x", "proud"], "flex": ["pump", "breathe"],
        "walking": ["walk"], "squat": ["squat"], "pushup": ["pushup"], "plank": ["shake"],
        "explaining": ["wag", "nodding"], "surprised": ["jitter"], "pointing": ["jab", "lean"],
        "waving": ["wave"], "sitting": ["breathe-slow", "nodding"], "running": ["run"], "tired": ["pant"]}
BEATS = {"hop", "shake", "nod", "zoom", "spin", "squash", "jump"}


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
        "spin": f'tl.fromTo("{sel}",{{rotation:0}},{{rotation:360,duration:.6,ease:"back.inOut(1.4)"}},{t:.3f});',
        "squash": (f'tl.to("{sel}",{{scaleY:.82,scaleX:1.12,duration:.1,ease:"power2.in"}},{t:.3f});'
                   f'tl.to("{sel}",{{scaleY:1,scaleX:1,duration:.5,ease:"elastic.out(1,.3)"}},{t + 0.1:.3f});'),
    }
    if kind not in J: raise SystemExit(f"unknown beat '{kind}' (one of {sorted(J)})")
    return [J[kind]]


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
    if len(set(sp)) < 4: raise SystemExit(f"short: only {len(set(sp))} poses ({sorted(set(sp))}); use at least 4")
    fp = [l["pose"] for l in ep["full"]["lines"]]
    share = sum(p in ("thinking", "stand") for p in fp) / max(1, len(fp))
    if share > 0.5: raise SystemExit(f"full: thinking + stand on {share:.0%} of lines; act the lines out with other poses")
