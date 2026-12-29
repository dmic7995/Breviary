const HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"];

const COLOR_MAP = {
  white: "#efe6d5",
  red: "#e05a5d",
  green: "#6eb884",
  violet: "#9b7bd6",
  black: "#55504a",
  rose: "#e898a8",
};

const WEEKDAY_KEYS = ["Dominica", "Feria II", "Feria III", "Feria IV", "Feria V", "Feria VI", "Sabbato"];

const state = {
  mode: "hours",
  calendar: {},
  sections: [],
  psalter: null,
  ordinary: null,
  currentDate: "2026-12-28",
  currentHour: "Prime",
  currentSectionId: "bulls",
  sectionFilter: "",
  focusMode: false,
  theme: localStorage.getItem("breviary-theme") || "vellum",
  fontSize: parseFloat(localStorage.getItem("breviary-font-size") || "17.5"),
  prayedMap: JSON.parse(localStorage.getItem("breviary-prayed") || "{}"),
};

const el = (id) => document.getElementById(id);

function esc(s) {
  return (s || "").replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;");
}

function formatLiturgicalText(raw) {
  return esc(raw)
    .split(/\n{2,}/)
    .map((para) => {
      const lines = para.split("\n");
      // Format versicle/response lines into a two-column choir grid
      if (lines.some((l) => /^(℣\.|℟\.)\s+/.test(l.trim()))) {
        return lines
          .map((ln) => {
            const m = ln.trim().match(/^(℣\.|℟\.)\s+(.*)$/);
            if (m) {
              return `<div class="versicle-row"><span class="versicle-glyph">${m[1]}</span><span>${m[2].replace(/\*/g, '<span class="rubric-mark">*</span>')}</span></div>`;
            }
            const out = ln
              .replace(/(Ant\.|Capítulum|Orémus\.|Amen\.)/g, '<span class="rubric-mark">$1</span>')
              .replace(/\*/g, '<span class="rubric-mark">*</span>');
            return `<p>${out}</p>`;
          })
          .join("");
      }
      const joined = lines
        .map((ln) =>
          ln
            .replace(/(℣\.|℟\.|Ant\.|Capítulum|Orémus\.|Amen\.)/g, '<span class="rubric-mark">$1</span>')
            .replace(/\*/g, '<span class="rubric-mark">*</span>')
        )
        .join("<br>");
      return `<p>${joined}</p>`;
    })
    .join("");
}

function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("breviary-theme", theme);
  const sel = el("theme-select");
  if (sel) sel.value = theme;
}

function applyFontSize(px) {
  const clamped = Math.min(22, Math.max(14, px));
  state.fontSize = clamped;
  document.documentElement.style.setProperty("--reader-size", `${clamped}px`);
  localStorage.setItem("breviary-font-size", String(clamped));
}

function toggleFocusMode() {
  state.focusMode = !state.focusMode;
  document.body.classList.toggle("choir-focus", state.focusMode);
  const btn = el("focus-btn");
  btn.classList.toggle("is-active", state.focusMode);
  btn.setAttribute("aria-pressed", String(state.focusMode));
  btn.textContent = state.focusMode ? "Exit Focus" : "Focus";
}

function shiftDate(iso, delta) {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + delta);
  return d.toISOString().slice(0, 10);
}

function getWeekdayKey(iso) {
  const d = new Date(`${iso}T12:00:00Z`);
  return WEEKDAY_KEYS[d.getUTCDay()];
}

function isHourPrayed(date, hour) {
  return Boolean(state.prayedMap[date]?.[hour]);
}

function toggleHourPrayed() {
  const d = state.currentDate;
  const h = state.currentHour;
  if (!state.prayedMap[d]) state.prayedMap[d] = {};
  state.prayedMap[d][h] = !state.prayedMap[d][h];
  localStorage.setItem("breviary-prayed", JSON.stringify(state.prayedMap));

  const btn = el("mark-prayed-btn");
  btn.classList.remove("pulse");
  void btn.offsetWidth;
  btn.classList.add("pulse");
  updatePrayedUI();
  renderRail();
}

function updatePrayedUI() {
  const d = state.currentDate;
  const count = HOURS.filter((h) => isHourPrayed(d, h)).length;
  el("prayed-counter").textContent = `${count}/8 Hours`;
  const prayed = isHourPrayed(d, state.currentHour);
  const btn = el("mark-prayed-btn");
  btn.classList.toggle("is-prayed", prayed);
  btn.setAttribute("aria-pressed", String(prayed));
  btn.textContent = prayed ? "✓ Hour Prayed" : "Mark Hour Prayed";
}

function rebuildToC() {
  const toc = el("toc-list");
  toc.innerHTML = "";
  const cards = Array.from(document.querySelectorAll("#reading-column .office-card"));
  cards.forEach((card, idx) => {
    const id = `sec-${idx}`;
    card.id = id;
    const title = card.querySelector(".card-title")?.textContent || `Part ${idx + 1}`;
    const btn = document.createElement("button");
    btn.className = `toc-link${idx === 0 ? " active" : ""}`;
    btn.textContent = title;
    btn.onclick = () => {
      card.scrollIntoView({ behavior: "smooth", block: "start" });
      toc.querySelectorAll(".toc-link").forEach((x) => x.classList.remove("active"));
      btn.classList.add("active");
    };
    toc.appendChild(btn);
  });
}

function wirePointerSpotlight() {
  if (!window.matchMedia("(hover: hover) and (pointer: fine)").matches) return;
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;
  document.querySelectorAll("#reading-column .office-card").forEach((card) => {
    let raf = 0;
    card.addEventListener("pointermove", (e) => {
      if (raf) return;
      raf = requestAnimationFrame(() => {
        raf = 0;
        const r = card.getBoundingClientRect();
        card.style.setProperty("--lg-x", `${e.clientX - r.left}px`);
        card.style.setProperty("--lg-y", `${e.clientY - r.top}px`);
      });
    });
  });
}

function swapReadingHTML(html) {
  const col = el("reading-column");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finish = () => {
    rebuildToC();
    wirePointerSpotlight();
    window.scrollTo({ top: 0, behavior: reduced ? "auto" : "smooth" });
  };
  if (!reduced && document.startViewTransition) {
    const vt = document.startViewTransition(() => {
      col.innerHTML = html;
    });
    vt.finished.then(finish).catch(finish);
    return;
  }
  col.innerHTML = html;
  if (!reduced && col.animate) {
    col.animate(
      [
        { opacity: 0, transform: "translateY(4px)" },
        { opacity: 1, transform: "translateY(0)" },
      ],
      { duration: 200, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }
    );
  }
  finish();
}

function setMode(mode) {
  state.mode = mode;
  el("mode-hours").classList.toggle("active", mode === "hours");
  el("mode-hours").setAttribute("aria-selected", String(mode === "hours"));
  el("mode-sections").classList.toggle("active", mode === "sections");
  el("mode-sections").setAttribute("aria-selected", String(mode === "sections"));
  el("date-nav").style.display = mode === "hours" ? "inline-flex" : "none";
  el("feast-banner").style.display = mode === "hours" ? "flex" : "none";
  el("search-wrap").style.display = mode === "sections" ? "inline-flex" : "none";
  renderRail();
  if (mode === "hours") renderOffice();
  else renderSection();
}

function renderRail() {
  const rail = el("hours-rail");
  rail.innerHTML = "";
  if (state.mode === "hours") {
    for (const h of HOURS) {
      const btn = document.createElement("button");
      const active = h === state.currentHour;
      const done = isHourPrayed(state.currentDate, h);
      btn.className = `hour-pill${active ? " active" : ""}`;
      btn.innerHTML = done ? `<span class="check-dot" aria-hidden="true"></span>${h}` : h;
      btn.onclick = () => {
        if (state.currentHour === h) return;
        state.currentHour = h;
        renderRail();
        updatePrayedUI();
        renderOffice();
      };
      rail.appendChild(btn);
    }
  } else {
    for (const sec of state.sections) {
      const btn = document.createElement("button");
      btn.className = `hour-pill${sec.id === state.currentSectionId ? " active" : ""}`;
      btn.textContent = sec.title;
      btn.onclick = () => {
        if (state.currentSectionId === sec.id) return;
        state.currentSectionId = sec.id;
        renderRail();
        renderSection();
      };
      rail.appendChild(btn);
    }
  }
}

function renderFeastBanner() {
  const day = state.calendar[state.currentDate];
  if (!day) {
    el("feast-title").textContent = `${state.currentDate} · Feria (${getWeekdayKey(state.currentDate)})`;
    el("feast-meta").textContent = "Pre-1955 Psalter & Seasonal Skeleton";
    el("color-dot").style.background = "var(--gilt)";
    return;
  }
  const p = day.primary;
  const c = (p.color || "white").toLowerCase();
  el("color-dot").style.background = COLOR_MAP[c] || "var(--gilt)";
  el("feast-title").textContent = `${day.weekday} · ${p.title}`;
  const comm = day.commemorations?.length ? ` · Comm: ${day.commemorations.map((x) => x.title).join(", ")}` : "";
  el("feast-meta").textContent = `${day.season.replaceAll("_", " ")} · ${p.office_type || "Office"}${comm}`;
}

async function fetchJSON(path) {
  const res = await fetch(path);
  return res.ok ? res.json() : null;
}

async function fetchText(path) {
  const res = await fetch(path);
  return res.ok ? res.text() : "";
}

function buildPsalmsHTML(hour, weekdayKey) {
  const sched = state.psalter?.schedule?.[hour]?.[weekdayKey];
  if (!sched) return "";
  const psalmsMap = state.psalter?.psalms || {};
  let html = `<div class="antiphon"><strong>Ant.</strong> ${esc(sched.antiphon)}</div>`;
  for (const pref of sched.psalms || []) {
    const key = pref.range ? `${pref.num}(${pref.range})` : pref.num;
    const verses = psalmsMap[key] || [];
    const label = pref.range ? `Psalmus ${pref.num} (${pref.range})` : `Psalmus ${pref.num}`;
    html += `<div class="psalm-block"><h4 class="psalm-heading">${label}</h4>`;
    for (const v of verses) {
      html += `<p class="psalm-verse">${esc(v).replace(/\*/g, '<span class="rubric-mark">*</span>')}</p>`;
    }
    html += `<p class="psalm-verse rubric-line">Glória Patri, et Fílio, * et Spirítui Sancto. Sicut erat in princípio...</p></div>`;
  }
  html += `<div class="antiphon"><strong>Ant.</strong> ${esc(sched.antiphon)}</div>`;
  return html;
}

function cardHTML(title, badgeText, kindClass, bodyHTML, dropCap = false) {
  return `
    <section class="office-card is-${kindClass}">
      <div class="card-head">
        <h3 class="card-title">${title}</h3>
        <span class="badge badge-${kindClass}">${badgeText}</span>
      </div>
      <div class="office-text${dropCap ? " drop-cap" : ""}">${bodyHTML}</div>
    </section>
  `;
}

async function renderOffice() {
  const hour = state.currentHour;
  const day = state.calendar[state.currentDate];
  const season = day ? day.season : "Nativitas";
  const weekdayKey = getWeekdayKey(state.currentDate);
  const ord = state.ordinary || {};
  const cp = ord.common_prayers || {};

  const [skel, doRef, seasonalPropers, psalterPropers, ordinaryTexts] = await Promise.all([
    fetchJSON(`data/hours/${hour}/ordinary/00-skeleton.json`),
    fetchText(`data/hours/${hour}/ordinary/divinum_officium_ref.txt`),
    fetchJSON(`data/hours/${hour}/seasons/${season}/propers-01.json`),
    fetchJSON(`data/hours/${hour}/seasons/Psalterium_Per_Hebdomadam/propers-01.json`),
    fetchJSON(`data/hours/${hour}/ordinary/ordinary-texts.json`),
  ]);

  let html = `
    <div class="hour-header">
      <div>
        <h2>${hour}</h2>
        <p class="latin-sub">${skel?.latin_name || ""} · ${weekdayKey} · ${season.replaceAll("_", " ")}</p>
      </div>
      <span class="hour-ornament" aria-hidden="true">✠</span>
    </div>
  `;

  if (hour === "Matins") {
    html += cardHTML("Incipit", "Ordinary", "ordinary",
      formatLiturgicalText(`Secreto: Pater noster · Ave María · Credo\n\n℣. Dómine, lábia mea apéries.\n℟. Et os meum annuntiábit laudem tuam.\n\n${cp.deus_in_adjutorium || ""}`));
  } else if (hour === "Compline") {
    html += cardHTML("Benedictio & Lectio Brevis", "Ordinary", "ordinary",
      formatLiturgicalText(`℣. Jube, domne, benedícere.\nBenedíctio: Noctem quiétam et finem perféctum concédat nobis Dóminus omnípotens.\n℟. Amen.\n\nLéctio brevis (1 Petr. v. 8–9): Fratres: Sóbrii estóte, et vigiláte: quia adversárius vester diábolus tamquam leo rúgiens círcuit, quǽrens quem dévoret: cui resístite fortes in fide. Tu autem, Dómine, miserére nobis.\n℟. Deo grátias.\n\n℣. Adjutórium nostrum in nómine Dómini.\n℟. Qui fecit cælum et terram.\n\nSecreto: Pater noster · Confíteor · Misereátur · Indulgéntiam\n\n℣. Convérte nos, Deus, salutáris noster.\n℟. Et avérte iram tuam a nobis.\n\n${cp.deus_in_adjutorium || ""}`));
  } else {
    html += cardHTML("Incipit", "Ordinary", "ordinary",
      formatLiturgicalText(`Secreto: Pater noster · Ave María${hour === "Prime" ? " · Credo" : ""}\n\n${cp.deus_in_adjutorium || ""}`));
  }

  if (ord.hymns?.[hour]) {
    html += cardHTML("Hymnus", "Ordinary", "ordinary", formatLiturgicalText(ord.hymns[hour]), true);
  }

  const psalmsHTML = buildPsalmsHTML(hour, weekdayKey);
  if (psalmsHTML) {
    html += cardHTML(`Psalmodia (${weekdayKey})`, "Daily Psalter", "proper", psalmsHTML);
  }

  if (hour === "Prime") {
    const isSundayOrFeast = weekdayKey === "Dominica" || (day?.primary?.kind !== "Feria");
    const chap = isSundayOrFeast ? ord.prime_chapter_sunday : ord.prime_chapter_feria;
    html += cardHTML("Capítulum & Responsorium Breve", isSundayOrFeast ? "Festal / Sunday" : "Ferial", "proper",
      formatLiturgicalText(`${chap}\n\n${ord.prime_short_resp}`), true);
    html += cardHTML("Oratio & Conclusio", "Ordinary", "ordinary",
      formatLiturgicalText(`${ord.prime_collect}\n\n${cp.dominus_vobiscum}\n${cp.benedicamus}\n\nPretiósa in conspéctu Dómini.\n℟. Mors Sanctórum ejus.\nSancta María, et omnes Sancti intercédat pro nobis ad Dóminum, ut nos mereámur ab eo adjuvári et salvári, qui vivit et regnat in sǽcula sæculórum.\n℟. Amen.`), true);
  } else if (hour === "Compline") {
    html += cardHTML("Capítulum & Nunc Dimittis", "Ordinary", "ordinary",
      formatLiturgicalText(`Capítulum (Jerem. xiv. 9): Tu autem in nobis es, Dómine, et nomen sanctum tuum invocátum est super nos: ne derelínquas nos, Dómine Deus noster.\n℟. Deo grátias.\n\n${ord.compline_short_resp}\n\n${ord.nunc_dimittis}`), true);
    html += cardHTML("Oratio & Conclusio", "Ordinary", "ordinary",
      formatLiturgicalText(`${ord.compline_collect}\n\n${cp.dominus_vobiscum}\n${cp.benedicamus}\nBenedíctio: Benedícat et custódiat nos omnípotens et miséricors Dóminus, Pater, et Fílius, et Spíritus Sanctus.\n℟. Amen.`), true);
    const marianKey = season === "Pascha" ? "Pascha" : (season.includes("Quadragesima") ? "Septuagesima_Quadragesima" : (season.includes("Pentecost") ? "Pentecoste_Post_Pentecosten" : "Adventus_Nativitas_Epiphania"));
    const marian = ord.marian_antiphons?.[marianKey] || "";
    if (marian) {
      html += cardHTML("Antiphona Finalis B.M.V.", season.replaceAll("_", " "), "proper", formatLiturgicalText(marian), true);
    }
  }

  const propersPool = (seasonalPropers && seasonalPropers.length ? seasonalPropers : psalterPropers) || [];
  if (propersPool.length) {
    const pagesHTML = propersPool.slice(0, 6).map((p) => {
      const body = p.items.map((it) => it.k === "rubric" ? `<p class="rubric-line">${esc(it.text)}</p>` : `<p>${esc(it.text)}</p>`).join("");
      return `<div class="psalm-block"><h4 class="psalm-heading">1942 BREVIARY · ${p.volume.toUpperCase()} · P. ${p.page}</h4>${body}</div>`;
    }).join("");
    html += cardHTML(`Propers (${season.replaceAll("_", " ")})`, "1942 Breviary", "proper", pagesHTML);
  }

  if (ordinaryTexts && ordinaryTexts.length) {
    const ordHTML = ordinaryTexts.slice(0, 4).map((p) => {
      const body = p.items.map((it) => it.k === "rubric" ? `<p class="rubric-line">${esc(it.text)}</p>` : `<p>${esc(it.text)}</p>`).join("");
      return `<div class="psalm-block"><h4 class="psalm-heading">PARS HIEMALIS · ORDINARIUM · P. ${p.page}</h4>${body}</div>`;
    }).join("");
    html += `
      <details class="drawer">
        <summary>1942 Breviary Ordinary Pages (${ordinaryTexts.length} pages)</summary>
        <div class="drawer-body">${ordHTML}</div>
      </details>
    `;
  }

  if (doRef) {
    html += `
      <details class="drawer">
        <summary>Divinum Officium Rubrical Reference (${hour})</summary>
        <div class="drawer-body">${esc(doRef)}</div>
      </details>
    `;
  }

  swapReadingHTML(html);
}

function renderSection() {
  const sec = state.sections.find((s) => s.id === state.currentSectionId) || state.sections[0];
  if (!sec) {
    swapReadingHTML(`<div class="loading-state">No sections loaded.</div>`);
    return;
  }

  const q = state.sectionFilter.trim().toLowerCase();
  const entries = (sec.entries || []).filter((e) => !q || e.text.toLowerCase().includes(q));

  let html = `
    <div class="hour-header">
      <div>
        <h2>${esc(sec.title)}</h2>
        <p class="latin-sub">${esc(sec.latin_title)} · ${esc(sec.pages_range)}</p>
        <p class="subtitle" style="margin-top:6px;">${esc(sec.description)}</p>
      </div>
      <span class="hour-ornament" aria-hidden="true">✠</span>
    </div>
  `;

  if (!entries.length) {
    html += cardHTML("No Matching Entries", "Filter", "rubric", `<p>No pages matched "${esc(state.sectionFilter)}".</p>`);
  } else {
    for (const ent of entries) {
      const loc = ent.volume ? `${ent.volume} · p. ${ent.page} (${ent.hour})` : `Pars Hiemalis · p. ${ent.page}`;
      html += cardHTML(loc, "Verified", "ordinary", formatLiturgicalText(ent.text), false);
    }
  }

  swapReadingHTML(html);
}

async function init() {
  applyTheme(state.theme);
  applyFontSize(state.fontSize);

  el("theme-select").onchange = (e) => applyTheme(e.target.value);
  el("font-dec").onclick = () => applyFontSize(state.fontSize - 1);
  el("font-inc").onclick = () => applyFontSize(state.fontSize + 1);
  el("focus-btn").onclick = toggleFocusMode;
  el("print-btn").onclick = () => window.print();
  el("mark-prayed-btn").onclick = toggleHourPrayed;
  el("mode-hours").onclick = () => setMode("hours");
  el("mode-sections").onclick = () => setMode("sections");

  el("section-search").oninput = (e) => {
    state.sectionFilter = e.target.value;
    if (state.mode === "sections") renderSection();
  };

  // Scroll progress hairline (rAF throttled)
  let scrollRaf = 0;
  window.addEventListener("scroll", () => {
    if (scrollRaf) return;
    scrollRaf = requestAnimationFrame(() => {
      scrollRaf = 0;
      const docH = document.documentElement.scrollHeight - window.innerHeight;
      const pct = docH > 0 ? Math.min(100, Math.max(0, (window.scrollY / docH) * 100)) : 0;
      el("scroll-progress").style.width = `${pct.toFixed(1)}%`;
    });
  }, { passive: true });

  const [cal, manifest, sections, psalter, ordinary] = await Promise.all([
    fetchJSON("data/calendar.json"),
    fetchJSON("data/manifest.json"),
    fetchJSON("data/sections.json"),
    fetchJSON("data/psalter_full.json"),
    fetchJSON("data/ordinary_prayers.json"),
  ]);
  state.calendar = cal || {};
  state.sections = sections || [];
  state.psalter = psalter;
  state.ordinary = ordinary;

  if (manifest) {
    el("continuity-badge").textContent = `${manifest.language_continuity_pct}% Continuity`;
    el("footer-stats").textContent = `${manifest.total_pages.toLocaleString()} pages · ${manifest.total_words.toLocaleString()} words · Divinum Officium 31/31 (100%)`;
  }

  const picker = el("date-picker");
  picker.value = state.currentDate;
  const goDate = (iso) => {
    state.currentDate = iso;
    picker.value = iso;
    renderFeastBanner();
    updatePrayedUI();
    renderRail();
    renderOffice();
  };

  picker.onchange = () => { if (picker.value) goDate(picker.value); };
  el("prev-day").onclick = () => goDate(shiftDate(state.currentDate, -1));
  el("next-day").onclick = () => goDate(shiftDate(state.currentDate, 1));
  el("today-btn").onclick = () => goDate("2026-12-28");

  document.addEventListener("keydown", (e) => {
    if (["INPUT", "SELECT", "TEXTAREA"].includes(e.target?.tagName)) return;
    if (e.key === "ArrowLeft" && state.mode === "hours") goDate(shiftDate(state.currentDate, -1));
    else if (e.key === "ArrowRight" && state.mode === "hours") goDate(shiftDate(state.currentDate, 1));
    else if (e.key.toLowerCase() === "p" && state.mode === "hours") toggleHourPrayed();
    else if (e.key.toLowerCase() === "f") toggleFocusMode();
    else if (e.key === "/" && state.mode === "sections") {
      e.preventDefault();
      el("section-search").focus();
    } else if (e.key >= "1" && e.key <= "8" && state.mode === "hours") {
      state.currentHour = HOURS[parseInt(e.key, 10) - 1];
      renderRail();
      updatePrayedUI();
      renderOffice();
    }
  });

  renderRail();
  renderFeastBanner();
  updatePrayedUI();
  renderOffice();
}

init();
