// horarium.js — the clock of the Hours.
//
// A full dial with the eight Hours evenly round it: Sext at the top (noon), Vespers
// at the right horizon (sunset), Matins at the foot (midnight), Prime at the left
// horizon (sunrise). The selector's angle maps to the time each Hour is typically
// prayed, so the dial is a sky: as the selector moves the sun or moon rides with it,
// daylight comes and goes, and the stars and constellations wheel about the pole.
// The selector follows a mouse anywhere on the page and a finger on the dial, on a
// critically damped spring, and leans gently into the Hour it nears.

const TAU = Math.PI * 2;
// clockwise from the top; typical hour of prayer (Divino Afflatu horarium, as kept in choir)
const LAYOUT = [
  { key: "Sext", t: 12 }, { key: "None", t: 15 }, { key: "Vespers", t: 18 }, { key: "Compline", t: 21 },
  { key: "Matins", t: 24 }, { key: "Lauds", t: 28.5 }, { key: "Prime", t: 30.5 }, { key: "Terce", t: 33 },
];
const SLOT = TAU / LAYOUT.length;

// angle (radians, clockwise from top) -> hour of the day, 0-24
function timeOf(a) {
  a = ((a % TAU) + TAU) % TAU;
  const i = Math.floor(a / SLOT), f = a / SLOT - i;
  const t0 = LAYOUT[i].t, t1 = i + 1 < LAYOUT.length ? LAYOUT[i + 1].t : 36;
  return (t0 + (t1 - t0) * f) % 24;
}
function angleOfTime(h) {
  let t = h < 12 ? h + 24 : h; // 12..36
  for (let i = 0; i < LAYOUT.length; i++) {
    const t0 = LAYOUT[i].t, t1 = i + 1 < LAYOUT.length ? LAYOUT[i + 1].t : 36;
    if (t >= t0 && t <= t1) return (i + (t - t0) / (t1 - t0)) * SLOT;
  }
  return 0;
}
const wrap = (a) => Math.atan2(Math.sin(a), Math.cos(a));
const smooth = (e0, e1, x) => { const t = Math.min(1, Math.max(0, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
const bell = (x, mu, s) => Math.exp(-0.5 * ((x - mu) / s) ** 2);
const hdist = (a, b) => { const d = Math.abs(a - b) % 24; return Math.min(d, 24 - d); };

function hex(c) {
  c = c.trim();
  if (c.startsWith("rgb")) return c.match(/[\d.]+/g).slice(0, 3).map(Number);
  c = c.replace("#", "");
  if (c.length === 3) c = c.split("").map((x) => x + x).join("");
  return [0, 2, 4].map((i) => parseInt(c.slice(i, i + 2), 16));
}
const mix = (a, b, t) => a.map((v, i) => v + (b[i] - v) * t);
const rgba = (c, a = 1) => `rgba(${c.map((v) => Math.round(v)).join(",")},${a})`;
const lum = (c) => { const s = c.map((v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4; }); return 0.2126 * s[0] + 0.7152 * s[1] + 0.0722 * s[2]; };

// stylised asterisms (local coordinates, roughly to shape) with the hour each stands highest
const ASTERISMS = [
  { name: "Cygnus", at: 21, r: 0.52, a: 0.3, pts: [[0, -1], [0, -0.35], [0, 0.35], [0, 0.95], [-0.62, -0.25], [0.62, -0.4]], lines: [[0, 1], [1, 2], [2, 3], [4, 1], [1, 5]] },
  { name: "Lyra", at: 20, r: 0.7, a: 1.1, pts: [[0, -0.9], [-0.2, -0.2], [0.25, -0.15], [-0.15, 0.55], [0.32, 0.6]], lines: [[0, 1], [0, 2], [1, 2], [1, 3], [2, 4], [3, 4]] },
  { name: "Cassiopeia", at: 23.5, r: 0.38, a: 2.3, pts: [[-1, -0.2], [-0.5, 0.45], [0, -0.05], [0.5, 0.5], [1, -0.25]], lines: [[0, 1], [1, 2], [2, 3], [3, 4]] },
  { name: "Orion", at: 1.5, r: 0.62, a: 3.5, pts: [[-0.55, -0.95], [0.5, -0.85], [-0.18, -0.05], [0, 0], [0.18, 0.05], [-0.6, 0.95], [0.6, 0.85], [0, -1.35]], lines: [[0, 2], [1, 4], [2, 3], [3, 4], [2, 5], [4, 6], [0, 7], [1, 7]] },
  { name: "Ursa Major", at: 3.5, r: 0.45, a: 4.6, pts: [[-1.1, -0.1], [-0.65, -0.25], [-0.25, -0.15], [0.1, 0.05], [0.25, 0.5], [0.85, 0.55], [0.95, 0.05]], lines: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5], [5, 6], [6, 3]] },
  { name: "Corona", at: 4.5, r: 0.72, a: 5.5, pts: [[-0.8, 0.1], [-0.55, 0.45], [-0.15, 0.62], [0.25, 0.6], [0.6, 0.42], [0.82, 0.05]], lines: [[0, 1], [1, 2], [2, 3], [3, 4], [4, 5]] },
  { name: "Crux", at: 2.5, r: 0.82, a: 2.9, pts: [[0, -0.8], [0, 0.85], [-0.55, 0.05], [0.5, -0.1]], lines: [[0, 1], [2, 3]] },
];

export function createHorarium({ root, hours, onOpen, onHover, onLive, reduced }) {
  const face = root.querySelector(".hz-sky");
  const svg = root.querySelector(".hz-ring");
  const stationsEl = root.querySelector(".hz-stations");
  const lens = root.querySelector(".hz-lens");
  const centre = root.querySelector(".hz-centre");
  const ctx = face.getContext("2d");
  const byKey = Object.fromEntries(hours.map((h) => [h.key, h]));

  let G = null;                 // geometry
  let pal = null;               // scheme colours
  let theta = 0, vel = 0, target = 0;
  let selected = "Prime", hovered = null, due = null, prayed = new Set(), isToday = true;
  let mode = "idle";            // idle | mouse | drag
  let live = false;             // at rest the clock keeps the present time (today only)
  let palFrom = null, palTo = null, palT0 = 0;   // the sky fades between liturgical schemes
  let stickyTimer = 0;
  let lastMove = 0, raf = 0, idle = 0, last = 0, running = false, drawn = false;
  let drag = null;

  // seeded stars
  let seed = 9;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const STARS = Array.from({ length: 170 }, () => ({ r: Math.sqrt(rnd()) * 0.98, a: rnd() * TAU, s: 0.35 + rnd() ** 2.4 * 1.4, tw: rnd() * TAU, sp: 0.6 + rnd() * 1.6 }));

  // stations
  stationsEl.innerHTML = LAYOUT.map((L, i) => {
    const h = byKey[L.key];
    return `<button class="hz-st" data-h="${L.key}" data-i="${i}" style="--i:${i}"><span class="hz-disc"><b>${h.init}</b></span><span class="hz-l">${L.key}</span></button>`;
  }).join("");
  // keyboard order follows the day, not the dial
  const order = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"];
  order.forEach((k, n) => { stationsEl.querySelector(`[data-h="${k}"]`).style.order = n; });
  const stEls = [...stationsEl.children];
  stEls.forEach((b) => {
    b.addEventListener("focus", () => { if (mode !== "drag" && b.matches(":focus-visible")) choose(b.dataset.h); });
    b.addEventListener("click", (e) => { if (root.dataset.justDragged) { e.preventDefault(); return; } onOpen(b.dataset.h); });
  });

  function angleOfKey(k) { return LAYOUT.findIndex((L) => L.key === k) * SLOT; }
  function nearest(a) { const i = Math.round((((a % TAU) + TAU) % TAU) / SLOT) % LAYOUT.length; return LAYOUT[i].key; }

  function readPalette() {
    const cs = getComputedStyle(root);
    const g = (n) => hex(cs.getPropertyValue(n) || "#000");
    const next = { n0: g("--sk-night0"), n1: g("--sk-night1"), sig: g("--sk-sig"), acc: g("--sk-acc"),
            d0: g("--sk-day0"), d1: g("--sk-day1"), main: g("--sk-main"), warm: g("--sk-warm"), ink: g("--sk-light") };
    palFrom = pal || next; palTo = next; palT0 = performance.now();
    if (!pal || reduced.matches) pal = next;
  }
  function tweenPalette(now) {
    if (!palTo || pal === palTo) return false;
    const k = Math.min(1, (now - palT0) / 900), e = 1 - (1 - k) ** 3;
    pal = Object.fromEntries(Object.keys(palTo).map((n) => [n, mix(palFrom[n], palTo[n], e)]));
    if (k >= 1) pal = palTo;
    return k < 1;
  }
  const nowAngle = () => angleOfTime(nowH());
  const clock = () => new Date().toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });

  function layout() {
    const W = root.clientWidth;
    if (W < 120) return false;           // hidden (the Hour fills the screen): lay out when shown
    const R = W / 2, dpr = Math.min(devicePixelRatio || 1, 2);
    const Rk = R - 24, Rs = R - 44;
    G = { W, R, Rk, Rs, dpr };
    face.width = Math.round(Rk * 2 * dpr); face.height = face.width;
    face.style.width = face.style.height = `${Rk * 2}px`;
    face.style.left = face.style.top = `${R - Rk}px`;
    stEls.forEach((b) => {
      const a = angleOfKey(b.dataset.h);
      b.style.setProperty("--x", `${(R + Rs * Math.sin(a)).toFixed(1)}px`);
      b.style.setProperty("--y", `${(R - Rs * Math.cos(a)).toFixed(1)}px`);
      // labels sit toward the centre, out of the selector's way
      b.style.setProperty("--lx", `${(-Math.sin(a) * 38).toFixed(1)}px`);
      b.style.setProperty("--ly", `${(Math.cos(a) * 38).toFixed(1)}px`);
    });
    drawRing();
    place();
    frame(performance.now(), true);
  }

  function arc(r, a0, a1) {
    const p = (a) => [G.R + r * Math.sin(a), G.R - r * Math.cos(a)];
    const [x0, y0] = p(a0), [x1, y1] = p(a1);
    return `M${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 ${a1 - a0 > Math.PI ? 1 : 0} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`;
  }
  function drawRing() {
    const { R, W } = G;
    svg.setAttribute("viewBox", `0 0 ${W} ${W}`);
    const segs = LAYOUT.map((L, i) => {
      const a = i * SLOT, gap = 0.08;
      return `<path class="hz-seg${prayed.has(L.key) ? " on" : ""}" data-h="${L.key}" d="${arc(R - 13, a - SLOT / 2 + gap, a + SLOT / 2 - gap)}"/>`;
    }).join("");
    let ticks = "";
    for (let k = 0; k < 48; k++) {
      const a = k * TAU / 48, major = k % 6 === 0;
      const r0 = R - (major ? 30 : 27), r1 = R - 24;
      ticks += `<line class="hz-tick${major ? " maj" : ""}" x1="${(R + r0 * Math.sin(a)).toFixed(1)}" y1="${(R - r0 * Math.cos(a)).toFixed(1)}" x2="${(R + r1 * Math.sin(a)).toFixed(1)}" y2="${(R - r1 * Math.cos(a)).toFixed(1)}"/>`;
    }
    const now = angleOfTime(nowH());
    svg.innerHTML = `
      <circle class="hz-frame" cx="${R}" cy="${R}" r="${R - 2}"/><circle class="hz-frame" cx="${R}" cy="${R}" r="${R - 6}"/>
      ${segs}
      <circle class="hz-rim" cx="${R}" cy="${R}" r="${G.Rk}"/>
      ${ticks}
      <g class="hz-now${isToday ? "" : " off"}" transform="rotate(${(now * 180 / Math.PI).toFixed(2)} ${R} ${R})"><path d="M${R} ${3} l5 9 h-10z"/></g>
`;
  }

  function nowH() { const d = new Date(); return d.getHours() + d.getMinutes() / 60; }

  function place() {
    if (!G) return;
    const { R, Rs } = G;
    lens.style.setProperty("--x", `${(R + Rs * Math.sin(theta)).toFixed(1)}px`);
    lens.style.setProperty("--y", `${(R - Rs * Math.cos(theta)).toFixed(1)}px`);
  }

  function hover(k) {
    if (k === hovered) return;
    hovered = k;
    stEls.forEach((b) => b.classList.toggle("near", b.dataset.h === k));
    paintCentre();
    onHover?.(k);
  }

  function paintCentre() {
    const k = hovered || selected, h = byKey[k];
    stEls.forEach((b) => b.classList.toggle("cur", b.dataset.h === k));
    const n = prayed.size;
    const isDue = isToday && due === k;
    const when = live && !hovered ? ` · ${clock()}` : "";
    centre.innerHTML = `<span class="hz-la" lang="la">${h.la}</span><span class="hz-en">${k}${isDue ? " · due" : prayed.has(k) ? " · prayed" : ""}${when}</span><span class="hz-count"><b>${n}</b>/8</span>`;
    root.classList.toggle("is-live", live);
    centre.setAttribute("aria-label", `${k}${isDue ? ", due now" : ""}. ${n} of 8 Hours prayed today.`);
    if (!reduced.matches) { centre.classList.remove("swap"); void centre.offsetWidth; centre.classList.add("swap"); }
  }

  function setTarget(a) { target = theta + wrap(a - theta); }
  // choosing an Hour by hand holds it; after two quiet minutes the clock returns to the present
  function choose(k) {
    selected = k; mode = "idle"; setTarget(angleOfKey(k)); hover(null);
    if (live) { live = false; onLive?.(false); }
    clearTimeout(stickyTimer);
    if (isToday) stickyTimer = setTimeout(() => api.setLive(true), 120000);
    paintCentre(); kick(); onHover?.(k, true);
  }

  // —— the sky ——
  function frame(now, force) {
    const dt = Math.min(0.05, (now - (last || now)) / 1000); last = now;
    // critically damped spring toward the target: no overshoot, interruptible
    const w = mode === "drag" ? 22 : mode === "mouse" ? 11 : 7.5;
    if (reduced.matches) { theta = target; vel = 0; } else {
      const x = theta - target;
      vel += (-2 * w * vel - w * w * x) * dt;
      theta += vel * dt;
      if (Math.abs(x) < 1e-4 && Math.abs(vel) < 1e-4) { theta = target; vel = 0; }
    }
    if (mode === "mouse" && now - lastMove > 2600) { mode = "idle"; setTarget(live ? nowAngle() : angleOfKey(selected)); hover(null); }
    if (live && mode === "idle") setTarget(nowAngle());   // the clock keeps time
    const fading = tweenPalette(now);
    place();
    drawSky(now / 1000);
    const moving = fading || Math.abs(vel) > 1e-4 || Math.abs(theta - target) > 1e-4;
    raf = 0;
    if (running && moving) raf = requestAnimationFrame(frame);
    else if (running && !reduced.matches) idle = setTimeout(() => { idle = 0; raf = requestAnimationFrame(frame); }, 48); // twinkle at ~20 fps

    if (force) drawn = true;
  }

  function drawSky(sec) {
    if (!pal || !G) return;
    const S = face.width, c = S / 2, r = S / 2, dpr = G.dpr;
    const t = timeOf(theta);
    const day = smooth(4.6, 7.2, t) * (1 - smooth(16.8, 19.6, t));
    const twi = Math.max(bell(t, 5.6, 0.9), bell(t, 18.6, 0.9));
    const night = 1 - day;
    // zenith and horizon colours
    const zen = mix(mix(pal.n0, pal.n1, 0.35), mix(pal.d1, pal.main, 0.3), day);
    let hor = mix(mix(pal.n1, pal.sig, 0.38), pal.d0, day);
    hor = mix(hor, pal.warm, twi * 0.62);
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, S, S);
    ctx.save();
    ctx.beginPath(); ctx.arc(c, c, r, 0, TAU); ctx.clip();
    const lg = ctx.createLinearGradient(0, 0, 0, S);
    lg.addColorStop(0, rgba(zen)); lg.addColorStop(0.62, rgba(mix(zen, hor, 0.55))); lg.addColorStop(1, rgba(hor));
    ctx.fillStyle = lg; ctx.fillRect(0, 0, S, S);
    // the luminary rides with the selector
    const la = theta, lr = r * 0.76;   // outside the words in the centre
    const lx = c + lr * Math.sin(la), ly = c - lr * Math.cos(la);
    const sunUp = day > 0.02 || twi > 0.3;
    const glowCol = sunUp ? mix(pal.warm, [255, 248, 230], day) : mix(pal.acc, pal.ink, 0.5);
    const glow = ctx.createRadialGradient(lx, ly, 0, lx, ly, r * (sunUp ? 0.9 : 0.55));
    glow.addColorStop(0, rgba(glowCol, sunUp ? 0.55 * Math.max(day, twi) : 0.16));
    glow.addColorStop(1, rgba(glowCol, 0));
    ctx.fillStyle = glow; ctx.fillRect(0, 0, S, S);
    // stars and asterisms wheel about a pole above the centre
    const rot = -(t / 24) * TAU;
    const px = c, py = c - r * 0.18;
    const starA = night ** 1.6;
    if (starA > 0.01) {
      for (const s of STARS) {
        const a = s.a + rot, rr = s.r * r * 1.15;
        const x = px + rr * Math.cos(a), y = py + rr * Math.sin(a);
        const tw = reduced.matches ? 1 : 0.65 + 0.35 * Math.sin(sec * s.sp + s.tw);
        ctx.fillStyle = rgba(pal.ink, starA * tw * (0.35 + 0.5 * (s.s / 1.75)));
        ctx.beginPath(); ctx.arc(x, y, s.s * dpr * 0.7, 0, TAU); ctx.fill();
      }
      for (const A of ASTERISMS) {
        const vis = starA * Math.max(bell(hdist(t, A.at), 0, 2.4), 0.12);
        if (vis < 0.03) continue;
        const a = A.a + rot, ar = A.r * r;
        const cx = px + ar * Math.cos(a), cy = py + ar * Math.sin(a), sc = r * 0.16;
        const ca = Math.cos(a + Math.PI / 2), sa = Math.sin(a + Math.PI / 2);
        const P = A.pts.map(([u, v]) => [cx + (u * ca - v * sa) * sc, cy + (u * sa + v * ca) * sc]);
        ctx.strokeStyle = rgba(pal.acc, vis * 0.42); ctx.lineWidth = 1 * dpr;
        ctx.beginPath();
        for (const [i, j] of A.lines) { ctx.moveTo(...P[i]); ctx.lineTo(...P[j]); }
        ctx.stroke();
        for (const [x, y] of P) {
          ctx.fillStyle = rgba(mix(pal.ink, pal.acc, 0.3), Math.min(1, vis * 1.1));
          ctx.beginPath(); ctx.arc(x, y, 1.7 * dpr, 0, TAU); ctx.fill();
        }
      }
    }
    // the sun, or the moon
    if (sunUp) {
      ctx.fillStyle = rgba(mix(pal.warm, [255, 250, 238], day * 0.8), 0.95);
      ctx.beginPath(); ctx.arc(lx, ly, 9 * dpr, 0, TAU); ctx.fill();
    } else {
      ctx.fillStyle = rgba(pal.ink, 0.92);
      ctx.beginPath(); ctx.arc(lx, ly, 8 * dpr, 0, TAU); ctx.fill();
      ctx.globalCompositeOperation = "destination-out";
      ctx.beginPath(); ctx.arc(lx + 3.6 * dpr, ly - 2.2 * dpr, 7 * dpr, 0, TAU); ctx.fill();
      ctx.globalCompositeOperation = "source-over";
    }
    // a quiet scrim behind the centre words
    const scr = ctx.createRadialGradient(c, c, 0, c, c, r * 0.5);
    const scrim = day > 0.5 ? [255, 255, 255] : mix(pal.n0, [0, 0, 0], 0.3);
    scr.addColorStop(0, rgba(scrim, day > 0.5 ? 0.3 : 0.5)); scr.addColorStop(1, rgba(scrim, 0));
    ctx.fillStyle = scr; ctx.fillRect(0, 0, S, S);
    ctx.restore();
    // words on the dial take the ink that reads against this sky
    const bg = mix(zen, hor, 0.45);
    root.style.setProperty("--hz-ink", lum(bg) > 0.32 ? "#17140f" : "#f6f1e6");
    root.style.setProperty("--hz-ink2", lum(bg) > 0.32 ? "rgba(23,20,15,.72)" : "rgba(246,241,230,.74)");
    root.dataset.sky = day > 0.55 ? "day" : twi > 0.45 ? "twilight" : "night";
  }

  function kick() {
    if (!running || raf) return;
    if (idle) { clearTimeout(idle); idle = 0; }
    last = 0; raf = requestAnimationFrame(frame);
  }

  // —— input ——
  function angleFrom(e) {
    const b = root.getBoundingClientRect();
    return Math.atan2(e.clientX - (b.left + b.width / 2), -(e.clientY - (b.top + b.height / 2)));
  }
  function lean(a) {
    // lean gently into the nearest Hour: within a third of a slot the target is pulled toward it
    const k = nearest(a), sa = angleOfKey(k), d = wrap(a - sa);
    const pull = 1 - smooth(0, SLOT * 0.42, Math.abs(d));
    return { k, a: sa + d * (1 - 0.72 * pull) };
  }
  addEventListener("pointermove", (e) => {
    if (!running || e.pointerType !== "mouse" || drag) return;
    const { k, a } = lean(angleFrom(e));
    mode = "mouse"; lastMove = performance.now();
    setTarget(a); hover(k); kick();
  }, { passive: true });
  root.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse") return;
    drag = { id: e.pointerId, x: e.clientX, y: e.clientY, moved: false };
  });
  root.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    if (!drag.moved && Math.hypot(e.clientX - drag.x, e.clientY - drag.y) < 8) return;
    if (!drag.moved) { try { root.setPointerCapture(e.pointerId); } catch { /* released */ } }
    drag.moved = true; mode = "drag";
    const { k, a } = lean(angleFrom(e));
    setTarget(a); hover(k); kick();
  });
  const endDrag = (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    const moved = drag.moved; drag = null;
    if (!moved) return; // a tap: the station's own click opens it
    root.dataset.justDragged = "1"; setTimeout(() => delete root.dataset.justDragged, 60);
    const k = nearest(target);
    choose(k);
  };
  root.addEventListener("pointerup", endDrag);
  root.addEventListener("pointercancel", endDrag);
  root.addEventListener("click", (e) => {
    // with a mouse, a click anywhere on the dial opens the Hour the selector is on
    if (e.target.closest(".hz-st") || root.dataset.justDragged) return;
    if (matchMedia("(pointer: fine)").matches && hovered) onOpen(hovered);
  });

  new ResizeObserver(() => layout()).observe(root);

  const api = {
    setDay({ prayedSet, dueKey, today, scheme }) {
      prayed = prayedSet; due = dueKey; isToday = today;
      if (!today && live) { live = false; onLive?.(false); }
      if (live && dueKey && selected !== dueKey) { selected = dueKey; onHover?.(dueKey, true); }
      if (scheme) { root.dataset.scheme = scheme; readPalette(); }
      stEls.forEach((b) => {
        const k = b.dataset.h, pr = prayed.has(k), du = today && k === due;
        b.classList.toggle("prayed", pr); b.classList.toggle("due", du && !pr);
        b.setAttribute("aria-label", `${k}, ${byKey[k].la}${pr ? ", prayed" : ""}${du ? ", due now" : ""}`);
      });
      if (G) drawRing(), place();
      paintCentre(); kick();
    },
    select(k, { instant = false } = {}) {
      selected = k; if (live) { live = false; onLive?.(false); } setTarget(angleOfKey(k));
      if (instant) { theta = target; vel = 0; }
      paintCentre(); kick();
    },
    selected: () => selected,
    // keep the present time: the lens and the sun move with the clock, the due Hour is offered
    setLive(on) {
      clearTimeout(stickyTimer);
      live = !!on && isToday;
      if (live) { if (due) selected = due; mode = "idle"; hover(null); setTarget(nowAngle()); }
      paintCentre(); kick(); onLive?.(live); onHover?.(selected, true);
    },
    isLive: () => live,
    // the opening: the selector sweeps from noon to the present time, or to the Hour chosen
    reveal(k) {
      theta = 0; vel = 0; selected = k; setTarget(live ? nowAngle() : angleOfKey(k));
      if (reduced.matches) theta = target;
      paintCentre(); kick();
    },
    start() { running = true; readPalette(); if (!G) layout(); kick(); },
    stop() { running = false; if (raf) cancelAnimationFrame(raf); if (idle) clearTimeout(idle); raf = 0; idle = 0; },
    refresh() { readPalette(); if (G) { drawRing(); place(); } kick(); },
  };
  return api;
}
