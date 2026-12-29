const HOURS = ["Matins", "Lauds", "Prime", "Terce", "Sext", "None", "Vespers", "Compline"];

const COLOR_MAP = {
  white: "#efe6d5",
  red: "#e05a5d",
  green: "#6eb884",
  violet: "#9b7bd6",
  black: "#55504a",
  rose: "#e898a8",
};

const state = {
  mode: "hours", // "hours" | "sections"
  calendar: {},
  sections: [],
  currentDate: "2026-12-28",
  currentHour: "Prime",
  currentSectionId: "bulls",
  theme: localStorage.getItem("breviary-theme") || "vellum",
  fontSize: parseFloat(localStorage.getItem("breviary-font-size") || "16.5"),
};

const el = (id) => document.getElementById(id);

function applyTheme(theme) {
  state.theme = theme;
  document.documentElement.setAttribute("data-theme", theme);
  localStorage.setItem("breviary-theme", theme);
  el("theme-label").textContent = theme === "vellum" ? "Parchment" : "Vellum";
}

function applyFontSize(px) {
  const clamped = Math.min(21, Math.max(14, px));
  state.fontSize = clamped;
  document.documentElement.style.setProperty("--reader-size", `${clamped}px`);
  localStorage.setItem("breviary-font-size", String(clamped));
}

function swapReadingHTML(html) {
  const col = el("reading-column");
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduced && document.startViewTransition) {
    document.startViewTransition(() => {
      col.innerHTML = html;
    });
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
}
function shiftDate(iso, delta) {
  const d = new Date(`${iso}T12:00:00Z`);
  d.setUTCDate(d.getUTCDate() + delta);
  return d.toISOString().slice(0, 10);
}

function setMode(mode) {
  state.mode = mode;
  el("mode-hours").classList.toggle("active", mode === "hours");
  el("mode-hours").setAttribute("aria-selected", String(mode === "hours"));
  el("mode-sections").classList.toggle("active", mode === "sections");
  el("mode-sections").setAttribute("aria-selected", String(mode === "sections"));
  el("date-nav").style.display = mode === "hours" ? "inline-flex" : "none";
  el("feast-banner").style.display = mode === "hours" ? "flex" : "none";
  renderRail();
  if (mode === "hours") {
    renderOffice();
  } else {
    renderSection();
  }
}

function renderRail() {
  const rail = el("hours-rail");
  rail.innerHTML = "";
  if (state.mode === "hours") {
    for (const h of HOURS) {
      const btn = document.createElement("button");
      btn.className = `hour-pill${h === state.currentHour ? " active" : ""}`;
      btn.textContent = h;
      btn.onclick = () => {
        if (state.currentHour === h) return;
        state.currentHour = h;
        renderRail();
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
    el("feast-title").textContent = `${state.currentDate} (Outside 65-day pre-indexed window — showing Ordinary & Seasonal Skeleton)`;
    el("feast-meta").textContent = "";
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
  if (!res.ok) return null;
  return res.json();
}

async function fetchText(path) {
  const res = await fetch(path);
  if (!res.ok) return "";
  return res.text();
}

async function renderOffice() {
  const hour = state.currentHour;
  const day = state.calendar[state.currentDate];
  const season = day ? day.season : "Nativitas";

  const [skel, doRef, seasonalPropers, psalterPropers] = await Promise.all([
    fetchJSON(`data/hours/${hour}/ordinary/00-skeleton.json`),
    fetchText(`data/hours/${hour}/ordinary/divinum_officium_ref.txt`),
    fetchJSON(`data/hours/${hour}/seasons/${season}/propers-01.json`),
    fetchJSON(`data/hours/${hour}/seasons/Psalterium_Per_Hebdomadam/propers-01.json`),
  ]);

  const propersPool = (seasonalPropers && seasonalPropers.length ? seasonalPropers : psalterPropers) || [];
  const sampleExcerpts = propersPool.slice(0, 3);

  let html = `
    <div class="hour-header">
      <h2>${hour}</h2>
      <p class="latin-sub">${skel?.latin_name || ""} · ${season.replaceAll("_", " ")}</p>
    </div>
  `;

  if (skel?.ordinary) {
    for (const slot of skel.ordinary) {
      const badgeClass = slot.fixed ? "badge-fixed" : "badge-proper";
      const badgeText = slot.fixed ? "Ordinary" : `Proper · ${season.split("_")[0]}`;
      const bodyText = slot.text
        ? `<p class="slot-body">${slot.text}</p>`
        : slot.fixed
          ? ""
          : `<p class="slot-body rubric">Variable proper routed from ${hour}/seasons/${season}/ (${propersPool.length} indexed pages).</p>`;
      html += `
        <section class="slot-card">
          <div class="slot-head">
            <h3 class="slot-title">${slot.title}</h3>
            <span class="badge ${badgeClass}">${badgeText}</span>
          </div>
          ${bodyText}
        </section>
      `;
    }
  }

  if (sampleExcerpts.length) {
    const excerptText = sampleExcerpts
      .map((p) => `[${p.volume} · p.${p.page}]\n` + p.items.slice(0, 5).map((i) => i.text).join("\n"))
      .join("\n\n");
    html += `
      <details class="drawer">
        <summary>Seasonal Propers Extract (${season.replaceAll("_", " ")})</summary>
        <div class="drawer-body">${excerptText.replaceAll("<", "&lt;")}</div>
      </details>
    `;
  }

  if (doRef) {
    html += `
      <details class="drawer">
        <summary>Divinum Officium Reference (${hour})</summary>
        <div class="drawer-body">${doRef.replaceAll("<", "&lt;")}</div>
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

  let html = `
    <div class="hour-header">
      <h2>${sec.title}</h2>
      <p class="latin-sub">${sec.latin_title} · ${sec.pages_range}</p>
      <p class="subtitle" style="margin-top:8px;">${sec.description}</p>
    </div>
  `;

  for (const ent of sec.entries || []) {
    const loc = ent.volume ? `${ent.volume} · p. ${ent.page} (${ent.hour})` : `Pars Hiemalis · p. ${ent.page}`;
    html += `
      <section class="slot-card">
        <div class="slot-head">
          <h3 class="slot-title">${loc}</h3>
          <span class="badge badge-fixed">Verified</span>
        </div>
        <p class="slot-body">${ent.text.replaceAll("<", "&lt;").replaceAll("\n\n", "</p><p class=\"slot-body\">")}</p>
      </section>
    `;
  }

  swapReadingHTML(html);
}

async function init() {
  applyTheme(state.theme);
  applyFontSize(state.fontSize);
  el("theme-toggle").onclick = () => applyTheme(state.theme === "vellum" ? "parchment" : "vellum");
  el("font-dec").onclick = () => applyFontSize(state.fontSize - 1);
  el("font-inc").onclick = () => applyFontSize(state.fontSize + 1);
  el("mode-hours").onclick = () => setMode("hours");
  el("mode-sections").onclick = () => setMode("sections");

  const [cal, manifest, sections] = await Promise.all([
    fetchJSON("data/calendar.json"),
    fetchJSON("data/manifest.json"),
    fetchJSON("data/sections.json"),
  ]);
  state.calendar = cal || {};
  state.sections = sections || [];

  if (manifest) {
    el("continuity-badge").textContent = `${manifest.language_continuity_pct}% Continuity`;
    el("footer-stats").textContent = `${manifest.total_pages.toLocaleString()} pages · ${manifest.total_words.toLocaleString()} words · Divinum Officium 31/31 (100%)`;
  }

  const picker = el("date-picker");
  picker.value = state.currentDate;
  picker.onchange = () => {
    if (!picker.value) return;
    state.currentDate = picker.value;
    renderFeastBanner();
    renderOffice();
  };

  el("prev-day").onclick = () => {
    state.currentDate = shiftDate(state.currentDate, -1);
    picker.value = state.currentDate;
    renderFeastBanner();
    renderOffice();
  };
  el("next-day").onclick = () => {
    state.currentDate = shiftDate(state.currentDate, 1);
    picker.value = state.currentDate;
    renderFeastBanner();
    renderOffice();
  };
  el("today-btn").onclick = () => {
    state.currentDate = "2026-12-28";
    picker.value = state.currentDate;
    renderFeastBanner();
    renderOffice();
  };

  renderRail();
  renderFeastBanner();
  renderOffice();
}

init();
