// emblems.js — the saint's or feast's emblem, as points for the clock's daylight cloud.
//
// Each emblem is drawn in colour on a small 200 × 200 canvas (centre 100, 100), then sampled
// into evenly spaced points: about four in ten along its outlines, the rest filling it, each
// keeping the colour beneath it. The clock flies its daylight motes onto these points.
//
// Attributes follow the old iconography: a mitre for bishops and abbots, a biretta for
// confessors, lilies for virgins, crossed swords for soldiers, a crown dripping blood for
// martyrs, the tiara for popes, keys for St Peter, a sword for St Paul, a book for doctors,
// apostles and evangelists, a crown of twelve stars for Our Lady, the star for Christmastide,
// the dove for Pentecost, the chalice and Host for Corpus Christi, the Heart for the Sacred
// Heart, wings for the angels, the crown of thorns for Lent, and a radiant cross otherwise.

const GOLD = "#c9962e", GOLD_D = "#94661a", RED = "#a3182a", IVORY = "#f1e6c8", INK = "#2a2420",
  STEEL = "#8a96a3", GREEN = "#4f7a3a", WHITE = "#fbf6ea", BLUE = "#2f4f8f", BROWN = "#6b3e1e";

const fillStroke = (c, path, fill, stroke = GOLD_D, w = 3) => {
  const p = new Path2D(path);
  if (fill) { c.fillStyle = fill; c.fill(p); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = w; c.lineJoin = "round"; c.stroke(p); }
};
const circle = (c, x, y, r, fill, stroke, w = 2) => {
  c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2);
  if (fill) { c.fillStyle = fill; c.fill(); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = w; c.stroke(); }
};
const star5 = (c, x, y, r, fill) => {
  c.beginPath();
  for (let k = 0; k < 10; k++) {
    const a = -Math.PI / 2 + (k * Math.PI) / 5, rr = k % 2 ? r * 0.42 : r;
    c.lineTo(x + rr * Math.cos(a), y + rr * Math.sin(a));
  }
  c.closePath(); c.fillStyle = fill; c.fill();
};
const rays = (c, x, y, r0, r1, n, col, w = 2.2) => {
  c.strokeStyle = col; c.lineWidth = w; c.lineCap = "round";
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2, r = k % 2 ? r1 * 0.82 : r1;
    c.beginPath(); c.moveTo(x + r0 * Math.cos(a), y + r0 * Math.sin(a)); c.lineTo(x + r * Math.cos(a), y + r * Math.sin(a)); c.stroke();
  }
};

const DRAW = {
  mitre(c) {
    fillStroke(c, "M72 166L66 196L80 197L86 166Z M128 166L134 196L120 197L114 166Z", GOLD);     // lappets
    // the pointed arch of the mitre, its sides swelling and drawing in to the point
    fillStroke(c, "M48 168L50 110C50 78 70 50 100 16C130 50 150 78 150 110L152 168Z", IVORY, GOLD_D, 4);
    c.fillStyle = GOLD; c.fillRect(89, 22, 22, 146); c.fillRect(48, 140, 104, 26);              // orphreys, broad
    c.fillStyle = GOLD_D; c.fillRect(48, 138, 104, 3); c.fillRect(48, 164, 104, 3);
    c.fillStyle = RED; c.fillRect(96, 62, 8, 34); c.fillRect(86, 74, 28, 8);                   // the cross
    for (const x of [64, 82, 118, 136]) circle(c, x, 153, 4, RED);
  },
  biretta(c) {
    const ED = "#4c443c";
    fillStroke(c, "M40 172L46 122L154 122L160 172Z", INK, ED, 3);                                // the square cap
    c.strokeStyle = ED; c.lineWidth = 2.5; c.beginPath(); c.moveTo(42, 150); c.lineTo(158, 150); c.stroke();
    // three raised blades, with clear space between them
    fillStroke(c, "M48 120C44 92 54 70 72 62L80 120Z", INK, ED, 3);
    fillStroke(c, "M88 120C86 86 92 62 100 56C108 62 114 86 112 120Z", INK, ED, 3);
    fillStroke(c, "M120 120L128 62C146 70 156 92 152 120Z", INK, ED, 3);
    c.strokeStyle = ED; c.lineWidth = 2; c.beginPath(); c.moveTo(100, 56); c.lineTo(100, 46); c.stroke();
    circle(c, 100, 36, 13, INK, ED, 3);                                                          // the tuft
    for (const a of [0.5, 1.6, 2.7, 3.8, 4.9, 6]) circle(c, 100 + 8 * Math.cos(a), 36 + 8 * Math.sin(a), 2.4, ED);
  },
  lily(c) {
    c.strokeStyle = GREEN; c.lineWidth = 4; c.lineCap = "round";
    for (const [x1, y1, cx, cy] of [[100, 62, 100, 120], [66, 92, 82, 140], [134, 92, 118, 140]]) {
      c.beginPath(); c.moveTo(100, 190); c.quadraticCurveTo(cx, cy, x1, y1); c.stroke();
    }
    c.fillStyle = GREEN;
    for (const [x, y, a] of [[84, 160, -0.9], [116, 160, 0.9], [92, 130, -0.7], [108, 128, 0.7]]) { c.beginPath(); c.ellipse(x, y, 5, 15, a, 0, Math.PI * 2); c.fill(); }
    for (const [x, y] of [[100, 62], [66, 92], [134, 92]]) {
      for (const [dx, dy, rx, ry, a] of [[0, -16, 7, 19, 0], [-13, -9, 6, 17, -0.62], [13, -9, 6, 17, 0.62]]) {
        c.beginPath(); c.ellipse(x + dx, y + dy, rx, ry, a, 0, Math.PI * 2);
        c.fillStyle = WHITE; c.fill(); c.strokeStyle = GOLD_D; c.lineWidth = 2; c.stroke();
      }
      for (const dx of [-4, 0, 4]) circle(c, x + dx, y - 30, 2.4, GOLD);
    }
  },
  swords(c) {
    for (const a of [-0.62, 0.62]) {
      c.save(); c.translate(100, 104); c.rotate(a);
      fillStroke(c, "M-6 34L-6 -66L0 -84L6 -66L6 34Z", STEEL, "#56606b", 2);
      c.strokeStyle = "#c9d2db"; c.lineWidth = 1.5; c.beginPath(); c.moveTo(0, 30); c.lineTo(0, -66); c.stroke();
      fillStroke(c, "M-28 34L28 34L28 43L-28 43Z", GOLD);
      c.fillStyle = BROWN; c.fillRect(-4.5, 43, 9, 26);
      circle(c, 0, 75, 7.5, GOLD, GOLD_D, 2);
      c.restore();
    }
  },
  sword(c) {
    c.save(); c.translate(100, 100);
    fillStroke(c, "M-7 40L-7 -66L0 -86L7 -66L7 40Z", STEEL, "#56606b", 2);
    fillStroke(c, "M-32 40L32 40L32 50L-32 50Z", GOLD);
    c.fillStyle = BROWN; c.fillRect(-5, 50, 10, 30); circle(c, 0, 86, 8, GOLD, GOLD_D, 2);
    c.restore();
  },
  crown(c) {                                                                                     // the martyr's crown, dripping
    for (const [x, len] of [[60, 34], [80, 52], [100, 40], [120, 58], [140, 30]]) {
      const y = 116 + len;
      c.strokeStyle = RED; c.lineWidth = 3; c.beginPath(); c.moveTo(x, 112); c.lineTo(x, y - 8); c.stroke();
      fillStroke(c, `M${x} ${y - 14}C${x + 3} ${y - 6} ${x + 8} ${y} ${x} ${y + 8}C${x - 8} ${y} ${x - 3} ${y - 6} ${x} ${y - 14}Z`, RED, null);
    }
    fillStroke(c, "M46 116L46 58L68 82L84 42L100 70L116 42L132 82L154 58L154 116Z", GOLD, GOLD_D, 3);
    c.fillStyle = GOLD_D; c.fillRect(46, 96, 108, 4);
    for (const [x, col] of [[66, RED], [100, BLUE], [134, RED]]) circle(c, x, 106, 6, col);
    for (const [x, y] of [[46, 54], [84, 38], [116, 38], [154, 54]]) circle(c, x, y, 4.5, IVORY, GOLD_D, 1.5);
  },
  tiara(c) {
    fillStroke(c, "M76 168L70 196L80 196L86 168Z M124 168L130 196L120 196L114 168Z", GOLD);
    fillStroke(c, "M64 170C60 118 74 66 100 48C126 66 140 118 136 170Z", IVORY, GOLD_D, 3);
    c.strokeStyle = GOLD; c.lineWidth = 9;
    for (const [y, w] of [[160, 37], [124, 33], [90, 24]]) { c.beginPath(); c.moveTo(100 - w, y); c.quadraticCurveTo(100, y + 8, 100 + w, y); c.stroke(); }
    for (const [y, w] of [[154, 34], [118, 30], [84, 21]]) for (let k = -2; k <= 2; k++) star5(c, 100 + k * w * 0.45, y - 6, 4, GOLD);
    c.fillStyle = GOLD; c.fillRect(97, 14, 6, 36); c.fillRect(88, 22, 24, 6); circle(c, 100, 50, 6, GOLD);
  },
  keys(c) {
    for (const [a, col, dark] of [[-0.6, GOLD, GOLD_D], [0.6, "#c7ccd2", "#6c747c"]]) {
      c.save(); c.translate(100, 100); c.rotate(a);
      circle(c, 0, 62, 15, null, col, 7);
      c.fillStyle = col; c.fillRect(-4, -78, 8, 128);
      c.fillRect(4, -78, 20, 10); c.fillRect(4, -60, 16, 10); c.fillRect(16, -70, 8, 6);
      c.strokeStyle = dark; c.lineWidth = 1.5; c.strokeRect(-4, -78, 8, 128);
      c.restore();
    }
  },
  book(c) {
    fillStroke(c, "M100 152C80 140 52 140 30 148L30 66C52 58 80 58 100 72Z", IVORY, GOLD_D, 3);
    fillStroke(c, "M100 152C120 140 148 140 170 148L170 66C148 58 120 58 100 72Z", IVORY, GOLD_D, 3);
    fillStroke(c, "M26 150C52 142 82 144 100 158C118 144 148 142 174 150L174 158C148 150 118 152 100 166C82 152 52 150 26 158Z", RED, GOLD_D, 2);
    c.strokeStyle = "#7a6a52"; c.lineWidth = 2;
    for (let k = 0; k < 6; k++) {
      const y = 80 + k * 10;
      c.beginPath(); c.moveTo(40, y - 2); c.quadraticCurveTo(68, y - 8, 92, y + 2); c.stroke();
      c.beginPath(); c.moveTo(108, y + 2); c.quadraticCurveTo(132, y - 8, 160, y - 2); c.stroke();
    }
    c.fillStyle = RED; c.fillRect(56, 76, 6, 6);
  },
  stars(c) {                                                                                     // Our Lady's crown of twelve stars
    for (let k = 0; k < 12; k++) {
      const a = -Math.PI / 2 + (k / 12) * Math.PI * 2;
      star5(c, 100 + 70 * Math.cos(a), 100 + 70 * Math.sin(a), 11, GOLD);
    }
    c.fillStyle = BLUE; c.font = "italic 600 92px Georgia, 'Times New Roman', serif"; c.textAlign = "center"; c.textBaseline = "middle";
    c.fillText("M", 100, 106);
    c.strokeStyle = GOLD_D; c.lineWidth = 1.5; c.strokeText("M", 100, 106);
  },
  star(c) {                                                                                      // the star of Bethlehem
    c.beginPath();
    for (let k = 0; k < 16; k++) {
      const a = -Math.PI / 2 + (k * Math.PI) / 8, long = k % 2 === 0;
      const r = !long ? 16 : k === 8 ? 92 : k % 4 === 0 ? 62 : 40;
      c.lineTo(100 + r * Math.cos(a), 84 + r * Math.sin(a));
    }
    c.closePath(); c.fillStyle = GOLD; c.fill(); c.strokeStyle = GOLD_D; c.lineWidth = 2.5; c.stroke();
    circle(c, 100, 84, 10, WHITE);
  },
  cross(c) {                                                                                     // the radiant cross
    rays(c, 100, 78, 34, 82, 24, "rgba(201,150,46,.75)", 2.4);
    fillStroke(c, "M90 30H110V70H138V90H110V176H90V90H62V70H90Z", GOLD, GOLD_D, 3);
    circle(c, 100, 80, 6, RED);
  },
  thorns(c) {                                                                                    // the crown of thorns
    c.strokeStyle = "#6a5a3a"; c.lineWidth = 9;
    c.beginPath(); c.ellipse(100, 104, 66, 34, 0, 0, Math.PI * 2); c.stroke();
    c.strokeStyle = "#8a7550"; c.lineWidth = 4;
    c.beginPath(); c.ellipse(100, 104, 66, 34, 0.08, 0, Math.PI * 2); c.stroke();
    c.fillStyle = "#5a4a2c";
    for (let k = 0; k < 18; k++) {
      const a = (k / 18) * Math.PI * 2, x = 100 + 66 * Math.cos(a), y = 104 + 34 * Math.sin(a);
      const nx = Math.cos(a), ny = Math.sin(a) * 1.4, m = Math.hypot(nx, ny), s = k % 2 ? 1 : -1;
      c.beginPath(); c.moveTo(x - 4 * ny / m, y + 4 * nx / m); c.lineTo(x + s * 14 * nx / m, y + s * 14 * ny / m); c.lineTo(x + 4 * ny / m, y - 4 * nx / m); c.fill();
    }
    for (const x of [74, 100, 126]) circle(c, x, 150, 4, RED);
  },
  dove(c) {
    rays(c, 100, 104, 50, 88, 20, "rgba(201,150,46,.6)", 2);
    circle(c, 100, 66, 22, null, GOLD, 3);
    for (const s of [1, -1]) fillStroke(c, `M100 92C${100 - 22 * s} 72 ${100 - 52 * s} 60 ${100 - 82 * s} 64C${100 - 62 * s} 76 ${100 - 48 * s} 86 ${100 - 34 * s} 98C${100 - 46 * s} 96 ${100 - 58 * s} 100 ${100 - 66 * s} 108C${100 - 46 * s} 112 ${100 - 22 * s} 110 100 106Z`, WHITE, GOLD_D, 2);
    fillStroke(c, "M90 124L84 156L100 148L116 156L110 124Z", WHITE, GOLD_D, 2);
    c.beginPath(); c.ellipse(100, 100, 13, 30, 0, 0, Math.PI * 2); c.fillStyle = WHITE; c.fill(); c.strokeStyle = GOLD_D; c.lineWidth = 2; c.stroke();
    circle(c, 100, 66, 10, WHITE, GOLD_D, 2);
  },
  chalice(c) {
    rays(c, 100, 60, 26, 52, 24, "rgba(201,150,46,.7)", 2);
    circle(c, 100, 60, 22, WHITE, GOLD_D, 2.5);
    c.fillStyle = GOLD_D; c.fillRect(98, 48, 4, 24); c.fillRect(88, 56, 24, 4);
    fillStroke(c, "M66 92C66 124 84 134 100 136C116 134 134 124 134 92Z", GOLD, GOLD_D, 3);
    c.fillStyle = GOLD; c.fillRect(95, 136, 10, 30); circle(c, 100, 150, 8, GOLD, GOLD_D, 2);
    fillStroke(c, "M70 182C80 164 120 164 130 182Z", GOLD, GOLD_D, 3);
  },
  heart(c) {
    fillStroke(c, "M92 64C88 48 98 40 98 24C104 40 116 46 110 64Z", GOLD, GOLD_D, 2);
    c.fillStyle = GOLD_D; c.fillRect(98, 6, 4, 22); c.fillRect(91, 12, 18, 4);
    fillStroke(c, "M100 172C40 130 42 68 78 68C92 68 100 80 100 92C100 80 108 68 122 68C158 68 160 130 100 172Z", RED, "#6d0f1b", 3);
    c.strokeStyle = "#6a5a3a"; c.lineWidth = 6; c.beginPath(); c.ellipse(100, 104, 50, 10, -0.12, 0, Math.PI * 2); c.stroke();
  },
  wings(c) {
    for (const s of [1, -1]) {                                                                   // a pair, mirrored
      c.save(); c.translate(100, 96); c.scale(s, 1);
      for (let k = 0; k < 6; k++) {
        const a = -0.95 + k * 0.32, len = 84 - k * 9;
        c.save(); c.rotate(a);
        c.beginPath(); c.ellipse(len / 2 + 6, 0, len / 2, 9 - k * 0.5, 0, 0, Math.PI * 2);
        c.fillStyle = k % 2 ? IVORY : WHITE; c.fill(); c.strokeStyle = GOLD_D; c.lineWidth = 2; c.stroke();
        c.restore();
      }
      c.restore();
    }
    circle(c, 100, 96, 10, GOLD, GOLD_D, 2);
  },
  triangle(c) {
    rays(c, 100, 106, 58, 92, 24, "rgba(201,150,46,.6)", 2);
    fillStroke(c, "M100 34L164 146L36 146Z", null, GOLD, 10);
    circle(c, 100, 112, 12, WHITE, GOLD_D, 2.5); circle(c, 100, 112, 5, BLUE);
  },
};
export const EMBLEMS = Object.keys(DRAW);

// —— which emblem(s) for the day ——
// Read from the Latin title of the day's office (ordotools), with its abbreviations.
const SOLDIERS = /\b(Georgii|Sebastiani|Mauritii|Victoris|Theodori|Mennæ|Eustachii|Hadriani|Gereonis|Longini|Marcelli Centurionis|Martini Papæ)\b/;
export function emblemFor(day) {
  const t = (day?.primary?.title || "").replace(/\s+/g, " ")
    .replace(/\b[IVXL]+\b(?=\s+(die|infra|post|Adventus|Quadragesimæ|Paschæ|in|Dominica))/g, "")   // ordinals are not V(irgin)
    .replace(/\b(Dominica|Feria|Diei|Hebd\.?)\s+[IVXL]+\b/g, "$1")
    .replace(/\bB\.? ?M\.? ?V\.?/g, "BVM");                                                       // not M(artyr), V(irgin)
  const season = day?.season || "";
  const has = (re) => re.test(t);
  // feasts of Our Lord and the temporal cycle
  if (has(/Corporis Christi/)) return ["chalice"];
  if (has(/Cordis/)) return ["heart"];
  if (has(/Trinitat/)) return ["triangle"];
  if (has(/Pentecost(es|e)\b/) && !has(/post Pentecosten/)) return ["dove"];
  if (has(/Cruc/)) return ["cross"];
  if (has(/Nativitat.*(Domini|D\. N\.)|In Nativitate|Octavam Nativitatis|Circumcisio|Epiphan|Nominis/)) return ["star"];
  if (has(/Innocentium/)) return ["crown"];
  if (has(/D\.? ?N\.? ?J\.? ?C|Domini\b|Jesu|Christi|Salvatoris|Resurrection|Pasch|Ascension|Transfigur|Redemptoris/)) return ["cross"];
  // Our Lady, the angels
  if (has(/Joseph|Sponsi/)) return ["lily"];
  // Our Lady's own feasts (not saints whose titles name her)
  if (!/^SS?\. /.test(t) && has(/Mariæ|B\. ?M\. ?V|BVM|Immaculat|Assumption|Annuntiation|Purification|Rosarii|Dolorum/)) return ["stars"];
  if (has(/Mich(ae|æ|a)lis/)) return ["sword"];
  if (has(/Angel|Archang|\bArch\b/)) return ["wings"];
  // the saints, by name and by state of life
  const peter = /Petri (Apostoli|ad Vincula)|Cathedr\w* S\. Petri|SS\. Petri et Pauli/;
  if (has(peter) && has(/Pauli/)) return ["keys", "sword"];
  if (has(peter)) return ["keys"];
  if (has(/Pauli Apostoli|Conversione S\. Pauli/)) return ["sword"];
  if (has(SOLDIERS) || has(/Militis/)) return ["swords"];
  const martyr = has(/[Mm]artyr|\b(M|Mm|PM|EM|VM|PpMm|MM)\b/);
  const out = [];
  if (has(/Papæ|\bP(p|M|pMm)?\b/)) out.push("tiara");
  else if (has(/Episcop|Pontific|Abbat|\bAbb\b|\bE(C|M|CD)\b/)) out.push("mitre");
  else if (has(/Apostol|\bApp\b|Evangelist/)) out.push("book");
  else if (has(/Virginis\b|Virginum|Viduæ|\bV\b|\bVM\b/) && !has(/^S\. .* a Virgine/)) out.push("lily");
  else if (has(/Confessor|\bC\b|\bCD\b/)) out.push("biretta");
  if (has(/Doctor|\b(E?CD)\b/) && out.length < 2 && !out.includes("book")) out.push("book");
  if (martyr && !out.includes("crown")) out.splice(out.length ? 1 : 0, out.length > 1 ? 1 : 0, "crown");
  if (out.length) return out.slice(0, 2);
  // Sundays and ferias: by the season
  if (/Nativitas|Epiphania/.test(season)) return ["star"];
  if (/Quadragesima|Passionis|Septuagesima/.test(season)) return ["thorns"];
  return ["cross"];
}

// —— points ——
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const cache = new Map();
// returns n points [{x, y, col: [r,g,b], edge}] in the dial's unit circle, the figure within radius ~0.7
export function emblemPoints(names, n) {
  const key = `${names.join("+")}|${n}`;
  if (cache.has(key)) return cache.get(key);
  const S = 200, cv = document.createElement("canvas");
  cv.width = cv.height = S;
  const c = cv.getContext("2d", { willReadFrequently: true });
  if (names.length === 1) DRAW[names[0]](c);
  else names.forEach((nm, i) => {               // two attributes side by side
    c.save(); c.translate(i ? 88 : -4, 42); c.scale(0.58, 0.58); DRAW[nm](c); c.restore();
  });
  const { data } = c.getImageData(0, 0, S, S);
  const A = (x, y) => (x < 0 || y < 0 || x >= S || y >= S ? 0 : data[(y * S + x) * 4 + 3]);
  const inner = [], edge = [];
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
    if (A(x, y) < 110) continue;
    const e = A(x - 2, y) < 60 || A(x + 2, y) < 60 || A(x, y - 2) < 60 || A(x, y + 2) < 60;
    (e ? edge : inner).push([x, y]);
  }
  seed = 7 + names.join("").length * 131;
  const pick = (pool, m, minD) => {
    for (let i = pool.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [pool[i], pool[j]] = [pool[j], pool[i]]; }
    const grid = new Map(), cell = Math.max(1, minD), out = [];
    const ok = ([x, y]) => {
      const gx = Math.floor(x / cell), gy = Math.floor(y / cell);
      for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) {
        for (const [px, py] of grid.get(`${gx + dx},${gy + dy}`) || []) if ((px - x) ** 2 + (py - y) ** 2 < minD * minD) return false;
      }
      return true;
    };
    for (const p of pool) {
      if (out.length >= m) break;
      if (!ok(p)) continue;
      out.push(p);
      const k = `${Math.floor(p[0] / cell)},${Math.floor(p[1] / cell)}`;
      (grid.get(k) || grid.set(k, []).get(k)).push(p);
    }
    for (let i = 0; out.length < m && pool.length; i++) out.push(pool[i % pool.length]);   // top up if spacing ran out
    return out;
  };
  const ne = Math.round(n * 0.42), ni = n - ne;
  const dE = Math.max(2, Math.sqrt(edge.length * 1.1 / Math.max(1, ne)) * 1.6);
  const dI = Math.max(2.5, Math.sqrt(inner.length / Math.max(1, ni)) * 0.95);
  const pts = [...pick(edge, ne, dE).map((p) => [...p, 1]), ...pick(inner, ni, dI).map((p) => [...p, 0])];
  const scale = 0.7 / 100;
  const out = pts.map(([x, y, e]) => {
    const i = (y * S + x) * 4;
    return { x: (x - 100) * scale, y: (y - 100) * scale, col: [data[i], data[i + 1], data[i + 2]], edge: e };
  });
  cache.set(key, out);
  return out;
}
