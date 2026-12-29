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
  size: parseFloat(store.get("brv-size", "0")) || 0,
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

async function buildOffice() {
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

  const pool = (seasonal?.length ? seasonal : psalterPages) || [];
  let sources = "";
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
    ${ordoHTML(H.key)}
    ${parts.map((p) => p.html).join("")}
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

/* ——— The dial ——— */
const SVGNS = "http://www.w3.org/2000/svg";
function geometry() {
  const W = $("dial").clientWidth;
  const R = Math.max(118, Math.min(W / 2 - (W < 700 ? 30 : 56), 280));
  const cy = R + 30;
  const H = cy + 8;
  return { W, R, cx: W / 2, cy, H };
}
const A0 = 163, SPAN = 146;
const angleOf = (i) => Math.PI * (A0 - i * (SPAN / 7)) / 180;
const pt = (g, a, r) => [g.cx + r * Math.cos(a), g.cy - r * Math.sin(a)];
function arcPath(g, r, a0, a1) {
  const [x0, y0] = pt(g, a0, r), [x1, y1] = pt(g, a1, r);
  return `M${x0.toFixed(1)} ${y0.toFixed(1)}A${r} ${r} 0 ${a0 - a1 > Math.PI ? 1 : 0} 1 ${x1.toFixed(1)} ${y1.toFixed(1)}`;
}
function nowAngle(t = nowHours()) {
  const A = HOURS.map((_, i) => angleOf(i));
  if (t < HOURS[0].at) return Math.PI - (Math.PI - A[0]) * (t / HOURS[0].at);
  for (let i = 0; i < HOURS.length - 1; i++) {
    if (t < HOURS[i + 1].at) return A[i] + (A[i + 1] - A[i]) * ((t - HOURS[i].at) / (HOURS[i + 1].at - HOURS[i].at));
  }
  const last = HOURS.at(-1).at;
  return A.at(-1) * (1 - (t - last) / (24 - last));
}

function drawDial(animate) {
  const g = geometry(); state.geo = g;
  $("dial").style.setProperty("--dial-h", `${g.H}px`);
  const svg = $("dial-face");
  svg.setAttribute("viewBox", `0 0 ${g.W} ${g.H}`);
  const isToday = state.date === todayISO();
  const t = nowHours();
  const na = nowAngle(t);
  const night = t < 6 || t >= 18;
  const parts = [];
  parts.push(`<defs><radialGradient id="enamel" cx="50%" cy="100%" r="100%"><stop offset="0" stop-color="var(--face-1)"/><stop offset="1" stop-color="var(--face-2)"/></radialGradient>
    <radialGradient id="sun" cx="38%" cy="32%" r="70%"><stop offset="0" stop-color="var(--sun-1)"/><stop offset="1" stop-color="var(--sun-2)"/></radialGradient></defs>`);
  parts.push(`<path class="face" d="M${g.cx - g.R - 14} ${g.cy}A${g.R + 14} ${g.R + 14} 0 0 1 ${g.cx + g.R + 14} ${g.cy}Z"/>`);
  // stars: a fixed, seeded sky (visible only on the night ground)
  let seed = 7;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let i = 0; i < 42; i++) {
    const a = Math.PI * (0.03 + rnd() * 0.94), r = g.R * (0.66 + rnd() * 0.28);
    const [x, y] = pt(g, a, r);
    const tw = rnd() < 0.4 ? " tw" : "";
    parts.push(`<circle class="star${tw}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${(0.5 + rnd() * 0.9).toFixed(2)}" style="--o:${(0.25 + rnd() * 0.55).toFixed(2)};--t:${(5 + rnd() * 6).toFixed(1)}s"/>`);
  }
  const outer = 2 * Math.PI * (g.R + 22) / 2;
  parts.push(`<path class="frame" d="${arcPath(g, g.R + 18, Math.PI, 0)}" style="stroke-dasharray:${outer};--len:${outer}"/>`);
  parts.push(`<path class="frame" d="${arcPath(g, g.R + 22, Math.PI, 0)}" style="stroke-dasharray:${outer};--len:${outer}"/>`);
  parts.push(`<line class="horizon" x1="0" y1="${g.cy}" x2="${g.W}" y2="${g.cy}"/>`);
  parts.push(`<path class="ring" d="${arcPath(g, g.R, Math.PI, 0)}"/>`);
  parts.push(`<path class="sub" d="${arcPath(g, g.R * 0.6, Math.PI, 0)}"/>`);
  // chapter ticks: three between each pair of Hours
  for (let i = 0; i < HOURS.length; i++) {
    for (let k = 0; k < 4; k++) {
      if (i === HOURS.length - 1 && k) break;
      const a = angleOf(i) - k * (SPAN / 7) * Math.PI / 180 / 4;
      if (k === 0) continue;
      const [x0, y0] = pt(g, a, g.R + 8), [x1, y1] = pt(g, a, g.R + 12);
      parts.push(`<line class="tick" x1="${x0.toFixed(1)}" y1="${y0.toFixed(1)}" x2="${x1.toFixed(1)}" y2="${y1.toFixed(1)}"/>`);
    }
  }
  if (isToday) {
    const done = arcPath(g, g.R, Math.PI, Math.max(na, 0.0001));
    const len = g.R * (Math.PI - na);
    parts.push(`<path class="done" d="${done}" style="stroke-dasharray:${len + 2};--len:${len + 2}"/>`);
    const track = g.R * 0.79;
    const [sx, sy] = pt(g, na, g.R * 0.6);
    const [bx, by] = pt(g, na, track - 10);
    parts.push(`<line class="shadow" x1="${sx.toFixed(1)}" y1="${sy.toFixed(1)}" x2="${bx.toFixed(1)}" y2="${by.toFixed(1)}"/>`);
    const [ox, oy] = pt(g, na, track);
    parts.push(night
      ? `<g class="bead"><circle cx="${ox.toFixed(1)}" cy="${oy.toFixed(1)}" r="7.5" fill="url(#sun)"/><circle cx="${(ox + 3).toFixed(1)}" cy="${(oy - 2).toFixed(1)}" r="6.4" fill="var(--face-2)"/></g>`
      : `<g class="bead"><circle cx="${ox.toFixed(1)}" cy="${oy.toFixed(1)}" r="8" fill="url(#sun)"/></g>`);
  }
  svg.innerHTML = parts.join("");
  svg.classList.toggle("drawn", !!animate && !reduced.matches);
  placeStations(g);
  const seal = $("dial-seal");
  seal.style.setProperty("--ss", `${Math.round(g.R * 0.56)}px`);
  seal.style.setProperty("--sx", `${g.cx.toFixed(1)}px`);
  seal.style.setProperty("--sy", `${(g.cy - g.R * 0.31).toFixed(1)}px`);
}

function buildStations() {
  const wrap = $("stations");
  wrap.innerHTML = HOURS.map((h, i) => `<button class="st" data-h="${h.key}" data-i="${i}" title="${h.key}"><span class="st-disc"><b>${h.init}</b></span><span class="st-l">${h.key}</span></button>`).join("");
  wrap.addEventListener("click", (e) => {
    const b = e.target.closest(".st");
    if (b) openHour(b.dataset.h);
  });
}
function placeStations(g) {
  document.querySelectorAll(".st").forEach((b) => {
    const [x, y] = pt(g, angleOf(+b.dataset.i), g.R);
    b.style.setProperty("--x", `${x.toFixed(1)}px`);
    b.style.setProperty("--y", `${y.toFixed(1)}px`);
  });
  moveLens(true);
}
function paintStations() {
  const isToday = state.date === todayISO();
  const due = isToday ? dueHour() : null;
  document.querySelectorAll(".st").forEach((b) => {
    const h = b.dataset.h;
    const cur = h === state.hour, pr = isPrayed(state.date, h), du = h === due;
    b.setAttribute("aria-current", cur ? "true" : "false");
    b.classList.toggle("prayed", pr);
    b.classList.toggle("due", du && !pr);
    b.setAttribute("aria-label", `${h}${pr ? ", prayed" : ""}${du ? ", due now" : ""}${cur ? ", open" : ""}`);
  });
}
function moveLens(instant) {
  const g = state.geo; if (!g) return;
  const i = HOURS.findIndex((h) => h.key === state.hour);
  const [x, y] = pt(g, angleOf(i), g.R);
  const lens = $("lens");
  lens.classList.toggle("instant", !!instant);
  lens.style.setProperty("--x", `${x.toFixed(1)}px`);
  lens.style.setProperty("--y", `${y.toFixed(1)}px`);
  lens.classList.add("on");
}
function ripple(h) {
  if (reduced.matches) return;
  const b = document.querySelector(`.st[data-h="${h}"]`);
  if (!b) return;
  const r = document.createElement("span");
  r.className = "rip";
  b.appendChild(r);
  r.addEventListener("animationend", () => r.remove());
}
function paintCentre(animate) {
  const H = HOURS.find((h) => h.key === state.hour);
  const due = state.date === todayISO() && dueHour() === H.key;
  const c = $("dial-centre");
  c.innerHTML = `<span class="dc-la" lang="la">${H.la}</span><span class="dc-en">${H.key}${due ? " · due now" : ""}</span>`;
  if (animate && !reduced.matches) { c.classList.remove("swap"); void c.offsetWidth; c.classList.add("swap"); }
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
  $("day-coms").textContent = coms.length ? `Com. ${coms.join("; ")}` : "";
  const roll = $("date-roll");
  $("date-text").textContent = fmtDate(state.date);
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
    $("parts").innerHTML = parts.map((p) => `<li><a href="#${p.id}">${esc(p.title)}</a></li>`).join("");
    $("prayed-btn")?.addEventListener("click", togglePrayed);
    $("next-hour")?.addEventListener("click", () => {
      const i = HOURS.findIndex((h) => h.key === state.hour);
      openHour(HOURS[i + 1].key, { scroll: true });
    });
    watchParts();
    $("office").querySelector("details.ordo")?.addEventListener("toggle", (e) => store.set("brv-ordo", e.target.open ? "open" : "closed"));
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
  if (animate) transition(() => paintDay(dir)); else paintDay();
  drawDial(false);
  paintStations(); paintCentre(animate);
  if (state.view === "office") renderOffice({ animate });
  updateHash();
}

function updateHash() {
  const h = state.view === "office" ? `#${state.date}/${state.hour}` : "#front";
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
    const ents = (sec.entries || []).filter((e) => !q || e.text.toLowerCase().includes(q));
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
      $("entries").innerHTML = entriesHTML((sec.entries || []).filter((e) => !q || e.text.toLowerCase().includes(q)));
    });
  };
  await (animate ? transition(apply) : apply());
}
function entriesHTML(ents) {
  if (!ents.length) return `<p class="empty">No page matches “${esc(state.filter)}”. Try a shorter word.</p>`;
  return ents.map((e) => `<p class="entry-loc">${e.volume ? `${esc(e.volume)} · page ${e.page}` : `Pars Hiemalis · page ${e.page}`}</p><div lang="la">${setText(e.text)}</div>`).join("");
}

function setView(v, render = true) {
  state.view = v;
  segSet($("view-seg"), v);
  document.body.classList.toggle("front", v === "front");
  $("run-head").textContent = v === "front" ? "Front matter of the 1942 breviary" : `${HOURS.find((h) => h.key === state.hour).la} · ${$("day-title").textContent}`;
  if (render) (v === "office" ? renderOffice() : renderFront());
  if (render) scrollTo({ top: 0, behavior: "auto" });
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
  const swap = () => { root.dataset.ground = next; tint(); };
  if (!document.startViewTransition) return swap();
  if (from) {
    const r = from.getBoundingClientRect();
    root.style.setProperty("--vx", `${r.left + r.width / 2}px`);
    root.style.setProperty("--vy", `${r.top + r.height / 2}px`);
  }
  root.classList.add("vt-ground");
  document.startViewTransition(swap).finished.finally(() => root.classList.remove("vt-ground"));
}
function tint() {
  const bg = getComputedStyle(document.documentElement).getPropertyValue("--ground").trim();
  document.querySelectorAll('meta[name="theme-color"]').forEach((m) => m.setAttribute("content", bg));
}
function setSize(px) {
  px = Math.max(16, Math.min(25, Math.round(px)));
  state.size = px;
  store.set("brv-size", String(px));
  document.documentElement.style.setProperty("--read", `${px}px`);
  $("size-out").textContent = px;
  $("size-dec").disabled = px <= 16;
  $("size-inc").disabled = px >= 25;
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
  document.querySelectorAll(".office .part").forEach((s) => partsObs.observe(s));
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

/* ——— Start ——— */
async function init() {
  buildStations();
  segSet($("ground-seg"), state.pref);
  wireSeg($("ground-seg"), (v, b) => setGround(v, b));
  wireSeg($("view-seg"), (v) => { if (v !== state.view) { setView(v); $("sheet").hidePopover?.(); } });
  setSize(state.size || parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--read")) || 19);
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
    if (e.newState === "open") { segSet($("ground-seg"), state.pref); segSet($("view-seg"), state.view); }
  });
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (state.pref === "auto") setGround("auto"); });

  const [cal, psalter, ordinary, manifest, texts, rubrics] = await Promise.all([
    getJSON("data/calendar/index.json"), getJSON("data/psalter_full.json"),
    getJSON("data/ordinary_prayers.json"), getJSON("data/manifest.json"),
    getJSON("data/office_texts.json"), getJSON("data/rubrics.json"),
  ]);
  state.texts = texts; state.rubrics = rubrics || {};
  state.index = cal || { years: [] };
  state.first = state.index.first; state.last = state.index.last;
  state.psalter = psalter; state.ordinary = ordinary; state.manifest = manifest;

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
  $("today-btn").addEventListener("click", () => { goDate(today); if (state.date === today) openHour(dueHour()); });

  if (manifest) {
    const n = (x) => Number(x).toLocaleString("en-GB");
    $("colophon-text").textContent = `Breviarium Romanum, 1942, in ${manifest.total_volumes} volumes: ${n(manifest.total_pages)} pages and ${n(manifest.total_words)} words, each page checked against the scan.`;
    $("sheet-note").textContent = `Texts from the 1942 Roman Breviary. The calendar covers ${fmtLong(state.first)} to ${fmtLong(state.last)}, set by ordotools and checked against the Tabula Paschalis of the 1942 Breviary${state.index.correlation ? ` (${state.index.correlation.tabula_paschalis.pct}% of Easter dates and their anchors agree)` : ""}. Swipe the text sideways to move between Hours. Prayed Hours are kept on this device only.`;
  }

  tint();
  paintDay();
  drawDial(true);
  paintStations(); paintCentre(false); moveLens(true);
  if (state.view === "front") { segSet($("view-seg"), "front"); await renderFront(false); }
  else await renderOffice({ animate: false });
  updateHash();

  // follow the address: shared links, back and forward
  addEventListener("hashchange", () => {
    const [d2, h2] = decodeURIComponent(location.hash.slice(1)).split("/");
    if (d2 === "front") { if (state.view !== "front") setView("front"); return; }
    if (/^\d{4}-\d{2}-\d{2}$/.test(d2 || "") && clampDate(d2) !== state.date) {
      if (HOURS.some((h) => h.key === h2)) { state.hour = h2; paintStations(); moveLens(true); }
      goDate(d2);
    } else if (HOURS.some((h) => h.key === h2) && h2 !== state.hour) openHour(h2);
  });

  // running head once the dial has scrolled away
  new IntersectionObserver(([en]) => {
    $("bar").classList.toggle("run", !en.isIntersecting);
    $("run-head").setAttribute("aria-hidden", String(en.isIntersecting));
  }, { rootMargin: `-${Math.round(barH())}px 0px 0px 0px` }).observe($("dial"));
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
  new ResizeObserver(() => drawDial(false)).observe($("dial"));
  // keep the sun honest: redraw every minute while today is open
  setInterval(() => { if (state.date === todayISO()) { drawDial(false); paintStations(); } }, 60000);

  addEventListener("keydown", (e) => {
    if (e.metaKey || e.ctrlKey || e.altKey || ["INPUT", "SELECT", "TEXTAREA"].includes(e.target?.tagName)) return;
    if (e.key === "ArrowLeft") goDate(shift(state.date, -1), { animate: false });
    else if (e.key === "ArrowRight") goDate(shift(state.date, 1), { animate: false });
    else if (e.key >= "1" && e.key <= "8") openHour(HOURS[+e.key - 1].key, { animate: false });
    else if (e.key.toLowerCase() === "p" && state.view === "office") togglePrayed();
    else if (e.key.toLowerCase() === "f") toggleFocus();
    else if (e.key === "Escape" && document.body.classList.contains("focus")) toggleFocus(false);
  });
}

init();
