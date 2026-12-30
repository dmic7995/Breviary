import { createHorarium } from "./horarium.js?v=1aab5da7c0";
import { emblemFor } from "./emblems.js?v=1aab5da7c0";

// Breviarium Romanum — Horarium reader.
// Reads the static data in data/ (built by tools/build_pages_site.py) and sets the Office
// in red and black under a dial of the eight Hours.

const HOURS = [
  { key: "Matins", la: "Ad Matutinum", init: "M", at: 4 },
  { key: "Lauds", la: "Ad Laudes", init: "L", at: 6 },
  { key: "Prime", la: "Ad Primam", init: "P", at: 7 },
  { key: "Terce", la: "Ad Tertiam", init: "T", at: 9 },
  { key: "Sext", la: "Ad Sextam", init: "S", at: 12 },
  { key: "None", la: "Ad Nonam", init: "N", at: 15 },
  { key: "Vespers", la: "Ad Vesperas", init: "V", at: 17.5 },
  { key: "Compline", la: "Ad Completorium", init: "C", at: 20.5 },
];

// Liturgical colours. The calendar writes violet as "purple".
const LC = {
  white: ["#f1e9d6", "rgba(0,0,0,.28)", "White"],
  red: ["#b3261e", "rgba(0,0,0,.2)", "Red"],
  green: ["#3f7d52", "rgba(0,0,0,.2)", "Green"],
  violet: ["#6d4aa0", "rgba(0,0,0,.2)", "Violet"],
  purple: ["#6d4aa0", "rgba(0,0,0,.2)", "Violet"],
  rose: ["#d27a92", "rgba(0,0,0,.2)", "Rose"],
  black: ["#2a2724", "rgba(255,255,255,.25)", "Black"],
};

const WEEKDAY_LA = ["Dominica", "Feria II", "Feria III", "Feria IV", "Feria V", "Feria VI", "Sabbato"];
const SEASON_EN = {
  Adventus: "Advent", Nativitas: "Christmastide", Epiphania: "Time after Epiphany",
  Septuagesima_Quadragesima: "Septuagesima and Lent", Pascha: "Paschaltide",
  Pentecoste_Post_Pentecosten: "Time after Pentecost", Proprium_De_Tempore_Generale: "Proper of the Season",
};

const store = {
  get(k, d) { try { const v = localStorage.getItem(k); return v === null ? d : v; } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, v); } catch { /* private mode: keep in memory */ } },
};

const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const $ = (id) => document.getElementById(id);

const state = {
  view: "office",
  edition: store.get("brv-edition", "1942"),
  calendar: {},
  index: null,
  first: null,
  last: null,
  psalter: null,
  ordinary: null,
  manifest: null,
  texts: null,
  rubrics: {},
  sections: null,
  date: null,
  hour: "Prime",
  section: null,
  filter: "",
  prayed: JSON.parse(store.get("brv-prayed", "{}") || "{}"),
  size: parseFloat(store.get("brv-size-step", "0")) || 0,
  pref: document.documentElement.dataset.pref || "auto",
  geo: null,
};

/* ——— Dates ——— */
const iso = (d) => `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
const parseISO = (s) => { const [y, m, d] = s.split("-").map(Number); return new Date(y, m - 1, d); };
const shift = (s, n) => { const d = parseISO(s); d.setDate(d.getDate() + n); return iso(d); };
const todayISO = () => iso(new Date());
const fmtDate = (s) => parseISO(s).toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" });
const nowHours = () => { const d = new Date(); return d.getHours() + d.getMinutes() / 60; };
function clampDate(s) {
  if (!state.first) return s;
  if (s < state.first) return state.first;
  if (s > state.last) return state.last;
  return s;
}
function dueHour(t = nowHours()) {
  let k = HOURS[0].key;
  for (const h of HOURS) if (t >= h.at) k = h.key;
  return k;
}

/* ——— Calendar years: one file per liturgical year, fetched when needed ——— */
const fmtLong = (s) => parseISO(s).toLocaleDateString("en-GB", { day: "numeric", month: "long", year: "numeric" });
const yearLoads = {};
function ensureYear(s) {
  const e = (state.index?.years || []).find((y) => y.start <= s && s <= y.end);
  if (!e) return Promise.resolve();
  if (!yearLoads[e.year]) {
    yearLoads[e.year] = getJSON(`data/calendar/${e.file}`).then((data) => { Object.assign(state.calendar, data || {}); });
  }
  return yearLoads[e.year];
}

/* ——— The date strip: days glide under a glass lens; Sundays and greater feasts in red, as the Kalendarium prints them ——— */
const strip = { from: null, to: null, built: false };
const WK1 = ["S", "M", "T", "W", "T", "F", "S"];
function chipHTML(d) {
  const x = parseISO(d), day = state.calendar[d];
  const red = x.getDay() === 0 || /I classis|II classis/.test(day?.primary?.rank || "");
  const col = (LC[day?.primary?.color] || [null])[0];
  const lab = `${x.toLocaleDateString("en-GB", { weekday: "long", day: "numeric", month: "long" })}${day ? `, ${day.primary.title}` : ""}`;
  return `<button class="ds-d${red ? " red" : ""}${d === todayISO() ? " today" : ""}" role="option" data-d="${d}" aria-selected="false" tabindex="-1" aria-label="${esc(lab)}">`
    + `<span class="ds-w">${WK1[x.getDay()]}</span><span class="ds-n">${x.getDate()}</span>`
    + `<span class="ds-dot"${col ? ` style="--c:${col}"` : ""}></span></button>`;
}
function stripBuild(centre) {
  const tr = $("ds-track");
  strip.from = clampDate(shift(centre, -60)); strip.to = clampDate(shift(centre, 60));
  let html = "", d = strip.from;
  while (d <= strip.to) { html += chipHTML(d); d = shift(d, 1); }
  [...tr.querySelectorAll(".ds-d")].forEach((n) => n.remove());
  tr.insertAdjacentHTML("beforeend", html);
  Promise.all([ensureYear(strip.from), ensureYear(strip.to)]).then(stripDots);
}
function stripDots() {
  $("ds-track").querySelectorAll(".ds-d").forEach((b) => {
    const day = state.calendar[b.dataset.d];
    if (!day) return;
    const col = (LC[day.primary.color] || [null])[0];
    if (col) b.querySelector(".ds-dot").style.setProperty("--c", col);
    const x = parseISO(b.dataset.d);
    b.classList.toggle("red", x.getDay() === 0 || /I classis|II classis/.test(day.primary.rank || ""));
  });
}
function stripSelect(d, { instant = false } = {}) {
  const tr = $("ds-track");
  if (!strip.built || d < shift(strip.from, 14) || d > shift(strip.to, -14)) { stripBuild(d); strip.built = true; instant = true; }
  let on = null;
  tr.querySelectorAll(".ds-d").forEach((b) => {
    const sel = b.dataset.d === d;
    b.setAttribute("aria-selected", String(sel)); b.tabIndex = sel ? 0 : -1;
    if (sel) on = b;
  });
  if (!on) return;
  const lens = $("ds-lens");
  lens.classList.toggle("instant", instant || reduced.matches);
  lens.style.setProperty("--lx", `${on.offsetLeft}px`);
  const left = on.offsetLeft - (tr.clientWidth - on.offsetWidth) / 2;
  tr.scrollTo({ left, behavior: instant || reduced.matches ? "auto" : "smooth" });
  stripMonth();
}
function stripMonth() {
  const tr = $("ds-track"), mid = tr.scrollLeft + tr.clientWidth / 2;
  let best = null, bd = 1e9;
  tr.querySelectorAll(".ds-d").forEach((b) => { const c = b.offsetLeft + b.offsetWidth / 2, dd = Math.abs(c - mid); if (dd < bd) { bd = dd; best = b; } });
  if (!best) return;
  const m = parseISO(best.dataset.d).toLocaleDateString("en-GB", { month: "long", year: "numeric" });
  const el = $("ds-month");
  if (el.textContent !== m) {
    el.textContent = m;
    if (!reduced.matches) { el.classList.remove("swap"); void el.offsetWidth; el.classList.add("swap"); }
  }
}
function stripInit() {
  const tr = $("ds-track");
  tr.addEventListener("click", (e) => { const b = e.target.closest(".ds-d"); if (b) goDate(b.dataset.d); });
  tr.addEventListener("keydown", (e) => {
    const k = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -7, ArrowDown: 7 }[e.key];
    if (!k) return;
    e.preventDefault(); e.stopPropagation();
    goDate(shift(state.date, k)).then(() => tr.querySelector('[aria-selected="true"]')?.focus({ preventScroll: true }));
  });
  let raf = 0;
  tr.addEventListener("scroll", () => { if (!raf) raf = requestAnimationFrame(() => { raf = 0; stripMonth(); }); }, { passive: true });
  // a mouse wheel scrolls the strip sideways
  tr.addEventListener("wheel", (e) => { if (Math.abs(e.deltaY) > Math.abs(e.deltaX)) { tr.scrollLeft += e.deltaY; e.preventDefault(); } }, { passive: false });
  stripSelect(state.date, { instant: true });
}

/* ——— Text setting ——— */
const esc = (s) => String(s ?? "").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
const marks = (s) => s
  .replace(/^(℣\.|℟\.)(\s*br\.)?/, (m, g, br) => `<span class="mk">${g}</span>${br ? `<span class="rub">${br}</span>` : ""}`)
  .replace(/\s\*\s/g, ' <span class="ast">*</span> ')
  .replace(/\b(Ant\.)/g, '<span class="rub">$1</span>');
const RUBRIC_LEAD = /^(Secreto|Benedíctio|Léctio brevis[^:]*|Capítulum[^:]*|Clara voce)(:)/;

function setText(raw, { hymn = false } = {}) {
  return esc(raw).split(/\n{2,}/).map((para) => {
    if (hymn) return `<p class="stanza">${para.trim()}</p>`;
    return para.split("\n").map((ln) => {
      const t = ln.trim();
      if (!t) return "";
      if (/^(℣\.|℟\.)/.test(t)) {
        const m = t.match(/^(℣\.|℟\.)(\s*br\.)?\s*(.*)$/);
        return `<p class="vr"><span class="mk">${m[1]}</span><span>${m[2] ? `<span class="rub">br.</span> ` : ""}${marks(m[3])}</span></p>`;
      }
      if (RUBRIC_LEAD.test(t)) {
        return `<p>${t.replace(RUBRIC_LEAD, '<span class="rub">$1$2</span>').replace(/\s\*\s/g, ' <span class="ast">*</span> ')}</p>`;
      }
      return `<p>${marks(t)}</p>`;
    }).join("");
  }).join("");
}

const part = (id, title, body, cls = "") => ({ id, title, html: `<section class="part ${cls}" id="${id}" lang="la"><h3>${esc(title)}</h3>${body}</section>` });

function psalmody(hour, wk, ownAntiphons = false) {
  const sched = state.psalter?.schedule?.[hour]?.[wk];
  if (!sched) return null;
  const P = state.psalter.psalms || {};
  const gloria = (state.ordinary?.common_prayers?.gloria_patri || "").split("\n")
    .map((l, i) => `<p class="v gloria">${esc(l).replace(/^(Glória Patri, et Fílio,)/, "$1 <span class=\"ast\">*</span>").replace(/(et semper,)/, "$1 <span class=\"ast\">*</span>")}</p>`).join("");
  const ant = ownAntiphons
    ? `<p class="rub-line">Antiphonæ de Officio diei, ut in Proprio vel Communi. <span class="gloss">The antiphons are the feast's own.</span></p>`
    : `<p class="ant"><span class="lab">Ant.</span>${marks(esc(sched.antiphon))}</p>`;
  let h = ant;
  for (const ps of sched.psalms || []) {
    const key = ps.range ? `${ps.num}(${ps.range})` : ps.num;
    const label = ps.range ? `Psalmus ${ps.num} (${String(ps.range).replaceAll("'", "")})` : `Psalmus ${ps.num}`;
    h += `<h4 class="ps-h">${label}</h4>`;
    h += (P[key] || []).map((v) => `<p class="v">${marks(esc(v))}</p>`).join("");
    h += gloria;
  }
  if (hour === "Prime" && state.office?.prime?.athanasian && state.texts?.quicumque) {
    h += `<h4 class="ps-h">Symbolum Athanasianum</h4>` + state.texts.quicumque.map((v) => `<p class="v">${marks(esc(v))}</p>`).join("") + gloria;
  }
  if (!ownAntiphons) h += ant;
  return h;
}

/* ——— The ordo of the day (ordotools, Divino Afflatu rubrics) ——— */
const DOW_EN = { Dominica: "Sunday", "Feria II": "Monday", "Feria III": "Tuesday", "Feria IV": "Wednesday", "Feria V": "Thursday", "Feria VI": "Friday", Sabbato: "Saturday" };
const NUM_LA = { 1: "unus", 3: "tres", 9: "novem", 12: "duodecim", 18: "duodeviginti" };
function psalterLine(key) {
  if (key === "festum") return { la: "Psalmi de Festo, ut in Proprio vel Communi.", en: "Psalms of the feast, from the Proper or the Common." };
  if (!key) return { la: "Psalmi suo loco notantur.", en: "The psalms are given in their own place." };
  if (key === "Dominica") return { la: "Psalmi de Dominica, ut in Psalterio.", en: "Sunday psalms, as in the Psalter." };
  if (key === "Sabbato") return { la: "Psalmi de Sabbato, ut in Psalterio.", en: "Saturday's psalms, as in the Psalter." };
  return { la: `Psalmi de ${key} currenti, ut in Psalterio.`, en: `The psalms of ${DOW_EN[key] || key}, as in the Psalter.` };
}
const comLine = (list) => list.map((c) => c.la).join("; ");
function doxKey(hour) {
  const d = state.office?.doxology || {};
  return hour === "Vespers" || hour === "Compline" ? d.evening : d.day;
}
function ordoLines(hour) {
  const o = state.office; if (!o) return [];
  const c = o.cite || {}, L = [];
  const add = (la, en, cite = []) => L.push({ la, en, cite });
  if (hour === "Matins") {
    const m = o.matins;
    if (m) add(`${m.nocturns === 1 ? "Unus Nocturnus" : `${NUM_LA[m.nocturns] || m.nocturns} Nocturni`}, ${NUM_LA[m.psalms] || m.psalms} Psalmi, ${NUM_LA[m.lessons] || m.lessons} Lectiones.`,
      `${m.nocturns} nocturn${m.nocturns > 1 ? "s" : ""}, ${m.psalms} psalms, ${m.lessons} lessons.`, c.matins);
    else add("Matutinum suo loco notatur.", "Matins are given in their own place.", c.matins);
  } else if (hour !== "Vespers" && hour !== "Compline") {
    const p = psalterLine(o.psalter?.[hour]); add(p.la, p.en, c.scheme);
  }
  if (hour === "Lauds") {
    if (o.lauds_coms?.length) add(`Commemoratio: ${comLine(o.lauds_coms)}.`, "With the commemoration" + (o.lauds_coms.length > 1 ? "s" : "") + " noted.", c.lauds);
    if (o.suffrage) add(o.suffrage === "cruce" ? "Suffragium: Commemoratio de Cruce." : "Suffragium de omnibus Sanctis.", o.suffrage === "cruce" ? "The Suffrage: commemoration of the Cross." : "The Suffrage of All Saints.", c.suffrages);
  }
  if (hour === "Prime") {
    if (o.prime?.athanasian) add("Dicitur Symbolum Athanasianum, Quicúmque.", "The Athanasian Creed is said, after the psalms.", c.prime);
    if (o.mtv && state.texts?.mtv?.[o.mtv]) add(`In Responsorio brevi mutatur tertius versus: ${state.texts.mtv[o.mtv]}`, "In the short responsory the third versicle changes.", c.doxology);
    if (o.prime?.preces) add(`Preces ${o.prime.preces}, ut in Psalterio.`, o.prime.preces === "dominicales" ? "The Sunday Preces are said, as in the Psalter." : "The ferial Preces are said, as in the Psalter.", c.prime);
  }
  if (hour === "Vespers") {
    const v = o.vespers;
    add(`${v.n === 2 ? "II" : "I"} Vesperæ de ${v.of.la}${v.coms?.length ? `; commemoratio: ${comLine(v.coms)}` : ""}.`,
      `${v.n === 2 ? "Second" : "First"} Vespers of ${v.of.en && v.of.en !== v.of.la ? v.of.en : "this office"}${v.coms?.length ? ", with commemoration" : ""}.`, c.vespers);
    const p = psalterLine(v.psalter); add(p.la, p.en, c.scheme);
    if (o.suffrage) add(o.suffrage === "cruce" ? "Suffragium: Commemoratio de Cruce." : "Suffragium de omnibus Sanctis.", "The Suffrage, as at Lauds.", c.suffrages);
  }
  if (hour === "Compline") {
    if (o.compline) add(o.compline === "A" ? "Completorium de Dominica." : "Completorium de Feria currenti.", o.compline === "A" ? "Compline of Sunday." : "Compline of the day of the week.", c.compline);
    else add("Completorium suo loco notatur.", "Compline is given in its own place.", c.compline);
    if (o.prime?.preces === "dominicales") add("Preces dominicales, ut in Psalterio.", "The Sunday Preces, as in the Psalter.", c.prime);
  }
  const dk = doxKey(hour);
  if (dk && ["Prime", "Terce", "Sext", "None", "Compline"].includes(hour)) add("In fine Hymni: " + (state.texts?.doxology?.[dk] || "").split("\n").slice(0, 2).join(" ") + " …", "The hymn ends with the seasonal doxology.", c.doxology);
  return L;
}
function ordoHTML(hour) {
  const L = ordoLines(hour);
  if (!L.length) return "";
  const keys = [...new Set(L.flatMap((l) => l.cite || []))];
  const ref = (k) => {
    const r = state.rubrics[k]; const i = keys.indexOf(k) + 1;
    return `<a class="cite" href="#rub-${k.replaceAll(".", "-")}" data-k="${k}" aria-label="${esc(r?.ref || k)}">${i}</a>`;
  };
  const rows = L.map((l) => `<li><span lang="la">${esc(l.la)}</span>${(l.cite || []).map(ref).join("")}<span class="gloss">${esc(l.en)}</span></li>`).join("");
  const srcs = keys.map((k, i) => {
    const r = state.rubrics[k] || { ref: k };
    // Chicago style: work in italics, Latin verbatim, English gloss in brackets, canonical ID, page pinpoint
    const cite = r.work
      ? `<i lang="la">${esc(r.work)}</i>${r.year ? ` (${esc(r.year)})` : ""}, ${esc(r.pin)}${r.title ? ` [${esc(r.title)}]` : ""}`
      : esc(r.ref);
    const where = [r.id ? `Divinum Officium ID ${esc(r.id)}` : "", r.page_no ? `<i lang="la">Breviarium Romanum</i> (1942), Pars Hiemalis, p. ${esc(r.page_no)}` : ""].filter(Boolean).join("; ");
    return `<li id="rub-${k.replaceAll(".", "-")}"><b>${i + 1}</b> ${cite}.${where ? `<br><span class="pg">${where}.</span>` : ""}${r.la ? `<p lang="la">${esc(r.la)}</p>` : ""}${r.en ? `<p class="en">[${esc(r.en)}]</p>` : ""}</li>`;
  }).join("");
  const open = store.get("brv-ordo", "open") === "open" ? " open" : "";
  return `<details class="ordo"${open}><summary><h3>Ordo</h3><span class="ordo-peek">${esc(L[0].la)}</span></summary><ul>${rows}</ul>${keys.length ? `<details class="ordo-src"><summary>Rubrics cited</summary><ol>${srcs}</ol></details>` : ""}<p class="ordo-by">Ordered by <a href="https://github.com/ordotools/ordotools">ordotools</a>, after the rubrics of Divino Afflatu.</p></details>`;
}
function withDoxology(raw, hour) {
  const dk = doxKey(hour);
  const t = dk && state.texts?.doxology?.[dk];
  if (!t) return raw;
  const stanzas = raw.trim().split(/\n{2,}/);
  stanzas[stanzas.length - 1] = t.replace(/\nAmen\.$/, " Amen.");
  return stanzas.join("\n\n");
}

async function getJSON(p) { try { const r = await fetch(p); return r.ok ? await r.json() : null; } catch { return null; } }
async function getText(p) { try { const r = await fetch(p); return r.ok ? await r.text() : ""; } catch { return ""; } }

function pagesHTML(pages, label) {
  return pages.map((p) => {
    const body = (p.items || []).map((it) => `<p${it.k === "rubric" ? ' class="rub"' : ""}>${esc(it.text)}</p>`).join("");
    const vol = p.volume ? p.volume.replace("pars-", "Pars ").replace(/^\w|\s\w/g, (c) => c.toUpperCase()) : label;
    return `<h4>${esc(vol)} · page ${esc(p.page)}</h4><div lang="la">${body}</div>`;
  }).join("");
}

/* ——— The whole Office: 1942 Scanned Corpus vs 1954 Divinum Officium ——— */
const officeMonths = new Map();
function officeMonth(iso) {
  const ym = iso.slice(0, 7);
  if (!officeMonths.has(ym)) officeMonths.set(ym, getJSON(`data/office/${ym}.json`));
  return officeMonths.get(ym);
}
const office1942Months = new Map();
function office1942Month(iso) {
  const ym = iso.slice(0, 7);
  if (!office1942Months.has(ym)) office1942Months.set(ym, getJSON(`data/office_1942/${ym}.json`));
  return office1942Months.get(ym);
}
// the shards hold only <i>/<b> with a few known classes; anything else is shown as text
const SAFE_TAG = /<(\/?)(i|b)(?: class="(rb|mk|x|ast|ini)")?>/g;
function safe(s) {
  const keep = [];
  const t = String(s).replace(SAFE_TAG, (m) => `\u0000${keep.push(m) - 1}\u0000`);
  return esc(t).replace(/\u0000(\d+)\u0000/g, (_, i) => keep[+i]);
}
const WHOLE_RED = /^<i class="rb">([^<]{1,60})<\/i>$/;
const plain = (t) => t.replace(/<[^>]+>/g, "");
// the common prayers are only signified, as the printed breviary does: Pater noster…, Ave María…, Credo…
const SIGNIFY = [
  [/^Pater noster, qui es in cælis/, '<b class="ini">P</b>ater noster…', "Pater noster"],
  [/^Ave María, grátia plena;.*mortis nostræ/, '<b class="ini">A</b>ve María…', "Ave Maria"],
  [/^Credo in Deum, Patrem omnipoténtem/, '<b class="ini">C</b>redo…', "Credo"],
];
const TIMES = { 2: "bis", 3: "ter", 4: "quater", 5: "quinquies", 6: "sexies", 7: "septies", 8: "octies", 9: "novies" };
// a versicle and its response said several times in a row are written once, with the count
function foldRepeats(day, S) {
  const key = (b) => b[0] === "v" ? "v" + plain(S[b[1]]).replace(/^(℣|℟)\.(br\.)?\s*/, "$1") : JSON.stringify(b);
  const out = [];
  for (let i = 0; i < day.length;) {
    let done = false;
    for (let k = 1; k <= 4 && !done; k++) {
      const run = day.slice(i, i + k);
      if (run.length < k || run.every((b) => b[0] === "b" || b[0] === "h")) continue;
      let r = 1;
      while (i + (r + 1) * k <= day.length && day.slice(i + r * k, i + (r + 1) * k).every((b, j) => key(b) === key(run[j]))) r++;
      if (r > 1) { out.push(["ro", r], ...run, ["rc", r]); i += r * k; done = true; }
    }
    if (!done) out.push(day[i++]);
  }
  return out;
}
function fullParts(day, S) {
  day = foldRepeats(day, S);
  const parts = [];
  let cur = null, stanza = null, n = 0;
  const close = () => { if (stanza) { cur.body.push(`<p class="stanza">${stanza.join("<br>")}</p>`); stanza = null; } };
  const open = (title, note, meta) => {
    close();
    cur = { id: `pt-${++n}`, title, note, meta: meta || null, body: [], hymn: /Hymnus|Invitatorium/.test(title) && !/Psalm/.test(title), subs: [] };
    parts.push(cur);
  };
  for (const b of day) {
    const k = b[0];
    if (k === "h") { open(b[1], b[2], b[3]); continue; }
    if (!cur) open("Incipit", "");
    if (k === "b") { if (stanza) close(); else cur.body.push('<span class="gap" aria-hidden="true"></span>'); continue; }
    if (k === "ro") { close(); cur.body.push(`<div class="rep" role="group" aria-label="Said ${b[1]} times">`); continue; }
    if (k === "rc") { close(); cur.body.push(`<p class="rep-n" aria-hidden="true"><i>${TIMES[b[1]] || b[1] + "×"}</i><span>${b[1]}×</span></p></div>`); continue; }
    const t = k === "n" ? S[b[2]] : S[b[1]];
    if (cur.hymn && k === "p" && !/^<i class="rb">Ant/.test(t)) { (stanza ||= []).push(safe(t)); continue; }
    close();
    if (k === "r") {
      const m = t.match(WHOLE_RED);
      if (m && /^(Nocturnus|Te Deum|Canticum|Symbolum)/.test(m[1])) {
        const id = `${cur.id}-${cur.subs.length + 1}`;
        cur.subs.push({ id, title: m[1] });
        cur.body.push(`<h4 class="sub" id="${id}">${esc(m[1])}</h4>`);
      } else if (m && /^(Lectio|Homilia|Sermo|Responsorium)\b/.test(m[1])) cur.body.push(`<p class="lab-h">${esc(m[1])}</p>`);
      else if (m && /^[A-Z][a-z]*\.? ?\d+[:,]\d/.test(m[1])) cur.body.push(`<p class="lab-ref">${esc(m[1])}</p>`);
      else cur.body.push(`<p class="rub-line">${safe(m ? m[1] : t)}</p>`);
    } else if (k === "s") cur.body.push(`<p class="ps-h">${safe(t.replace(WHOLE_RED, "$1"))}</p>`);
    else if (k === "v") {
      const m = t.match(/^<i class="mk">([^<]+)<\/i>\s*(.*)$/);
      cur.body.push(m ? `<p class="vr"><span class="mk">${esc(m[1].replace(/br\.$/, ""))}</span><span>${/br\.$/.test(m[1]) ? '<span class="rub">br.</span> ' : ""}${safe(m[2])}</span></p>` : `<p>${safe(t)}</p>`);
    } else if (k === "n") cur.body.push(`<p class="v"><span class="vn" aria-hidden="true">${esc(b[1].split(":")[1])}</span>${safe(t)}</p>`);
    else if (/^<i class="rb">Ant\.<\/i>/.test(t)) cur.body.push(`<p class="ant"><span class="lab">Ant.</span>${safe(t.replace(/^<i class="rb">Ant\.<\/i>/, ""))}</p>`);
    else {
      const sig = SIGNIFY.find(([re]) => re.test(plain(t)));
      cur.body.push(sig ? `<p class="sig" lang="la" aria-label="${sig[2]}, said in full">${sig[1]}</p>` : `<p>${safe(t).replace(/^\* /, '<i class="ast">*</i> ')}</p>`);
    }
  }
  close();
  return parts.map((p) => {
    const citeHTML = p.meta?.cite
      ? `<p class="part-cite${p.meta.source === "supplement" ? " is-sup" : p.meta.status === "flagged" ? " is-flag" : ""}">${esc(p.meta.cite)}${p.meta.status === "flagged" ? ` · <a href="proofing.html">check</a>` : ""}</p>`
      : p.meta?.status === "do_fallback"
      ? `<p class="part-cite is-do">Divinum Officium (1954) · interim</p>`
      : "";
    return {
      id: p.id, title: p.title, subs: p.subs,
      html: /^Martyrolog/.test(p.title)
        // the Martyrology can be folded away within the Hour; the choice is remembered
        ? `<details class="part whole mart" id="${p.id}" lang="la"${store.get("brv-mart", "open") === "open" ? " open" : ""}><summary><h3>${esc(p.title)}</h3>${p.note ? `<span class="part-note">${esc(p.note)}</span>` : ""}<span class="mart-tog" aria-hidden="true"><svg viewBox="0 0 24 24"><path d="m6 9 6 6 6-6"/></svg></span></summary><div class="mart-body">${citeHTML}${p.body.join("").replace(/(<span class="gap"[^>]*><\/span>)+$/, "")}</div></details>`
        : `<section class="part whole" id="${p.id}" lang="la"><h3>${esc(p.title)}</h3>${p.note ? `<p class="part-note">${esc(p.note)}</p>` : ""}${citeHTML}${p.body.join("").replace(/(<span class="gap"[^>]*><\/span>)+$/, "")}</section>`,
    };
  });
}
async function wholeHour(iso, hour) {
  const m = await officeMonth(iso);
  const d = m?.days?.[iso];
  if (!d?.[hour]?.length) return null;
  if (+iso.slice(8) > 24) officeMonth(shift(iso, 10));
  return { parts: fullParts(d[hour], m.strings), head: d.head, edition: "1954" };
}
async function wholeHour1942(iso, hour) {
  const m = await office1942Month(iso);
  const d = m?.days?.[iso];
  if (!d?.[hour]?.length) return null;
  if (+iso.slice(8) > 24) office1942Month(shift(iso, 10));
  return { parts: fullParts(d[hour], m.strings), head: d.head, validation: d.validation || null, edition: "1942" };
}

let textsReady = Promise.resolve();
async function buildOffice() {
  await textsReady;
  const H = HOURS.find((h) => h.key === state.hour);
  const day = state.calendar[state.date];
  const season = day?.season || "Nativitas";
  const wk = WEEKDAY_LA[parseISO(state.date).getDay()];
  state.office = day?.office || null;
  const pkey = state.office ? state.office.psalter?.[H.key] : wk;
  const isFeast = day?.primary && !/^(Feria|Simplex|Vigilia)/.test(day.primary.rank || "") && !/^Dominica/.test(day.primary.title || "");
  const ownAnt = isFeast && state.office?.scheme === "A";
  const ord = state.ordinary || {};
  const cp = ord.common_prayers || {};
  const base = `data/hours/${H.key}`;
  const [seasonal, psalterPages, ordPages, doRef] = await Promise.all([
    getJSON(`${base}/seasons/${season}/propers-01.json`),
    getJSON(`${base}/seasons/Psalterium_Per_Hebdomadam/propers-01.json`),
    getJSON(`${base}/ordinary/ordinary-texts.json`),
    getText(`${base}/ordinary/divinum_officium_ref.txt`),
  ]);

  const parts = [];
  const deus = cp.deus_in_adjutorium || "";
  if (H.key === "Matins") {
    parts.push(part("incipit", "Incipit", setText(`Secreto: Pater noster · Ave María · Credo\n\n℣. Dómine, lábia mea apéries.\n℟. Et os meum annuntiábit laudem tuam.\n\n${deus}`)));
  } else if (H.key === "Compline") {
    parts.push(part("incipit", "Lectio brevis", setText(`℣. Jube, domne, benedícere.\nBenedíctio: Noctem quiétam et finem perféctum concédat nobis Dóminus omnípotens.\n℟. Amen.\n\nLéctio brevis (1 Petr. 5, 8–9): Fratres: Sóbrii estóte, et vigiláte: quia adversárius vester diábolus tamquam leo rúgiens círcuit, quǽrens quem dévoret: cui resístite fortes in fide. Tu autem, Dómine, miserére nobis.\n℟. Deo grátias.\n\n℣. Adjutórium nostrum in nómine Dómini.\n℟. Qui fecit cælum et terram.\n\nSecreto: Pater noster · Confíteor · Misereátur · Indulgéntiam\n\n℣. Convérte nos, Deus, salutáris noster.\n℟. Et avérte iram tuam a nobis.\n\n${deus}`)));
  } else {
    parts.push(part("incipit", "Incipit", setText(`Secreto: Pater noster · Ave María${H.key === "Prime" ? " · Credo" : ""}\n\n${deus}`)));
  }
  if (ord.hymns?.[H.key]) parts.push(part("hymnus", "Hymnus", setText(withDoxology(ord.hymns[H.key], H.key), { hymn: true }), "initial"));
  if (pkey === "festum" || (state.office && !pkey && H.key !== "Matins")) {
    const p = psalterLine(pkey);
    parts.push(part("psalmi", "Psalmi", `<p class="rub-line">${esc(p.la)} <span class="gloss">${esc(p.en)} This edition does not yet hold them; see the pages from the 1942 volumes below.</span></p>`));
  } else {
    const ps = psalmody(H.key, pkey || wk, ownAnt && H.key !== "Compline");
    if (ps) parts.push(part("psalmi", "Psalmi", ps));
  }

  if (H.key === "Prime") {
    const festal = !/^Feria/.test(day?.primary?.rank || "");
    let resp = ord.prime_short_resp || "";
    if (state.office?.mtv && state.texts?.mtv?.[state.office.mtv]) resp = resp.replace("Qui sedes ad déxteram Patris.", state.texts.mtv[state.office.mtv]);
    parts.push(part("capitulum", "Capitulum", setText(`${festal ? ord.prime_chapter_sunday : ord.prime_chapter_feria}\n\n${resp}`)));
    if (state.office?.prime?.preces) parts.push(part("preces", "Preces", `<p class="rub-line">Preces ${esc(state.office.prime.preces)}, ut in Psalterio. <span class="gloss">${state.office.prime.preces === "dominicales" ? "The Sunday Preces" : "The ferial Preces"} are said here, kneeling, before the prayer. This edition does not yet hold their text.</span></p>`));
    parts.push(part("oratio", "Oratio", setText(`${ord.prime_collect}\n\n${cp.dominus_vobiscum}\n${cp.benedicamus}\n\n℣. Pretiósa in conspéctu Dómini.\n℟. Mors Sanctórum ejus.\n\nSancta María, et omnes Sancti intercédant pro nobis ad Dóminum, ut nos mereámur ab eo adjuvári et salvári, qui vivit et regnat in sǽcula sæculórum.\n℟. Amen.`)));
  } else if (H.key === "Compline") {
    parts.push(part("capitulum", "Capitulum", setText(`Capítulum (Jer. 14, 9): Tu autem in nobis es, Dómine, et nomen sanctum tuum invocátum est super nos: ne derelínquas nos, Dómine, Deus noster.\n℟. Deo grátias.\n\n${ord.compline_short_resp}`)));
    parts.push(part("canticum", "Canticum Simeonis", setText(ord.nunc_dimittis || "")));
    parts.push(part("oratio", "Oratio", setText(`${ord.compline_collect}\n\n${cp.dominus_vobiscum}\n${cp.benedicamus}\n\nBenedíctio: Benedícat et custódiat nos omnípotens et miséricors Dóminus, Pater, et Fílius, et Spíritus Sanctus.\n℟. Amen.`)));
    if (state.office?.prime?.preces === "dominicales") parts.push(part("preces", "Preces", `<p class="rub-line">Preces dominicales, ut in Psalterio. <span class="gloss">The Sunday Preces are said before the prayer. This edition does not yet hold their text.</span></p>`));
    const mk = season === "Pascha" ? "Pascha" : season.includes("Quadragesima") ? "Septuagesima_Quadragesima" : season.includes("Pentecost") ? "Pentecoste_Post_Pentecosten" : "Adventus_Nativitas_Epiphania";
    if (ord.marian_antiphons?.[mk]) parts.push(part("antiphona", "Antiphona finalis B. M. V.", setText(ord.marian_antiphons[mk]), "initial"));
  }

  const ed = state.edition || "1942";
  const [whole42, whole54] = await Promise.all([
    ed === "1942" || ed === "compare" ? wholeHour1942(state.date, H.key) : Promise.resolve(null),
    ed === "1954" || ed === "compare" ? wholeHour(state.date, H.key) : Promise.resolve(null),
  ]);
  const whole = ed === "1942" ? whole42 : ed === "1954" ? whole54 : (whole42 || whole54);
  if (ed !== "compare" && whole) parts.splice(0, parts.length, ...whole.parts);
  const valNote = whole42?.validation?.note ? `<span class="ed-val-note">${esc(whole42.validation.note)}</span>` : "";
  const valBadge = whole42?.validation?.status ? `<span class="ed-badge is-${esc(whole42.validation.status)}">${esc(whole42.validation.status.replace(/_/g, " "))}</span>` : "";

  const edBanner = ed === "1942"
    ? `<div class="ed-banner is-1942"><div class="ed-banner-top"><strong>1942 Breviarium Romanum</strong> (Scanned Corpus · ordotools)${valBadge}</div>${valNote}<div class="ed-banner-acts"><button type="button" class="ed-link" data-set-ed="compare">Compare beside 1954 (DO)</button> · <button type="button" class="ed-link" data-set-ed="1954">Switch to 1954</button> · <a class="ed-link" href="proofing.html">Proofing</a></div></div>`
    : ed === "1954"
    ? `<div class="ed-banner is-1954"><div class="ed-banner-top"><strong>1954 Divino Afflatu</strong> (Divinum Officium Reference)</div><span class="ed-val-note">Reference edition from Divinum Officium; switch to 1942 for the direct scan-assembled text.</span><div class="ed-banner-acts"><button type="button" class="ed-link" data-set-ed="1942">Switch to 1942 Scans</button> · <button type="button" class="ed-link" data-set-ed="compare">Compare side-by-side</button></div></div>`
    : `<div class="ed-banner is-compare"><div class="ed-banner-top"><strong>Side-by-Side Comparison</strong> · 1942 Scanned Corpus vs 1954 Divinum Officium${valBadge}</div>${valNote}</div>`;

  const bodyHTML = ed === "compare"
    ? `<div class="compare-grid">
        <div class="compare-col is-1942">
          <h3 class="compare-col-h">1942 Breviarium Romanum <small>Scanned Corpus (ordotools)</small></h3>
          ${whole42 ? whole42.parts.map((p) => p.html).join("") : `<p class="src-note">1942 scan assembly not yet built for this date.</p>`}
        </div>
        <div class="compare-col is-1954">
          <h3 class="compare-col-h">1954 Divino Afflatu <small>Divinum Officium Reference</small></h3>
          ${whole54 ? whole54.parts.map((p) => p.html).join("") : `<p class="src-note">Divinum Officium shard not loaded for this date.</p>`}
        </div>
      </div>`
    : parts.map((p) => p.html).join("");

  const pool = (seasonal?.length ? seasonal : psalterPages) || [];
  let sources = "";
  if (!whole) sources += `<p class="src-note whole-missing">The complete text of this Hour is not yet set for this date; what follows is assembled from the Ordinary and the Psalter.</p>`;
  if (pool.length) sources += `<details class="src"><summary>Propers from the 1942 volumes<small>${pool.length} pages</small></summary><div class="src-body"><p class="src-note">Page text as scanned from the printed breviary, unedited.</p>${pagesHTML(pool.slice(0, 6), "Breviary")}</div></details>`;
  if (ordPages?.length) sources += `<details class="src"><summary>Ordinary of the Hour<small>${ordPages.length} pages</small></summary><div class="src-body"><p class="src-note">Pars Hiemalis, as scanned.</p>${pagesHTML(ordPages.slice(0, 4), "Pars Hiemalis")}</div></details>`;
  if (doRef) sources += `<details class="src"><summary>Rubrical outline<small>Divinum Officium</small></summary><div class="src-body"><p class="src-note">The order of this Hour as Divinum Officium encodes it.</p><pre>${esc(doRef)}</pre></div></details>`;

  const prayed = isPrayed(state.date, H.key);
  const nextH = HOURS[HOURS.findIndex((h) => h.key === H.key) + 1];
  const html = `
    <header class="hour-open">
      <svg class="cross" viewBox="0 0 32 32" aria-hidden="true"><path d="M13.4 4h5.2l-.9 7.1 7.2-.9v5.6l-7.2-.9.9 11.1h-5.2l.9-11.1-7.2.9v-5.6l7.2.9z"/></svg>
      <span class="rci print-seal" aria-hidden="true"></span>
      <h2 lang="la">${H.la}</h2>
      <p>${H.key} · ${fmtDate(state.date)}</p>
    </header>
    ${edBanner}
    ${ordoHTML(H.key)}
    ${bodyHTML}
    ${ed === "1954" && whole54 ? `<p class="whole-src">Text of the Hour from <a href="https://divinumofficium.com">Divinum Officium</a>, rubrics of Divino Afflatu (1954).</p>` : ed === "1942" && whole42 ? `<p class="whole-src">Text assembled directly from the 1942 <i>Breviarium Romanum</i> scans via <code>ordotools</code> · <a href="proofing.html">Proofing &amp; recertification</a>.</p>` : ""}
    <div class="finis">
      <svg class="rule-orn" viewBox="0 0 120 10" aria-hidden="true"><path d="M0 3h52M68 3h52M0 7h52M68 7h52"/><path d="m60 1 4 4-4 4-4-4z"/></svg>
      <div class="finis-acts">
        <button class="act act-primary${prayed ? " done" : ""}" id="prayed-btn" aria-pressed="${prayed}">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>
          <span>${prayed ? `${H.key} prayed` : `Mark ${H.key} as prayed`}</span>
        </button>
        ${nextH ? `<button class="act" id="next-hour"><span>Next: ${nextH.key}</span><svg viewBox="0 0 24 24" aria-hidden="true"><path d="m9.5 6 6 6-6 6"/></svg></button>` : ""}
      </div>
      <p class="finis-note" id="finis-note">${prayed ? "Tap again to undo." : "Kept on this device only."}</p>
    </div>
    ${sources ? `<div class="sources">${sources}</div>` : ""}`;
  return { html, parts };
}

/* ——— Prayed record ——— */
const isPrayed = (d, h) => !!state.prayed[d]?.[h];
function togglePrayed() {
  const d = state.date, h = state.hour;
  state.prayed[d] = state.prayed[d] || {};
  if (state.prayed[d][h]) delete state.prayed[d][h]; else state.prayed[d][h] = Date.now();
  store.set("brv-prayed", JSON.stringify(state.prayed));
  const now = isPrayed(d, h);
  const btn = $("prayed-btn");
  if (btn) {
    btn.classList.toggle("done", now);
    btn.setAttribute("aria-pressed", String(now));
    btn.querySelector("span").textContent = now ? `${h} prayed` : `Mark ${h} as prayed`;
    btn.classList.remove("pulse"); void btn.offsetWidth; btn.classList.add("pulse");
    $("finis-note").textContent = now ? "Tap again to undo." : "Kept on this device only.";
  }
  paintStations();
  if (now) ripple(h);
}

/* ——— The clock of the Hours (horarium.js) ——— */
// the day's liturgical colour chooses the dial's colour scheme (ai-skills-library docs/color-schemes.md)
const SCHEME = { green: "emerald", red: "ruby", violet: "amethyst", white: "cognac", rose: "rose", black: "black" };
let hz = null;
const prayedSet = (d) => new Set(Object.keys(state.prayed[d] || {}));
function paintStations() {
  if (!hz) return;
  const day = state.calendar[state.date], today = state.date === todayISO();
  document.documentElement.dataset.lit = SCHEME[day?.primary?.color] || "cognac";
  tint();
  hz.setDay({ prayedSet: prayedSet(state.date), dueKey: today ? dueHour() : null, today, scheme: SCHEME[day?.primary?.color] || "cognac", emblem: emblemFor(day) });
  document.documentElement.dataset.lit = SCHEME[day?.primary?.color] || "cognac";
  paintPray();
}
function paintPray() {
  $("pray-label").textContent = `Pray ${hz?.selected() || state.hour}`;
  $("now-btn").hidden = !hz || hz.isLive();
}
function moveLens(instant) { hz?.select(state.hour, { instant }); }
function paintCentre() {}
function drawDial() { hz?.refresh(); }
function ripple() {}

/* ——— Scenes: the dashboard, and the Hour filling the screen ——— */
function setScene(sc, { animate = true, back = false } = {}) {
  const root = document.documentElement;
  const apply = () => {
    document.body.dataset.scene = sc;
    $("bar").classList.toggle("run", sc === "hour");
    $("run-head").setAttribute("aria-hidden", String(sc !== "hour"));
    if (sc === "dash") { hz?.start(); paintStations(); requestAnimationFrame(() => stripSelect(state.date, { instant: true })); } else hz?.stop();
    scrollTo(0, 0);
  };
  if (!animate || !document.startViewTransition) return apply();
  root.classList.add(back ? "vt-back" : "vt-fwd");
  const vt = document.startViewTransition(apply);
  vt.finished.finally(() => root.classList.remove("vt-back", "vt-fwd"));
}
async function enterHour(key, { push = true } = {}) {
  const fresh = key !== state.hour || state.view !== "office" || !$("office").querySelector(".hour-open");
  state.hour = key; store.set("brv-hour", key);
  hz?.select(key, { instant: true });
  if (state.view !== "office") setView("office", false);
  if (fresh) await renderOffice({ animate: false });
  $("run-head").textContent = `${HOURS.find((h) => h.key === key).la} · ${$("day-title").textContent}`;
  if (push) history.pushState({ fromDash: true }, "", `#${state.date}/${key}`);
  setScene("hour");
}
function leaveHour() {
  if (history.state?.fromDash) { history.back(); return; }
  history.replaceState(null, "", `#${state.date}`);
  setScene("dash", { back: true });
}

/* ——— Day header ——— */
function paintDay(dir) {
  const day = state.calendar[state.date];
  const wk = WEEKDAY_LA[parseISO(state.date).getDay()];
  const title = day?.primary?.title ? day.primary.title.replace(/\s+/g, " ").trim() : wk;
  $("day-title").textContent = title;
  const [col, edge, name] = LC[day?.primary?.color] || LC.white;
  document.documentElement.style.setProperty("--lc", col);
  document.documentElement.style.setProperty("--lc-edge", edge);
  const season = SEASON_EN[day?.season] || (day?.season || "").replaceAll("_", " ");
  $("day-meta-text").textContent = [day?.primary?.rank, name, season].filter(Boolean).join(" · ");
  const en = day?.primary?.title_en;
  $("day-en").textContent = en && en !== title ? en : "";
  const coms = (day?.commemorations || []).map((c) => c.title === "De ea" ? "Feria currens" : c.title);
  $("day-coms").innerHTML = coms.map((c) => `<li><span class="com-lab">Com.</span> ${esc(c)}</li>`).join("");
  const roll = $("date-roll");
  $("date-text").textContent = fmtLong(state.date).replace(/^/, `${parseISO(state.date).toLocaleDateString("en-GB", { weekday: "long" })} `);
  if (dir && !reduced.matches) { roll.className = "date-roll"; void roll.offsetWidth; roll.classList.add(dir > 0 ? "in-next" : "in-prev"); }
  $("date-input").value = state.date;
  $("prev-day").disabled = state.date <= state.first;
  $("next-day").disabled = state.date >= state.last;
  $("today-btn").hidden = state.date === clampDate(todayISO());
  $("run-head").textContent = `${HOURS.find((h) => h.key === state.hour).la} · ${title}`;
}

/* ——— Rendering ——— */
function transition(fn) {
  if (!document.startViewTransition) return Promise.resolve(fn());
  return document.startViewTransition(fn).updateCallbackDone;
}
let renderToken = 0;
async function renderOffice({ animate = true, scroll = false, instant = false } = {}) {
  const tok = ++renderToken;
  const { html, parts } = await buildOffice();
  if (tok !== renderToken) return;
  const apply = () => {
    $("office").innerHTML = html;
    $("parts").innerHTML = parts.map((p) => `<li><a href="#${p.id}">${esc(p.title)}</a>${p.subs?.length ? `<ol>${p.subs.map((x) => `<li><a href="#${x.id}">${esc(x.title)}</a></li>`).join("")}</ol>` : ""}</li>`).join("");
    $("prayed-btn")?.addEventListener("click", togglePrayed);
    $("next-hour")?.addEventListener("click", () => {
      const i = HOURS.findIndex((h) => h.key === state.hour);
      openHour(HOURS[i + 1].key, { scroll: true });
    });
    watchParts();
  $("office").querySelector("details.ordo")?.addEventListener("toggle", (e) => store.set("brv-ordo", e.target.open ? "open" : "closed"));
  $("office").querySelector("details.mart")?.addEventListener("toggle", (e) => { store.set("brv-mart", e.target.open ? "open" : "closed"); progress(); });
  $("office").querySelectorAll("[data-set-ed]").forEach((b) => b.addEventListener("click", () => setEdition(b.dataset.setEd)));
    // following the index to the Martyrology opens it
    $("parts").querySelectorAll("a").forEach((a) => a.addEventListener("click", () => { const t = document.getElementById(a.getAttribute("href").slice(1)); if (t?.matches("details")) t.open = true; }));
    $("office").querySelectorAll(".cite").forEach((a) => a.addEventListener("click", (e) => {
      const d = a.closest(".ordo")?.querySelector(".ordo-src");
      if (d) d.open = true;
      const t = document.getElementById(a.getAttribute("href").slice(1));
      if (t) { e.preventDefault(); t.scrollIntoView({ behavior: reduced.matches ? "auto" : "smooth", block: "center" }); t.classList.remove("flash"); void t.offsetWidth; t.classList.add("flash"); }
    }));
  };
  await (animate ? transition(apply) : apply());
  if (scroll) {
    const top = $("reader").getBoundingClientRect().top + scrollY - (barH() + 6);
    if (scrollY > top) scrollTo({ top, behavior: instant || reduced.matches ? "auto" : "smooth" });
  }
  offerResume();
  progress();
}

function openHour(key, { scroll = false, animate = true, instant = false } = {}) {
  if (state.view !== "office") setView("office", false);
  if (key === state.hour && !scroll) return Promise.resolve();
  state.hour = key;
  store.set("brv-hour", key);
  paintStations(); moveLens(!animate); paintCentre(animate);
  $("run-head").textContent = `${HOURS.find((h) => h.key === key).la} · ${$("day-title").textContent}`;
  updateHash();
  return renderOffice({ scroll, animate, instant });
}

async function goDate(s, { animate = true } = {}) {
  s = clampDate(s);
  if (s === state.date) return;
  const dir = s > state.date ? 1 : -1;
  await ensureYear(s);
  state.date = s;
  // the next year's file is fetched quietly when the end of a year draws near
  ensureYear(shift(s, 21));
  state.follow = s === todayISO();
  if (animate && document.body.dataset.scene === "dash") transition(() => paintDay(dir)); else paintDay();
  paintStations();
  if (state.follow) hz?.setLive(true); else hz?.select(state.hour);
  paintPray();
  stripSelect(s);
  if (state.view === "office" && document.body.dataset.scene === "hour") renderOffice({ animate });
  else $("office").innerHTML = "";
  updateHash();
}

function updateHash() {
  const sc = document.body.dataset.scene;
  const h = state.view !== "office" && sc === "hour" ? "#front" : sc === "hour" ? `#${state.date}/${state.hour}` : `#${state.date}`;
  if (location.hash !== h) history.replaceState(null, "", h);
}

/* ——— Front matter ——— */
async function renderFront(animate = true) {
  if (!state.sections) {
    $("office").innerHTML = `<div class="loading" role="status">Opening the front matter…</div>`;
    state.sections = (await getJSON("data/sections.json")) || [];
  }
  const sec = state.sections.find((s) => s.id === state.section);
  let html;
  if (!sec) {
    html = `<button class="back" id="to-office"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 6 8.5 12l6 6"/></svg>The Office</button>
      <header class="hour-open"><h2 lang="la">Index</h2><p>The front matter of the 1942 breviary</p></header>
      <ol class="index">${state.sections.map((s) => `<li><button data-sec="${esc(s.id)}"><span class="ix-t">${esc(s.title)}</span><span class="ix-p">${esc(s.pages_range)}</span><span class="ix-la" lang="la">${esc(s.latin_title)}</span></button></li>`).join("")}</ol>`;
  } else {
    const q = state.filter.trim().toLowerCase();
    const ents = (sec.entries || []).filter((e) => !q || entryText(e).toLowerCase().includes(q));
    html = `<button class="back" id="back"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M14.5 6 8.5 12l6 6"/></svg>Index</button>
      <header class="hour-open small"><h2 lang="la">${esc(sec.latin_title)}</h2><p>${esc(sec.title)} · ${esc(sec.pages_range)}</p></header>
      <label class="search"><svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="11" cy="11" r="6"/><path d="m20 20-4.5-4.5"/></svg>
        <input id="filter" type="search" placeholder="Search these pages" value="${esc(state.filter)}" aria-label="Search these pages"></label>
      <div id="entries">${entriesHTML(ents)}</div>`;
  }
  const apply = () => {
    $("office").innerHTML = html;
    $("parts").innerHTML = "";
    $("office").querySelectorAll("[data-sec]").forEach((b) => b.addEventListener("click", () => { state.section = b.dataset.sec; state.filter = ""; renderFront(); }));
    $("back")?.addEventListener("click", () => { state.section = null; renderFront(); });
    $("to-office")?.addEventListener("click", () => setView("office"));
    const f = $("filter");
    if (f) f.addEventListener("input", () => {
      state.filter = f.value;
      const q = f.value.trim().toLowerCase();
      $("entries").innerHTML = entriesHTML((sec.entries || []).filter((e) => !q || entryText(e).toLowerCase().includes(q)));
    });
  };
  await (animate ? transition(apply) : apply());
}
/* Structured pages (data/front_matter): {r:…} printed in red, {c:…} small capitals, {h:…} heading for screen readers */
const inl = (s) => esc(s).replace(/\{([rch]):([^{}]*)\}/g, (m, k, t) => `<span class="${{ r: "rub", c: "sc", h: "vh" }[k]}">${t}</span>`)
  .replace(/^(»|—) /, '<span class="ditto">$1</span> ').replace(/ ([:;!?])/g, "\u00a0$1");
const bare = (s) => s.replace(/\{[rch]:|\}/g, "");
function tableHTML(b, page) {
  const sep = new Set(b.sep || []);
  const rh = b.cal ? 3 : 0;                      /* the column that names the row */
  const cell = (c, i, row, r) => {
    if (c === "^") return "";
    let span = 1;
    while (i === 0 && b.rows[r + span]?.[0] === "^") span++;
    const at = span > 1 ? ` rowspan="${span}"` : "";
    return i === rh && c && !b.grid ? `<th scope="row"${at}>${inl(c)}</th>` : `<td${at}>${inl(c)}</td>`;
  };
  const head = (b.head || []).map((h) => `<tr>${h.map((c) => (c ? `<th scope="col"><span>${inl(c)}</span></th>` : "<td></td>")).join("")}</tr>`).join("");
  const cls = ["cal", "idx", "grid", "matrix", "wide"].filter((k) => b[k]).map((k) => ` t-${k}`).join("");
  return `<div class="fm-scroll" tabindex="0" role="region" aria-label="${esc(bare(b.cap))}, p. ${page}"><table class="fm-t${cls}"><caption><span>${inl(b.cap)}</span></caption>${head ? `<thead>${head}</thead>` : ""}<tbody>${b.rows.map((row, r) => `<tr${sep.has(r) ? ' class="sep"' : ""}>${row.map((c, i) => cell(c, i, row, r)).join("")}</tr>`).join("")}</tbody></table></div>`;
}
function blocksHTML(bs, page) {
  let out = "", ol = false;
  for (const b of bs) {
    const num = b.k === "n" && /^\d+$/.test(b.n);
    if (ol && !num) { out += "</ol>"; ol = false; }
    if (num) out += `${ol ? "" : (ol = true, '<ol class="fm-n">')}<li value="${b.n}">${inl(b.t)}</li>`;
    else if (b.k === "n") out += `<p class="fm-sub">${esc(b.n)} ${inl(b.t)}</p>`;
    else if (b.k === "h") out += b.l === 4 ? `<p class="fm-h4">${inl(b.t)}</p>` : `<h${b.l === 1 ? 3 : 4} class="fm-h${b.l}">${inl(b.t)}</h${b.l === 1 ? 3 : 4}>`;
    else if (b.k === "table") out += tableHTML(b, page);
    else if (b.k === "list") out += b.num ? `<ol class="fm-key">${b.items.map((t) => `<li>${inl(t)}</li>`).join("")}</ol>` : `<ul class="fm-l">${b.items.map((t) => `<li>${inl(t)}</li>`).join("")}</ul>`;
    else if (b.k === "sig") out += `<div class="fm-sig">${b.rows.map((r) => `<p>${r.map((t) => `<span>${inl(t)}</span>`).join(" ")}</p>`).join("")}</div>`;
    else if (b.k === "ed") out += `<p class="fm-ed" lang="en">Editor’s note. ${esc(b.t)}</p>`;
    else out += `<p>${inl(b.t)}</p>`;
  }
  return out + (ol ? "</ol>" : "");
}
const entryText = (e) => (e.text ??= bare(e.blocks.map((b) => [b.n, b.t, b.cap, ...(b.items || []), ...(b.rows || []).map((r) => r.join(" "))].filter(Boolean).join(" ")).join("\n")));
function entriesHTML(ents) {
  if (!ents.length) return `<p class="empty">No page matches “${esc(state.filter)}”. Try a shorter word.</p>`;
  return ents.map((e) => `<p class="entry-loc">${esc(e.volume || "Pars Hiemalis")} · ${e.to ? `pages ${e.page}–${e.to}` : `page ${e.page}`}</p><div lang="la">${e.blocks ? blocksHTML(e.blocks, e.page) : setText(e.text)}</div>`).join("");
}

function setView(v, render = true) {
  state.view = v;
  segSet($("view-seg"), v);
  document.body.classList.toggle("front", v === "front");
  $("run-head").textContent = v === "front" ? "Front matter of the 1942 breviary" : `${HOURS.find((h) => h.key === state.hour).la} · ${$("day-title").textContent}`;
  if (render) (v === "office" ? renderOffice() : renderFront());
  if (render) scrollTo({ top: 0, behavior: "auto" });
  if (render && v === "front" && document.body.dataset.scene !== "hour") setScene("hour");
  updateHash();
}

/* ——— Settings ——— */
function segSet(seg, v) {
  seg.querySelectorAll("button").forEach((b) => b.setAttribute("aria-checked", String(b.dataset.v === v)));
  requestAnimationFrame(() => {
    const on = seg.querySelector(`[data-v="${v}"]`);
    if (!on || !on.offsetWidth) return;
    seg.style.setProperty("--sx", `${on.offsetLeft}px`);
    seg.style.setProperty("--sw", `${on.offsetWidth}px`);
  });
}
function wireSeg(seg, fn) {
  seg.addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) fn(b.dataset.v, b); });
  seg.addEventListener("keydown", (e) => {
    if (!["ArrowLeft", "ArrowRight"].includes(e.key)) return;
    const bs = [...seg.querySelectorAll("button")];
    const i = bs.findIndex((b) => b.getAttribute("aria-checked") === "true");
    const n = bs[(i + (e.key === "ArrowRight" ? 1 : bs.length - 1)) % bs.length];
    n.focus(); fn(n.dataset.v, n); e.preventDefault();
  });
}
function resolvedGround(pref) {
  return pref === "auto" ? (matchMedia("(prefers-color-scheme: dark)").matches ? "nox" : "dies") : pref;
}
function setGround(pref, from) {
  state.pref = pref;
  store.set("brv-ground", pref);
  segSet($("ground-seg"), pref);
  const next = resolvedGround(pref);
  const root = document.documentElement;
  root.dataset.pref = pref;
  if (root.dataset.ground === next) return;
  const swap = () => { root.dataset.ground = next; tint(); paintMode(); hz?.refresh(); };
  if (!document.startViewTransition) return swap();
  if (from) {
    const r = from.getBoundingClientRect();
    root.style.setProperty("--vx", `${r.left + r.width / 2}px`);
    root.style.setProperty("--vy", `${r.top + r.height / 2}px`);
  }
  root.classList.add("vt-ground");
  document.startViewTransition(swap).finished.finally(() => root.classList.remove("vt-ground"));
}
const _cv = document.createElement("canvas").getContext("2d");
function tint() {
  // the ground is a color-mix(); the browser chrome needs a plain colour
  const raw = getComputedStyle(document.body || document.documentElement).backgroundColor || getComputedStyle(document.documentElement).getPropertyValue("--ground");
  _cv.fillStyle = "#000"; _cv.fillStyle = raw.trim();
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute("content", _cv.fillStyle));
}
function paintMode() {
  const night = document.documentElement.dataset.ground !== "dies";
  $("mode-btn").setAttribute("aria-label", night ? "Switch to day" : "Switch to night");
  $("mode-btn").title = night ? "Day" : "Night";
}
function setSize(step) {
  // a step up or down from the size the screen chooses
  step = Math.max(-4, Math.min(8, Math.round(step)));
  state.size = step;
  store.set("brv-size-step", String(step));
  document.documentElement.style.setProperty("--read-adj", `${step}px`);
  $("size-out").textContent = step === 0 ? "Auto" : step > 0 ? `+${step}` : `−${-step}`;
  $("size-dec").disabled = step <= -4;
  $("size-inc").disabled = step >= 8;
}
function toggleFocus(force) {
  const on = typeof force === "boolean" ? force : !document.body.classList.contains("focus");
  document.body.classList.toggle("focus", on);
  $("focus-btn").setAttribute("aria-pressed", String(on));
  let x = document.querySelector(".focus-exit");
  if (!x) {
    x = document.createElement("button");
    x.className = "ib focus-exit";
    x.setAttribute("aria-label", "Leave choir focus");
    x.innerHTML = `<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M8 4v4H4M16 4v4h4M8 20v-4H4M16 20v-4h4"/></svg>`;
    x.addEventListener("click", () => toggleFocus(false));
    document.body.appendChild(x);
  }
  if (on) $("sheet").hidePopover?.();
}

/* ——— Scroll: running head, progress, parts ——— */
const barH = () => $("bar").getBoundingClientRect().height;
function progress() {
  const o = $("office");
  const top = o.getBoundingClientRect().top + scrollY - barH();
  const h = o.offsetHeight - innerHeight + barH();
  const p = h > 0 ? Math.min(1, Math.max(0, (scrollY - top) / h)) : 0;
  $("progress").style.setProperty("--p", p.toFixed(3));
}
let partsObs;
function watchParts() {
  partsObs?.disconnect();
  const links = [...document.querySelectorAll("#parts a")];
  if (!links.length) return;
  partsObs = new IntersectionObserver((ents) => {
    for (const en of ents) if (en.isIntersecting) {
      links.forEach((a) => a.setAttribute("aria-current", String(a.getAttribute("href") === `#${en.target.id}`)));
    }
  }, { rootMargin: `-${Math.round(barH() + 20)}px 0px -60% 0px` });
  document.querySelectorAll(".office .part, .office .sub").forEach((s) => partsObs.observe(s));
}

/* ——— Gestures: the finger moves the page 1:1, physics finishes it ——— */
const hourIdx = () => HOURS.findIndex((h) => h.key === state.hour);
function velocity(hist) {
  if (hist.length < 2) return 0;
  const [t0, v0] = hist[0], [t1, v1] = hist.at(-1);
  return t1 > t0 ? (v1 - v0) / (t1 - t0) : 0;
}
function wireSwipe() {
  const el = $("office");
  let g = null;
  const clear = () => { el.style.transition = ""; el.style.transform = ""; el.style.opacity = ""; };
  el.addEventListener("pointerdown", (e) => {
    if (e.pointerType !== "touch" || state.view !== "office" || e.target.closest("button, a, summary, input")) return;
    g = { id: e.pointerId, x: e.clientX, y: e.clientY, dir: null, dx: 0, hist: [[e.timeStamp, e.clientX]] };
  });
  el.addEventListener("pointermove", (e) => {
    if (!g || e.pointerId !== g.id) return;
    const dx = e.clientX - g.x, dy = e.clientY - g.y;
    if (!g.dir) {
      if (Math.hypot(dx, dy) < 10) return;
      g.dir = Math.abs(dx) > Math.abs(dy) * 1.4 ? "x" : "y";
      if (g.dir === "x") { try { el.setPointerCapture(e.pointerId); } catch { /* released */ } el.style.transition = "none"; }
    }
    if (g.dir !== "x") return;
    const i = hourIdx();
    const blocked = (dx > 0 && i === 0) || (dx < 0 && i === HOURS.length - 1);
    const d = blocked ? dx * 0.2 : dx; // rubber-band past the first and last Hour
    g.dx = dx; g.blocked = blocked;
    g.hist.push([e.timeStamp, e.clientX]); if (g.hist.length > 6) g.hist.shift();
    el.style.transform = `translate3d(${d.toFixed(1)}px,0,0)`;
    el.style.opacity = String(1 - Math.min(Math.abs(d) / 700, 0.3));
  });
  const end = async (e) => {
    if (!g || e.pointerId !== g.id) return;
    const s = g; g = null;
    if (s.dir !== "x") return;
    const v = velocity(s.hist);
    const go = !s.blocked && (Math.abs(s.dx) > Math.min(110, innerWidth * 0.28) || (Math.abs(v) > 0.45 && Math.abs(s.dx) > 24));
    if (!go) { // snap back quickly
      el.style.transition = "transform .26s var(--ease-out), opacity .26s var(--ease-out)";
      el.style.transform = ""; el.style.opacity = "";
      setTimeout(clear, 280);
      return;
    }
    const dir = s.dx < 0 ? 1 : -1;
    const ms = Math.max(120, Math.min(220, 160 / Math.max(Math.abs(v), 0.4)));
    el.style.transition = `transform ${ms}ms var(--ease-out), opacity ${ms}ms var(--ease-out)`;
    el.style.transform = `translate3d(${-dir * innerWidth * 0.45}px,0,0)`; el.style.opacity = "0";
    await new Promise((r) => setTimeout(r, ms));
    await openHour(HOURS[hourIdx() + dir].key, { animate: false, scroll: true, instant: true });
    el.style.transition = "none";
    el.style.transform = `translate3d(${dir * 36}px,0,0)`;
    void el.offsetWidth;
    el.style.transition = "transform .32s var(--ease-out), opacity .32s var(--ease-out)";
    el.style.transform = ""; el.style.opacity = "";
    setTimeout(clear, 340);
  };
  el.addEventListener("pointerup", end);
  el.addEventListener("pointercancel", (e) => { if (g && e.pointerId === g.id) { g = null; clear(); } });
}
function wireSheetDrag() {
  const sh = $("sheet");
  const phone = matchMedia("(max-width: 699px)");
  let g = null;
  sh.addEventListener("pointerdown", (e) => {
    if (!phone.matches || !e.target.closest(".sheet-grip, .sheet-h")) return;
    g = { id: e.pointerId, y: e.clientY, dy: 0, hist: [[e.timeStamp, e.clientY]] };
    try { sh.setPointerCapture(e.pointerId); } catch { /* released */ }
    sh.classList.add("dragging");
  });
  sh.addEventListener("pointermove", (e) => {
    if (!g || e.pointerId !== g.id) return;
    const dy = e.clientY - g.y;
    g.dy = dy; g.hist.push([e.timeStamp, e.clientY]); if (g.hist.length > 6) g.hist.shift();
    sh.style.transform = `translateY(${(dy < 0 ? dy * 0.2 : dy).toFixed(1)}px)`;
  });
  const end = (e) => {
    if (!g || e.pointerId !== g.id) return;
    const s = g; g = null;
    sh.classList.remove("dragging");
    const v = velocity(s.hist);
    const ease = "cubic-bezier(.32,.72,0,1)";
    if (s.dy > sh.offsetHeight * 0.32 || (v > 0.5 && s.dy > 16)) {
      sh.style.transition = `transform .28s ${ease}`;
      sh.style.transform = "translateY(105%)";
      setTimeout(() => { sh.hidePopover?.(); sh.style.transition = ""; sh.style.transform = ""; }, 290);
    } else {
      sh.style.transition = `transform .26s ${ease}`;
      sh.style.transform = "";
      setTimeout(() => { sh.style.transition = ""; }, 280);
    }
  };
  sh.addEventListener("pointerup", end);
  sh.addEventListener("pointercancel", end);
}

/* ——— Comfort: keep the screen awake, pick up where you stopped ——— */
let wake = null;
async function setAwake(on) {
  const btn = $("awake-btn");
  if (on) {
    try {
      wake = await navigator.wakeLock.request("screen");
      wake.addEventListener("release", () => { wake = null; });
    } catch { on = false; }
  } else if (wake) { await wake.release().catch(() => {}); wake = null; }
  store.set("brv-awake", on ? "1" : "0");
  btn.setAttribute("aria-pressed", String(on));
}
const placeKey = () => `${state.date}/${state.hour}`;
function readPlaces() { try { return JSON.parse(store.get("brv-place", "{}")) || {}; } catch { return {}; } }
function savePlace() {
  if (state.view !== "office") return;
  const top = $("office").getBoundingClientRect().top;
  const y = Math.round(-top + barH() + 20);
  const p = readPlaces();
  if (y > 300) p[placeKey()] = { y, t: Date.now() }; else delete p[placeKey()];
  const keep = Object.entries(p).sort((a, b) => b[1].t - a[1].t).slice(0, 24);
  store.set("brv-place", JSON.stringify(Object.fromEntries(keep)));
}
function offerResume() {
  const p = readPlaces()[placeKey()];
  const head = document.querySelector(".hour-open");
  if (!p || !head || isPrayed(state.date, state.hour)) return;
  const b = document.createElement("button");
  b.className = "pill resume";
  b.textContent = "Continue where you stopped";
  b.addEventListener("click", () => {
    const top = $("office").getBoundingClientRect().top + scrollY + p.y - barH() - 20;
    scrollTo({ top, behavior: reduced.matches ? "auto" : "smooth" });
    b.remove();
  });
  head.appendChild(b);
}

function syncEditionUI() {
  document.body.dataset.edition = state.edition;
  document.querySelectorAll("#ed-bar button[data-ed]").forEach((b) => {
    const active = b.dataset.ed === state.edition;
    b.setAttribute("aria-checked", String(active));
    b.classList.toggle("on", active);
  });
  if ($("ed-seg")) segSet($("ed-seg"), state.edition);
}
function setEdition(ed) {
  if (!["1942", "1954", "compare"].includes(ed)) return;
  state.edition = ed;
  store.set("brv-edition", ed);
  syncEditionUI();
  if (state.view === "office" && state.date) renderOffice();
}

/* ——— Start ——— */
async function init() {
  const t0 = performance.now();
  hz = createHorarium({ root: $("hz"), hours: HOURS, reduced, onOpen: (k) => enterHour(k), onHover: () => paintPray(), onLive: () => paintPray() });
  $("pray-btn").addEventListener("click", () => enterHour(hz.selected()));
  $("back-dash").addEventListener("click", leaveHour);
  document.querySelectorAll("#ed-bar button[data-ed]").forEach((b) => b.addEventListener("click", () => setEdition(b.dataset.ed)));
  syncEditionUI();
  if (document.fullscreenEnabled) {
    const fs = $("fs-btn"); fs.hidden = false;
    fs.addEventListener("click", () => (document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen()).catch(() => {}));
    document.addEventListener("fullscreenchange", () => fs.setAttribute("aria-pressed", String(!!document.fullscreenElement)));
  }
  segSet($("ground-seg"), state.pref);
  wireSeg($("ground-seg"), (v, b) => setGround(v, b));
  if ($("ed-seg")) { segSet($("ed-seg"), state.edition); wireSeg($("ed-seg"), (v) => { setEdition(v); $("sheet").hidePopover?.(); }); }
  wireSeg($("view-seg"), (v) => { if (v !== state.view) { setView(v); $("sheet").hidePopover?.(); } });
  setSize(state.size);
  $("size-dec").addEventListener("click", () => setSize(state.size - 1));
  $("size-inc").addEventListener("click", () => setSize(state.size + 1));
  $("focus-btn").addEventListener("click", () => toggleFocus());
  if ("wakeLock" in navigator) {
    $("awake-btn").hidden = false;
    $("awake-btn").addEventListener("click", () => setAwake($("awake-btn").getAttribute("aria-pressed") !== "true"));
    if (store.get("brv-awake", "0") === "1") setAwake(true);
    document.addEventListener("visibilitychange", () => {
      if (document.visibilityState === "visible" && store.get("brv-awake", "0") === "1" && !wake) setAwake(true);
    });
  }
  wireSwipe();
  wireSheetDrag();
  $("print-btn").addEventListener("click", () => { $("sheet").hidePopover?.(); setTimeout(() => print(), 350); });
  const sheet = $("sheet");
  sheet.addEventListener("toggle", (e) => {
    $("set-btn").setAttribute("aria-expanded", String(e.newState === "open"));
    if (e.newState === "open") { segSet($("ground-seg"), state.pref); segSet($("view-seg"), state.view); if ($("ed-seg")) segSet($("ed-seg"), state.edition); }
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (state.pref === "auto") setGround("auto"); });

  // only the calendar is needed to open the dashboard; what the Hours need comes in behind it
  textsReady = Promise.all([
    getJSON("data/psalter_full.json"), getJSON("data/ordinary_prayers.json"),
    getJSON("data/office_texts.json"), getJSON("data/rubrics.json"), getJSON("data/manifest.json"),
  ]).then(([psalter, ordinary, texts, rubrics, manifest]) => {
    state.psalter = psalter; state.ordinary = ordinary; state.texts = texts; state.rubrics = rubrics || {}; state.manifest = manifest;
    try { paintColophon(); } catch { /* the colophon is decoration; the Office must not wait on it */ }
  }).catch(() => {});
  const cal = await getJSON("data/calendar/index.json");
  state.rubrics = state.rubrics || {};
  state.index = cal || { years: [] };
  state.first = state.index.first; state.last = state.index.last;

  const [hd, hh] = decodeURIComponent(location.hash.slice(1)).split("/");
  const today = todayISO();
  state.date = clampDate(/^\d{4}-\d{2}-\d{2}$/.test(hd || "") ? hd : today);
  state.hour = HOURS.some((h) => h.key === hh) ? hh : (state.date === today ? dueHour() : store.get("brv-hour", "Lauds"));
  await ensureYear(state.date);
  ensureYear(shift(state.date, 21));
  if (hd === "front") state.view = "front";

  const di = $("date-input");
  if (state.first) { di.min = state.first; di.max = state.last; }
  di.addEventListener("change", () => di.value && goDate(di.value));
  di.addEventListener("click", () => { try { di.showPicker?.(); } catch { /* not allowed here */ } });
  $("prev-day").addEventListener("click", () => goDate(shift(state.date, -1)));
  $("next-day").addEventListener("click", () => goDate(shift(state.date, 1)));
  $("today-btn").addEventListener("click", () => goDate(todayISO()));
  $("now-btn").addEventListener("click", async () => { if (state.date !== todayISO()) await goDate(todayISO()); hz.setLive(true); paintPray(); });
  $("mode-btn").addEventListener("click", (e) => setGround(document.documentElement.dataset.ground === "dies" ? "nox" : "dies", e.currentTarget));

  function paintColophon() {
    const manifest = state.manifest;
    if (!manifest || !state.first) return;   // both the texts and the calendar must be in
    const n = (x) => Number(x).toLocaleString("en-GB");
    $("colophon-text").textContent = `Breviarium Romanum, 1942, in ${manifest.total_volumes} volumes: ${n(manifest.total_pages)} pages and ${n(manifest.total_words)} words, each page checked against the scan.`;
    $("sheet-note").textContent = `Texts from the 1942 Roman Breviary. The calendar covers ${fmtLong(state.first)} to ${fmtLong(state.last)}, set by ordotools and checked against the Tabula Paschalis of the 1942 Breviary${state.index.correlation ? ` (${state.index.correlation.tabula_paschalis.pct}% of Easter dates and their anchors agree)` : ""}. Swipe the text sideways to move between Hours. Prayed Hours are kept on this device only.`;
  }
  paintColophon();

  tint();
  paintMode();
  paintDay();
  const startScene = hh || hd === "front" ? "hour" : "dash";
  if (state.view === "front") { segSet($("view-seg"), "front"); await renderFront(false); }
  else if (startScene === "hour") await renderOffice({ animate: false });
  // the seal breathes until the breviary is open, then the dashboard fades in slowly
  // the seal shows only while something is actually loading (fonts are preloaded; never wait long)
  await Promise.race([document.fonts?.ready, new Promise((r) => setTimeout(r, 450))]);
  document.body.dataset.scene = startScene;
  $("bar").classList.toggle("run", startScene === "hour");
  if (startScene === "dash") {
    document.body.classList.add("revealing");
    setTimeout(() => document.body.classList.remove("revealing"), 1000);
    hz.start(); paintStations();
    if (state.date === todayISO() && !hh) { state.follow = true; hz.setLive(true); }
    hz.reveal(state.hour); paintPray();
  }
  const idle = window.requestIdleCallback || ((f) => setTimeout(f, 600));
  idle(() => { officeMonth(state.date); }, { timeout: 2500 });
  $("loader").classList.add("out");
  setTimeout(() => $("loader").remove(), 600);
  updateHash();

  // follow the address: shared links, back and forward
  addEventListener("hashchange", () => {
    const [d2, h2] = decodeURIComponent(location.hash.slice(1)).split("/");
    if (d2 === "front") { if (state.view !== "front") setView("front"); if (document.body.dataset.scene !== "hour") setScene("hour"); return; }
    const scene = document.body.dataset.scene;
    (async () => {
      if (/^\d{4}-\d{2}-\d{2}$/.test(d2 || "") && clampDate(d2) !== state.date) await goDate(d2);
      if (HOURS.some((h) => h.key === h2)) {
        if (scene === "hour" && h2 !== state.hour) openHour(h2);
        else if (scene !== "hour") enterHour(h2, { push: false });
      } else if (scene === "hour") setScene("dash", { back: true });
    })();
  });

  let raf = 0, lastY = scrollY;
  addEventListener("scroll", () => {
    if (raf) return;
    raf = requestAnimationFrame(() => {
      raf = 0; progress();
      clearTimeout(savePlace.t); savePlace.t = setTimeout(savePlace, 500);
      if (document.body.classList.contains("focus")) $("bar").classList.toggle("peek", scrollY < lastY - 4);
      lastY = scrollY;
    });
  }, { passive: true });
  // keep time: the due Hour, the mark of now and the offered Office follow the clock;
  // past midnight a reader who was on today moves to the new day
  const sync = () => {
    if (state.follow && state.date !== todayISO() && todayISO() <= state.last) { goDate(todayISO(), { animate: false }); return; }
    if (state.date === todayISO() && document.body.dataset.scene === "dash") { paintStations(); paintPray(); }
  };
  setInterval(sync, 20000);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") sync(); });
  stripInit();

  addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || ["INPUT", "SELECT", "TEXTAREA"].includes(e.target?.tagName)) return;
    if (e.key === "ArrowLeft") goDate(shift(state.date, -1), { animate: false });
    else if (e.key === "ArrowRight") goDate(shift(state.date, 1), { animate: false });
    else if (e.key >= "1" && e.key <= "8") {
      const k = HOURS[+e.key - 1].key;
      if (document.body.dataset.scene === "hour") openHour(k, { animate: false }); else enterHour(k);
    }
    else if (e.key === "Escape" && document.body.dataset.scene === "hour" && !document.body.classList.contains("focus")) leaveHour();
    else if (e.key.toLowerCase() === "p" && state.view === "office" && document.body.dataset.scene === "hour") togglePrayed();
    else if (e.key.toLowerCase() === "f") toggleFocus();
    else if (e.key === "Escape" && document.body.classList.contains("focus")) toggleFocus(false);
  });
}

// whatever happens, never leave the reader on the seal without a way on
init().catch((err) => {
  console.error("Breviary: start-up failed", err);
  window.__brvFailed?.(err);
});
