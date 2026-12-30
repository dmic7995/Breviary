// horarium.js — the clock of the Hours.
//
// A full dial with the eight Hours evenly round it: Sext at the top (noon), Vespers
// at the right horizon (sunset), Matins at the foot (midnight), Prime at the left
// horizon (sunrise). The selector's angle maps to the time each Hour is typically
// prayed, so the dial is a sky: as the selector moves the sun or moon rides with it,
// daylight comes and goes, and the stars and constellations wheel about the pole.
// The selector follows a mouse anywhere on the page and a finger on the dial, on a
// critically damped spring, and leans gently into the Hour it nears.

import { createCloud } from "./cloud.js?v=91dd958bf6";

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

// —— the hand ——
// A baroque hand in gilt: a pierced cathedral body, a lozenge and a pair of C-scrolls, a fleur-spade
// tip and a ringed counterweight, with the sun or the moon at its boss. It keeps the present time.
// As an Hour comes due the spade swells, outline point by outline point, into a bubble around that
// Hour's station, and as the time moves on it gathers itself back into the spade and travels on.
const SPADE = "M0 -1.3C.18 -.95 .72 -.58 .67 -.06C.63 .34 .32 .5 .19 .55C.1 .6 .08 .76 .07 1L-.07 1C-.08 .76 -.1 .6 -.19 .55C-.32 .5 -.63 .34 -.67 -.06C-.72 -.58 -.18 -.95 0 -1.3Z";
const NPTS = 128;
let spadePts = null;
function sampleSpade() {
  if (spadePts) return spadePts;
  const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
  p.setAttribute("d", SPADE);
  const L = p.getTotalLength();
  spadePts = Array.from({ length: NPTS }, (_, i) => { const q = p.getPointAtLength((i / NPTS) * L); return [q.x, q.y]; });
  return spadePts;
}
// a smooth closed curve through the points (Catmull-Rom as cubic Béziers)
function closedCurve(P) {
  const n = P.length, f = (v) => v.toFixed(2);
  let d = `M${f(P[0][0])} ${f(P[0][1])}`;
  for (let i = 0; i < n; i++) {
    const p0 = P[(i - 1 + n) % n], p1 = P[i], p2 = P[(i + 1) % n], p3 = P[(i + 2) % n];
    d += `C${f(p1[0] + (p2[0] - p0[0]) / 6)} ${f(p1[1] + (p2[1] - p0[1]) / 6)} ${f(p2[0] - (p3[0] - p1[0]) / 6)} ${f(p2[1] - (p3[1] - p1[1]) / 6)} ${f(p2[0])} ${f(p2[1])}`;
  }
  return d + "Z";
}

export function createHorarium({ root, hours, onOpen, onHover, onLive, reduced }) {
  const face = root.querySelector(".hz-sky");
  const svg = root.querySelector(".hz-ring");
  const stationsEl = root.querySelector(".hz-stations");
  const lens = root.querySelector(".hz-lens");
  const centre = root.querySelector(".hz-centre");
  // layers added in later versions are made here if the page (perhaps an older cached copy) lacks them
  const ensure = (sel, html, after) => root.querySelector(sel) || (root.querySelector(after).insertAdjacentHTML("afterend", html), root.querySelector(sel));
  const handSvg = ensure(".hz-hand", '<svg class="hz-hand" aria-hidden="true" focusable="false"></svg>', ".hz-ring");
  let H = null;                 // the hand's parts
  let handKey = "";             // last drawn state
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
  const STARS = Array.from({ length: 300 }, () => ({ r: Math.sqrt(rnd()) * 0.98, a: rnd() * TAU, s: 0.35 + rnd() ** 2.4 * 1.4, tw: rnd() * TAU, sp: 0.6 + rnd() * 1.6 }));

  // —— the point cloud (cloud.js: 24,000 points on the GPU) ——
  // Each Hour has its own figure: by night its stars and constellations, by day the emblem of the
  // day's saint or feast. Changing the Hour, the points fly between figures in a wave from the
  // chosen Hour, dimming in flight (ui-motion-catalog S11; choreograph: the cloud leads).
  const cloudCanvas = ensure(".hz-cloud", '<canvas class="hz-cloud" aria-hidden="true"></canvas>', ".hz-sky");
  const cloud = createCloud({ canvas: cloudCanvas, asterisms: ASTERISMS, reduced });
  root.classList.toggle("cloud-gpu", cloud.gpu);
  let cloudKey = null, cloudPending = false;
  let emblem = ["cross"], emblemKey = "cross";   // the day's emblem(s), for the daylight cloud
  const dayOf = (t) => smooth(4.6, 7.2, t) * (1 - smooth(16.8, 19.6, t));
  const POLE_Y = -0.18;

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
    cloudCanvas.width = cloudCanvas.height = face.width;
    cloudCanvas.style.width = cloudCanvas.style.height = `${Rk * 2}px`;
    cloudCanvas.style.left = cloudCanvas.style.top = `${R - Rk}px`;
    stEls.forEach((b) => {
      const a = angleOfKey(b.dataset.h);
      b.style.setProperty("--x", `${(R + Rs * Math.sin(a)).toFixed(1)}px`);
      b.style.setProperty("--y", `${(R - Rs * Math.cos(a)).toFixed(1)}px`);
      // labels sit toward the centre, out of the selector's way
      b.style.setProperty("--lx", `${(-Math.sin(a) * 38).toFixed(1)}px`);
      b.style.setProperty("--ly", `${(Math.cos(a) * 38).toFixed(1)}px`);
    });
    drawRing();
    buildHand();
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
    for (let k = 0; k < 96; k++) {
      const a = k * TAU / 96, major = k % 12 === 0, med = k % 3 === 0;
      const r0 = R - (major ? 31 : med ? 27.5 : 25.8), r1 = R - 24;
      ticks += `<line class="hz-tick${major ? " maj" : med ? "" : " sub"}" x1="${(R + r0 * Math.sin(a)).toFixed(1)}" y1="${(R - r0 * Math.cos(a)).toFixed(1)}" x2="${(R + r1 * Math.sin(a)).toFixed(1)}" y2="${(R - r1 * Math.cos(a)).toFixed(1)}"/>`;
    }
    svg.innerHTML = `
      <circle class="hz-frame" cx="${R}" cy="${R}" r="${R - 2}"/><circle class="hz-frame hz-frame-in" cx="${R}" cy="${R}" r="${R - 6.5}"/>
      ${segs}
      <circle class="hz-rim" cx="${R}" cy="${R}" r="${G.Rk}"/>
      ${ticks}
`;
  }

// True synodic moon phase (0 = new, 0.5 = full, 1 = new) for horological moonphase complication
function lunarPhase(date = new Date()) {
  const SYNODIC = 29.530588853;
  const ref = Date.UTC(2000, 0, 6, 18, 14, 0);
  const days = (date.getTime() - ref) / 86400000;
  return (((days / SYNODIC) % 1) + 1) % 1;
}
function nowH() { const d = new Date(); return d.getHours() + d.getMinutes() / 60 + d.getSeconds() / 3600 + d.getMilliseconds() / 3600000; }

  // —— the hand ——
  function buildHand() {
    const { R, W, Rs } = G;
    const disc = stEls[0].querySelector(".hz-disc").offsetWidth || 40;
    const dr = disc / 2;
    const s = Math.max(9, R * 0.052);               // the spade's scale
    const rb = Math.max(10, R * 0.068);             // the boss
    const rt = Rs - dr - s * 1.3 - 5;               // spade centre, its point just short of the station
    const span = rt - rb;
    const w0 = Math.max(1.6, R * 0.0105), w1 = Math.max(1.1, R * 0.006);
    const y = (f) => -(rb + span * f);
    // shaft: a tapering body in two lengths, joined at the lozenge and the scrolls
    const shaft = (f0, f1, a, b) => `M${-a} ${y(f0)}L${-b} ${y(f1)}L${b} ${y(f1)}L${a} ${y(f0)}Z`;
    const lz = { c: y(0.36), w: Math.max(5, R * 0.036), h: Math.max(11, R * 0.085) };
    const lozenge = `M0 ${lz.c - lz.h}L${lz.w} ${lz.c}L0 ${lz.c + lz.h}L${-lz.w} ${lz.c}Z M0 ${lz.c - lz.h * 0.52}L${-lz.w * 0.45} ${lz.c}L0 ${lz.c + lz.h * 0.52}L${lz.w * 0.45} ${lz.c}Z`;
    const sc = { c: y(0.66), r: Math.max(4, R * 0.026) };
    const scroll = (m) => `M0 ${sc.c + sc.r * 1.6}C${m * sc.r * 2.2} ${sc.c + sc.r * 1.2} ${m * sc.r * 2.4} ${sc.c - sc.r * 0.9} ${m * sc.r * 1.1} ${sc.c - sc.r * 1.1}C${m * sc.r * 0.3} ${sc.c - sc.r * 1.2} ${m * sc.r * 0.25} ${sc.c - sc.r * 0.2} ${m * sc.r * 0.9} ${sc.c - sc.r * 0.25}`;
    const tail = { len: R * 0.2, ring: Math.max(4.5, R * 0.034) };
    const tailPath = `M${-w0 * 1.1} ${rb * 0.9}L${-w1} ${rb + tail.len - tail.ring * 2}L${w1} ${rb + tail.len - tail.ring * 2}L${w0 * 1.1} ${rb * 0.9}Z`;
    const ringC = rb + tail.len - tail.ring;
    const fin = `M0 ${ringC + tail.ring}C${tail.ring * 0.7} ${ringC + tail.ring * 1.8} ${tail.ring * 0.25} ${ringC + tail.ring * 2.7} 0 ${ringC + tail.ring * 3}C${-tail.ring * 0.25} ${ringC + tail.ring * 2.7} ${-tail.ring * 0.7} ${ringC + tail.ring * 1.8} 0 ${ringC + tail.ring}Z`;
    const bead = y(1) + s * 1.05;
    // the sun: a disc in a ring of straight and flaming rays; the moon: an engraved crescent
    let rays = "";
    for (let k = 0; k < 16; k++) {
      const a = (k / 16) * TAU, long = k % 2 === 0, r0 = rb * 1.02, r1 = rb * (long ? 1.62 : 1.38), hw = long ? 0.11 : 0.08;
      const p = (r, d) => `${(r * Math.sin(a + d)).toFixed(2)} ${(-r * Math.cos(a + d)).toFixed(2)}`;
      rays += long ? `M${p(r0, -hw)}L${p(r1, 0)}L${p(r0, hw)}Z` : `M${p(r0, -hw)}Q${p(r1 * 0.9, hw * 1.6)} ${p(r1, 0)}Q${p(r1 * 0.9, -hw * 1.6)} ${p(r0, hw)}Z`;
    }
    const m = rb * 0.98;
    handSvg.setAttribute("viewBox", `0 0 ${W} ${W}`);
    handSvg.innerHTML = `
      <defs>
        <linearGradient id="hh-gilt" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0" style="stop-color:var(--hh-g0)"/><stop offset=".45" style="stop-color:var(--hh-g1)"/><stop offset="1" style="stop-color:var(--hh-g2)"/>
        </linearGradient>
        <radialGradient id="hh-bub" cx=".38" cy=".32" r=".75">
          <stop offset="0" style="stop-color:var(--hh-g0);stop-opacity:.55"/><stop offset=".6" style="stop-color:var(--hh-g1);stop-opacity:.16"/><stop offset="1" style="stop-color:var(--hh-g2);stop-opacity:.08"/>
        </radialGradient>
        <filter id="hh-sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow class="hh-sh-fe" dx="0" dy="${(R * 0.006).toFixed(2)}" stdDeviation="${(R * 0.007).toFixed(2)}" flood-color="#000" flood-opacity=".36"/></filter>
      </defs>
      <g class="hh-sec" opacity="0">
        <line x1="0" y1="${(rb * 1.9).toFixed(1)}" x2="0" y2="${(-G.Rk * 0.88).toFixed(1)}" stroke="var(--hh-g1)" stroke-width="${Math.max(0.8, R * 0.0038).toFixed(2)}" stroke-linecap="round"/>
        <circle cx="0" cy="${(rb * 1.9).toFixed(1)}" r="${Math.max(1.8, R * 0.009).toFixed(2)}" fill="var(--hh-g1)"/>
      </g>
      <g class="hh-body" filter="url(#hh-sh)">
        <g class="hh-rot">
          <path class="hh-g" d="${tailPath}"/>
          <circle class="hh-ring" cx="0" cy="${ringC}" r="${tail.ring}" stroke-width="${Math.max(1.4, R * 0.009)}"/>
          <path class="hh-g" d="${fin}"/>
          <path class="hh-g" d="${shaft(0, 0.3, w0, w0 * 0.82)}"/>
          <path class="hh-g" fill-rule="evenodd" d="${lozenge}"/>
          <path class="hh-g" d="${shaft(0.42, 0.62, w0 * 0.82, w1 * 1.15)}"/>
          <path class="hh-scr" d="${scroll(1)} ${scroll(-1)}" stroke-width="${Math.max(1.3, R * 0.0075)}"/>
          <path class="hh-g hh-neck" d="${shaft(0.7, 1, w1 * 1.15, w1)}"/>
          <circle class="hh-g hh-bead" cx="0" cy="${bead}" r="${Math.max(2, R * 0.012)}"/>
        </g>
        <path class="hh-tip"/>
        <path class="hh-tip hh-bubble"/>
        <path class="hh-pierce"/>
      </g>
      <g class="hh-boss">
        <g class="hh-sun"><path class="hh-rays" d="${rays}"/><circle class="hh-g" r="${rb}"/><circle class="hh-face" r="${rb * 0.7}"/><circle class="hh-g" r="${rb * 0.2}"/></g>
        <g class="hh-moon"><mask id="hh-mk"><circle r="${m * 1.05}" fill="#fff"/><circle cx="${m * 0.46}" cy="${-m * 0.2}" r="${m * 0.84}" fill="#000"/></mask><circle class="hh-g hh-luna" r="${m}" mask="url(#hh-mk)"/><circle class="hh-crater" cx="${-m * 0.5}" cy="${m * 0.05}" r="${m * 0.1}"/><circle class="hh-crater" cx="${-m * 0.35}" cy="${m * 0.42}" r="${m * 0.07}"/></g>
        <circle class="hh-pin" r="${Math.max(1.6, rb * 0.12)}"/>
      </g>`;
    H = { R, Rs, rt, s, dr, rot: handSvg.querySelector(".hh-rot"), tip: handSvg.querySelector(".hh-tip"), bub: handSvg.querySelector(".hh-bubble"), pierce: handSvg.querySelector(".hh-pierce"),
          neck: handSvg.querySelector(".hh-neck"), bead: handSvg.querySelector(".hh-bead"), boss: handSvg.querySelector(".hh-boss"),
          body: handSvg.querySelector(".hh-body"), sun: handSvg.querySelector(".hh-sun"), moon: handSvg.querySelector(".hh-moon"),
          secHand: handSvg.querySelector(".hh-sec"), shFe: handSvg.querySelector(".hh-sh-fe"), gilt: handSvg.querySelector("#hh-gilt") };
    H.boss.setAttribute("transform", `translate(${R} ${R})`);
    handKey = "";
    drawHand(performance.now() / 1000);
  }

  // how fully the tip has become a bubble: whole within five minutes of an Hour, gone by twenty-five
  function bloomAt(h) {
    let best = 0, at = null;
    for (const L of LAYOUT) {
      const d = hdist(h, L.t % 24);
      const b = 1 - smooth(5 / 60, 25 / 60, d);
      if (b > best) { best = b; at = L.key; }
    }
    return { b: best, at };
  }
  function drawHand(sec) {
    if (!H || !G) return;
    const h = nowH();
    const daytime = isToday ? h >= 6 && h < 18 : (() => { const t = timeOf(theta); return t >= 6 && t < 18; })();
    H.sun.style.display = daytime ? "" : "none";
    H.moon.style.display = daytime ? "none" : "";
    H.body.style.display = isToday ? "" : "none";
    root.classList.toggle("has-hand", isToday);
    if (!isToday) return;
    const a = angleOfTime(h);
    // Live 4 Hz (28,800 vph) mechanical chronometer sweep-second needle + dynamic luminary shadow
    if (H.secHand) {
      if (live && isToday && !reduced.matches) {
        const dNow = new Date();
        const sQuant = Math.floor((dNow.getSeconds() + dNow.getMilliseconds() / 1000) * 4) / 4; // 4 Hz beat
        const sDeg = (sQuant / 60) * 360;
        H.secHand.setAttribute("transform", `translate(${H.R} ${H.R}) rotate(${sDeg.toFixed(2)})`);
        H.secHand.setAttribute("opacity", "0.52");
      } else {
        H.secHand.setAttribute("opacity", "0");
      }
    }
    if (H.shFe) {
      const shDist = H.R * 0.011;
      H.shFe.setAttribute("dx", (-Math.sin(theta) * shDist).toFixed(2));
      H.shFe.setAttribute("dy", (Math.cos(theta) * shDist + H.R * 0.004).toFixed(2));
    }
    if (H.gilt) {
      const gx = 0.5 + 0.45 * Math.sin(theta - a);
      const gy = 0.5 - 0.45 * Math.cos(theta - a);
      H.gilt.setAttribute("x1", gx.toFixed(2)); H.gilt.setAttribute("y1", gy.toFixed(2));
      H.gilt.setAttribute("x2", (1 - gx).toFixed(2)); H.gilt.setAttribute("y2", (1 - gy).toFixed(2));
    }
    const { b: raw, at } = bloomAt(h);
    const b = raw * raw * (3 - 2 * raw);
    const breathe = b > 0.9 && !reduced.matches ? 1 + 0.03 * Math.sin(sec * 1.6) : 1;
    const key = `${a.toFixed(4)}|${b.toFixed(3)}|${breathe.toFixed(3)}`;
    if (key === handKey) return;
    handKey = key;
    const { R, rt, s, dr, Rs } = H;
    const deg = (a * 180) / Math.PI;
    H.rot.setAttribute("transform", `translate(${R} ${R}) rotate(${deg.toFixed(3)})`);
    // the spade, in the dial's coordinates
    const ca = Math.cos(a), sa = Math.sin(a);
    const toDial = (x, yy) => [R + x * ca - yy * sa, R + x * sa + yy * ca];
    const spade = sampleSpade().map(([x, yy]) => toDial(x * s, -rt + yy * s));
    // the bubble round the station, sampled from its top, clockwise like the spade
    const sa2 = at ? LAYOUT.findIndex((L) => L.key === at) * SLOT : a;
    const cx = R + Rs * Math.sin(sa2), cy = R - Rs * Math.cos(sa2);
    const br = (dr + Math.max(7, R * 0.03)) * breathe;
    const start = Math.atan2(spade[0][0] - cx, -(spade[0][1] - cy));
    const P = spade.map((p, i) => {
      if (b <= 0) return p;
      const t = start + (i / NPTS) * TAU;
      const q = [cx + br * Math.sin(t), cy - br * Math.cos(t)];
      return [p[0] + (q[0] - p[0]) * b, p[1] + (q[1] - p[1]) * b];
    });
    // the gilt of the spade gives way to the glass of the bubble as it swells
    const d = closedCurve(P);
    H.tip.setAttribute("d", d); H.bub.setAttribute("d", d);
    H.tip.style.opacity = String(1 - smooth(0.35, 0.85, b));
    H.bub.style.opacity = String(smooth(0.15, 0.7, b));
    // while it is a spade, a pierced lozenge; it fades as the spade becomes a bubble
    const ps = 1 - b;
    H.pierce.setAttribute("d", ps > 0.05
      ? `M${toDial(0, -rt - s * 0.34).join(" ")}L${toDial(s * 0.19, -rt + s * 0.04).join(" ")}L${toDial(0, -rt + s * 0.36).join(" ")}L${toDial(-s * 0.19, -rt + s * 0.04).join(" ")}Z` : "");
    H.pierce.style.opacity = String(ps);
    // the neck and bead draw back a little while the tip is away
    H.neck.style.opacity = H.bead.style.opacity = String(1 - b * 0.55);
  }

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
    centre.innerHTML = `<span class="hz-top"><span class="hz-la" lang="la">${h.la}</span></span><span class="hz-bot"><span class="hz-en">${k}${isDue ? " · due" : prayed.has(k) ? " · prayed" : ""}${when}</span><span class="hz-count"><b>${n}</b>/8</span></span>`;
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
    const flying = cloud.busy(now);
    place();
    drawSky(now / 1000);
    drawHand(now / 1000);
    const moving = fading || flying || Math.abs(vel) > 1e-4 || Math.abs(theta - target) > 1e-4;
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
    // Subtle engine-turned guilloché sunburst sheen rotating with light angle
    ctx.save();
    ctx.translate(c, c);
    ctx.rotate(theta * 0.35);
    const sheenCol = day > 0.5 ? [255, 250, 236] : mix(pal.acc, [255, 245, 220], 0.4);
    for (let k = 0; k < 2; k++) {
      ctx.rotate(Math.PI);
      const sg = ctx.createLinearGradient(0, -r, 0, r * 0.2);
      sg.addColorStop(0, rgba(sheenCol, day > 0.5 ? 0.075 : 0.045));
      sg.addColorStop(0.5, rgba(sheenCol, 0));
      ctx.fillStyle = sg;
      ctx.beginPath(); ctx.moveTo(0, 0); ctx.arc(0, 0, r, -Math.PI * 0.62, -Math.PI * 0.38); ctx.closePath(); ctx.fill();
    }
    ctx.restore();
    // the luminary rides with the selector: true solar disc or synodic lunar phase disc
    const la = theta, lr = r * 0.76;   // outside the words in the centre
    const lx = c + lr * Math.sin(la), ly = c - lr * Math.cos(la);
    const sunUp = day > 0.02 || twi > 0.3;
    const glowCol = sunUp ? mix(pal.warm, [255, 248, 230], day) : mix(pal.acc, pal.ink, 0.5);
    const glow = ctx.createRadialGradient(lx, ly, 0, lx, ly, r * (sunUp ? 0.92 : 0.58));
    glow.addColorStop(0, rgba(glowCol, sunUp ? 0.58 * Math.max(day, twi) : 0.18));
    glow.addColorStop(0.42, rgba(glowCol, sunUp ? 0.18 * Math.max(day, twi) : 0.06));
    glow.addColorStop(1, rgba(glowCol, 0));
    ctx.fillStyle = glow; ctx.fillRect(0, 0, S, S);
    if (sunUp) {
      // Soft limb-darkened solar disc
      const sr = r * (0.048 + 0.014 * twi);
      const sg2 = ctx.createRadialGradient(lx, ly, 0, lx, ly, sr);
      sg2.addColorStop(0, rgba([255, 253, 242], 0.85 * Math.max(day, twi)));
      sg2.addColorStop(0.7, rgba(mix(pal.warm, [255, 236, 185], day), 0.55 * Math.max(day, twi)));
      sg2.addColorStop(1, rgba(pal.warm, 0));
      ctx.fillStyle = sg2; ctx.beginPath(); ctx.arc(lx, ly, sr, 0, TAU); ctx.fill();
    } else if (night > 0.25) {
      // Real horological moonphase complication (synodic lunar disc)
      const mr = r * 0.042, ph = lunarPhase();
      ctx.save(); ctx.translate(lx, ly);
      ctx.beginPath(); ctx.arc(0, 0, mr, 0, TAU); ctx.clip();
      ctx.fillStyle = rgba(mix(pal.n0, [10, 14, 24], 0.5), 0.65 * night); ctx.fillRect(-mr, -mr, mr * 2, mr * 2);
      const illum = Math.cos(ph * TAU); // +1 new, -1 full
      ctx.fillStyle = rgba([245, 240, 224], 0.82 * night);
      ctx.beginPath();
      const waxing = ph < 0.5;
      ctx.arc(0, 0, mr, waxing ? -Math.PI / 2 : Math.PI / 2, waxing ? Math.PI / 2 : -Math.PI / 2, false);
      ctx.ellipse(0, 0, Math.abs(illum) * mr, mr, 0, waxing ? Math.PI / 2 : -Math.PI / 2, waxing ? -Math.PI / 2 : Math.PI / 2, (waxing ? illum > 0 : illum < 0));
      ctx.closePath(); ctx.fill();
      ctx.restore();
    }
    // a quiet scrim behind the centre words
    const scr = ctx.createRadialGradient(c, c, 0, c, c, r * 0.5);
    const scrim = day > 0.5 ? [255, 255, 255] : mix(pal.n0, [0, 0, 0], 0.3);
    scr.addColorStop(0, rgba(scrim, day > 0.5 ? 0.3 : 0.5)); scr.addColorStop(1, rgba(scrim, 0));
    ctx.fillStyle = scr; ctx.fillRect(0, 0, S, S);
    // the point cloud: re-aimed when the Hour or the day's emblem changes
    const key = hovered || selected;
    const skyRot = -(t / 24) * TAU, nowMs = performance.now();
    if ((key !== cloudKey || emblem.join("+") !== emblemKey) && !cloudPending) {
      // the first figure forms just after the page appears, never inside its first frame
      const aim = () => {
        cloudPending = false;
        const k2 = hovered || selected, th = LAYOUT.find((L) => L.key === k2).t % 24;
        cloud.retarget({ t: th, phi: angleOfKey(k2), night: 1 - dayOf(th), emblem, lightSky: dayOf(th) > 0.5, skyRot: -(timeOf(theta) / 24) * TAU,
          instant: reduced.matches, now: performance.now() });
        cloudKey = k2; emblemKey = emblem.join("+"); kick();
      };
      if (cloudKey === null) { cloudPending = true; (window.requestIdleCallback || ((f) => setTimeout(f, 120)))(aim, { timeout: 350 }); }
      else aim();
    }
    // constellation lines, between their nodes while those are stars
    const NP = cloud.nodePositions(nowMs, skyRot);
    let base = 0;
    ctx.lineWidth = 1 * dpr;
    for (const A of ASTERISMS) {
      const vis = Math.max(bell(hdist(t, A.at), 0, 2.4), 0.12) * night ** 1.6;
      if (vis > 0.03) for (const [i, j] of A.lines) {
        const p = NP[base + i], q = NP[base + j], st = Math.min(p.c, q.c);
        if (st < 0.5) continue;
        const dim = Math.min(1 - 0.5 * Math.sin(Math.PI * p.prog), 1 - 0.5 * Math.sin(Math.PI * q.prog));
        ctx.strokeStyle = rgba(pal.acc, vis * 0.5 * (st - 0.5) * 2 * dim);
        ctx.beginPath(); ctx.moveTo(c + p.x * r, c + p.y * r); ctx.lineTo(c + q.x * r, c + q.y * r); ctx.stroke();
      }
      base += A.pts.length;
    }
    const lightSky = day > 0.5;
    const starCol = pal.ink.map((v) => v / 255), nodeCol = mix(pal.ink, pal.acc, 0.3).map((v) => v / 255);
    const px = dpr * Math.min(1.8, Math.max(0.75, G.R / 260));
    // Live light direction from the moving sun/moon for sculptural 3D relief shading on the pointcloud emblem
    const lightDir = [Math.sin(theta) * 0.64, Math.cos(theta) * 0.64, 0.76];
    if (!cloud.gpu) cloud.drawFallback(ctx, c, r, { now: nowMs, skyRot, dpr: px, starCol, nodeCol, additive: !lightSky, lightDir });
    else cloud.draw({ now: nowMs, skyRot, px, starCol, nodeCol, additive: !lightSky, lightDir });
    // Domed sapphire crystal specular crescent + recessed chapter-ring inner shadow
    const dome = ctx.createRadialGradient(c - r * 0.34, c - r * 0.36, r * 0.04, c, c, r);
    dome.addColorStop(0, `rgba(255,255,255,${day > 0.5 ? 0.14 : 0.06})`);
    dome.addColorStop(0.38, "rgba(255,255,255,0)");
    dome.addColorStop(0.86, "rgba(0,0,0,0)");
    dome.addColorStop(1, `rgba(0,0,0,${day > 0.5 ? 0.14 : 0.28})`);
    ctx.fillStyle = dome; ctx.fillRect(0, 0, S, S);
    ctx.restore();
    // words on the dial take the ink that reads against this sky
    const bg = mix(zen, hor, 0.45);
    root.style.setProperty("--hz-ink", lum(bg) > 0.32 ? "#17140f" : "#f6f1e6");
    root.style.setProperty("--hz-halo", rgba(bg, 0.85));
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
    setDay({ prayedSet, dueKey, today, scheme, emblem: em }) {
      prayed = prayedSet; due = dueKey; isToday = today;
      if (em?.length && em.join("+") !== emblem.join("+")) { emblem = em; kick(); }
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
