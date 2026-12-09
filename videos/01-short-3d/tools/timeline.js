(function () {
  const D = window.__DATA;
  const tl = gsap.timeline({ paused: true });
  const q = (s) => document.querySelector(s);
  const norm = (s) => s.toLowerCase().replace(/[^a-z0-9-]/g, "");
  const allWords = [];
  D.groups.forEach((g, gi) => g.words.forEach((w, wi) => allWords.push({ t: norm(w[0]), s: w[1], e: w[2], gi, wi })));
  const wordAt = (tok, after) => { const w = allWords.find((x) => x.t === tok && x.s >= (after || 0) - 0.01); return w ? w.s : after; };
  const pop = (sel, t, from) => tl.fromTo(sel, Object.assign({ scale: 0.3, opacity: 0 }, from || {}), { scale: 1, opacity: 1, y: 0, x: 0, rotation: 0, duration: 0.42, ease: "back.out(2.2)" }, t);
  const blurIn = (sel, t) => tl.fromTo(sel, { opacity: 0, filter: "blur(10px)", y: -30 }, { opacity: 1, filter: "blur(0px)", y: 0, duration: 0.22, ease: "power4.out" }, t);

  // ---- caption sizing (fit each group on one or two lines) ----
  const fit = window.__hyperframes && window.__hyperframes.fitTextFontSize;
  D.groups.forEach((g, i) => {
    const el = q("#cg" + i); if (!el || !fit) return;
    const text = g.words.map((w) => w[0]).join(" ").toUpperCase();
    const r = fit(text, { fontFamily: "Archivo Black", fontWeight: 400, maxWidth: 776 / 1.12, baseFontSize: 80, minFontSize: 56, step: 2 });
    if (r && r.fontSize) el.style.fontSize = Math.min(r.fontSize, 86) + "px";
  });

  // ---- scenes: transitions, rays, character entrances ----
  D.scenes.forEach((sc, k) => {
    const t0 = sc.start, dur = sc.end - sc.start;
    tl.fromTo("#" + sc.id + "-rays", { rotation: 0 }, { rotation: dur * 4, duration: dur, ease: "none" }, t0);
    const ch = "#" + sc.id + "-char";
    if (k === 0) {
      tl.fromTo(ch, { scale: 0.94, y: 16 }, { scale: 1, y: 0, duration: 0.6, ease: "back.out(2)" }, 0);
      return;
    }
    const prev = D.scenes[k - 1];
    const iris = k % 2 === 1;
    if (iris) {
      tl.fromTo("#" + sc.id + "-in", { clipPath: "circle(0% at 50% 45%)" }, { clipPath: "circle(78% at 50% 45%)", duration: D.tr, ease: "power2.inOut" }, t0);
      tl.to("#" + prev.id + "-char", { scale: 0.82, opacity: 0.4, duration: D.tr * 0.9, ease: "power3.in" }, t0);
    } else {
      tl.fromTo("#" + sc.id + "-in", { xPercent: 100 }, { xPercent: 0, duration: D.tr, ease: "power3.out" }, t0);
      tl.to("#" + prev.id + "-in", { xPercent: -45, duration: D.tr, ease: "power3.in" }, t0);
    }
    tl.fromTo(ch, { scale: 0.55, y: 140, opacity: 0 }, { scale: 1, y: 0, opacity: 1, duration: 0.5, ease: "back.out(1.7)" }, t0 + D.tr * 0.5);
  });
  const S = Object.fromEntries(D.scenes.map((s) => [s.id, s]));

  // ---- s1: hook ----
  tl.fromTo("#s1-num", { scale: 1 }, { scale: 1.35, duration: 0.12, ease: "power2.out", yoyo: true, repeat: 1 }, wordAt("100", 0));
  pop("#s1-l2", wordAt("phir", 0) - 0.05, { y: 40 });
  tl.fromTo("#s1-l1b", { scale: 1 }, { scale: 1.08, duration: 0.12, ease: "power2.out", yoyo: true, repeat: 1 }, wordAt("crunches", 0));
  tl.fromTo("#s1-char", { rotation: -2 }, { rotation: 2, duration: 0.9, ease: "sine.inOut", yoyo: true, repeat: 3 }, 0.6);

  // ---- s2: myth ----
  const v2 = S.s2.start + 0.3;
  blurIn("#s2-l1", v2 - 0.1);
  tl.fromTo(["#s2-strike", "#s2-strike2"], { scaleX: 0 }, { scaleX: 1, duration: 0.24, ease: "power3.inOut", stagger: 0.14 }, wordAt("sach", v2));
  tl.fromTo("#s2-stamp", { scale: 2.4, rotation: -4, opacity: 0 }, { scale: 1, rotation: -10, opacity: 1, duration: 0.2, ease: "power4.in" }, wordAt("hai", v2) - 0.05);
  tl.fromTo("#s2-char", { y: 0 }, { y: -26, duration: 0.12, ease: "power2.out", yoyo: true, repeat: 1 }, wordAt("hai", v2) + 0.16);
  pop("#s2-l2", wordAt("jism", v2) - 0.05, { y: 30 });

  // ---- s3: squats ----
  const v3 = S.s3.start + 0.3;
  pop("#s3-n", wordAt("number", v3) - 0.05, { rotation: -30 });
  blurIn("#s3-t", wordAt("squats", v3) - 0.05);
  pop("#s3-c", wordAt("squats", v3) + 0.4, { y: 20 });
  const r3 = Math.max(1, Math.floor((S.s3.end - v3 - 0.6) / 1.1));
  tl.fromTo("#s3-char", { y: 0, scaleY: 1 }, { y: 30, scaleY: 0.965, duration: 0.55, ease: "sine.inOut", yoyo: true, repeat: r3 * 2 - 1 }, v3 + 0.4);

  // ---- s4: push-ups ----
  const v4 = S.s4.start + 0.3;
  pop("#s4-n", wordAt("number", v4) - 0.05, { rotation: -30 });
  blurIn("#s4-t", wordAt("push-ups", v4) - 0.05);
  pop("#s4-c", wordAt("push-ups", v4) + 0.4, { y: 20 });
  pop("#s4-p1", wordAt("seena", v4) - 0.05, { y: 30 });
  pop("#s4-p2", wordAt("kandhe", v4) - 0.05, { y: 30 });
  pop("#s4-p3", wordAt("baazu", v4) - 0.05, { y: 30 });
  const r4 = Math.max(1, Math.floor((S.s4.end - v4 - 0.6) / 0.9));
  tl.fromTo(q("#s4-ml") ? ["#s4-char", "#s4-ml"] : "#s4-char", { y: 0 }, { y: 26, duration: 0.45, ease: "sine.inOut", yoyo: true, repeat: r4 * 2 - 1 }, v4 + 0.4);

  // ---- s5: plank ----
  const v5 = S.s5.start + 0.3;
  pop("#s5-n", wordAt("number", v5) - 0.05, { rotation: -30 });
  blurIn("#s5-t", wordAt("plank", v5) - 0.05);
  pop("#s5-c", wordAt("plank", v5) + 0.4, { y: 20 });
  pop("#s5-p1", wordAt("pet", v5) - 0.05, { y: 30 });
  pop("#s5-p2", wordAt("kamar", v5) - 0.05, { y: 30 });
  const n5 = Math.floor((S.s5.end - v5 - 0.6) / 0.07);
  tl.fromTo("#s5-char", { x: -3 }, { x: 3, duration: 0.07, ease: "sine.inOut", yoyo: true, repeat: n5 }, v5 + 0.5);

  // ---- s6: walk ----
  const v6 = S.s6.start + 0.3;
  pop("#s6-n", wordAt("number", v6) - 0.05, { rotation: -30 });
  blurIn("#s6-t", wordAt("number", v6) + 0.25);
  pop("#s6-c", wordAt("roz", v6) - 0.05, { y: 20 });
  const steps = { v: 0 };
  tl.fromTo(steps, { v: 0 }, { v: 10000, duration: 1.4, ease: "power2.out",
    onUpdate: () => { q("#s6-steps").textContent = Math.round(steps.v / 50) * 50 >= 10000 ? "10,000" : (Math.round(steps.v / 50) * 50).toLocaleString("en-US"); } }, wordAt("8", v6));
  pop("#s6-p1", wordAt("meetha", v6) - 0.05, { y: 30, rotation: -8 });
  pop("#s6-p2", wordAt("tali", v6) - 0.05, { y: 30, rotation: 8 });
  tl.fromTo(q("#s6-ml") ? ["#s6-char", "#s6-ml"] : "#s6-char", { x: -70 }, { x: 70, duration: S.s6.end - S.s6.start - 0.4, ease: "none" }, S.s6.start + 0.4);
  const n6 = Math.floor((S.s6.end - S.s6.start - 0.6) / 0.32);
  tl.fromTo(q("#s6-ml") ? ["#s6-char", "#s6-ml"] : "#s6-char", { y: 0 }, { y: -16, duration: 0.16, ease: "sine.out", yoyo: true, repeat: n6 }, S.s6.start + 0.5);

  // ---- s7: close ----
  const v7 = S.s7.start + 0.3;
  pop("#s7-l1", wordAt("pet", v7) - 0.05, { y: -40 });
  pop("#s7-l2", wordAt("josh", v7) - 0.05, { y: -40 });
  tl.fromTo("#s7-char", { scale: 1 }, { scale: 1.06, duration: 0.15, ease: "power2.out", yoyo: true, repeat: 1 }, wordAt("bahar", v7));
  pop("#s7-cta", wordAt("aisi", v7) - 0.05, { y: 60 });
  tl.fromTo("#s7-cta .cta-btn", { scale: 1 }, { scale: 1.12, duration: 0.14, ease: "power2.out", yoyo: true, repeat: 1 }, wordAt("follow", v7));

  // ---- 3D look: question marks over the head, muscle callouts ----
  if (q("#s1-q")) {
    tl.fromTo("#s1-q span", { scale: 0, opacity: 0, y: 30 }, { scale: 1, opacity: 1, y: 0, duration: 0.35, ease: "back.out(2.5)", stagger: 0.12 }, 0.45);
    tl.fromTo("#s1-q span", { rotation: -10 }, { rotation: 10, duration: 0.5, ease: "sine.inOut", yoyo: true, repeat: 5, stagger: 0.1 }, 0.9);
  }
  D.scenes.forEach((sc) => {
    const ml = "#" + sc.id + "-ml";
    if (!q(ml)) return;
    const t = sc.start + D.tr + 0.85;
    tl.fromTo(ml + " .dot", { scale: 0 }, { scale: 1, duration: 0.25, ease: "back.out(3)" }, t);
    tl.fromTo(ml + " .line", { scaleX: 0 }, { scaleX: 1, duration: 0.22, ease: "power2.out" }, t + 0.12);
    tl.fromTo(ml + " .txt", { scale: 0.4, opacity: 0 }, { scale: 1, opacity: 1, duration: 0.3, ease: "back.out(2.2)" }, t + 0.28);
    tl.fromTo(ml + " .dot", { boxShadow: "0 0 10px rgba(232,38,42,.5)" }, { boxShadow: "0 0 34px rgba(232,38,42,1)", duration: 0.45, ease: "sine.inOut", yoyo: true, repeat: 5 }, t + 0.4);
  });

  // ---- captions ----
  D.groups.forEach((g, i) => {
    const el = "#cg" + i;
    tl.set(el, { visibility: "visible" }, g.start);
    tl.fromTo(el, { opacity: 0, y: 18, scale: 0.94 }, { opacity: 1, y: 0, scale: 1, duration: 0.1, ease: "power2.out" }, g.start);
    g.words.forEach((w, j) => {
      const ws = "#w" + i + "_" + j;
      tl.set(ws, { color: "var(--word)" }, w[1]);
      tl.set(ws, { scale: 1.16 }, w[1]);
      tl.to(ws, { scale: 1, duration: 0.16, ease: "power2.out" }, w[1]);
      const nextStart = j + 1 < g.words.length ? g.words[j + 1][1] : g.end;
      tl.set(ws, { color: "#ffffff" }, Math.min(nextStart, g.end - 0.001));
    });
    tl.to(el, { opacity: 0, duration: 0.08, ease: "power2.in" }, g.end - 0.08);
    tl.set(el, { opacity: 0, visibility: "hidden" }, g.end);
  });

  window.__timelines = window.__timelines || {};
  window.__timelines["main"] = tl;
  tl.seek(0);
})();
