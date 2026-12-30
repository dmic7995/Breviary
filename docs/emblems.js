// emblems.js — the saint's or feast's emblem, sculpted as a 24,000-point relief cloud.
//
// Each emblem is painted in rich goldsmith / illuminated-manuscript relief on a 640 × 640 canvas
// (logical 200 × 200, centre 100, 100) with metallic gradients, velvet/ivory shading, bevelled edges,
// cabochon jewels, and engraved filigree. From that canvas we compute a 3D surface normal field
// (Sobel relief + dome curvature) and sample FULL = 24,000 points (38% sharp contour & internal
// ridge points, 62% relief-weighted interior points). Each point carries [x, y, r, g, b, edge, nx, ny]
// so cloud.js can light the condensed emblem dynamically from the dial's moving sun/moon.

// —— Goldsmith & Manuscript Material Helpers ——
const gradLin = (c, x0, y0, x1, y1, stops) => {
  const g = c.createLinearGradient(x0, y0, x1, y1);
  for (const [o, col] of stops) g.addColorStop(o, col);
  return g;
};
const gradRad = (c, x0, y0, r0, x1, y1, r1, stops) => {
  const g = c.createRadialGradient(x0, y0, r0, x1, y1, r1);
  for (const [o, col] of stops) g.addColorStop(o, col);
  return g;
};
const goldGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#fff0b8"], [0.22, "#e5b84b"], [0.55, "#c48d24"], [0.82, "#8f5e12"], [1.0, "#d8a83c"],
]);
const ivoryGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#fffdf5"], [0.35, "#f5ead0"], [0.75, "#dfd0ab"], [1.0, "#baa67d"],
]);
const crimsonGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#df3b4c"], [0.35, "#ad192a"], [0.78, "#720d19"], [1.0, "#4a070f"],
]);
const steelGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#eef3f8"], [0.32, "#b5c1cd"], [0.52, "#6c7885"], [0.75, "#cfd9e2"], [1.0, "#515b66"],
]);
const silverGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#ffffff"], [0.35, "#d6dde4"], [0.72, "#8f9aa6"], [1.0, "#b8c2cc"],
]);
const ebonyGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#4c433b"], [0.35, "#2b2520"], [0.75, "#191512"], [1.0, "#383029"],
]);
const foliageGrad = (c, x0, y0, x1, y1) => gradLin(c, x0, y0, x1, y1, [
  [0.0, "#85ae5c"], [0.45, "#4f7a38"], [1.0, "#29441c"],
]);

const GOLD = "#d4a234", GOLD_HI = "#ffefc0", GOLD_D = "#7d510e", RED = "#a81828",
  IVORY = "#f3e8cc", WHITE = "#fcf8ee", BLUE = "#274785", BROWN = "#5c3317";

const fillStroke = (c, path, fill, stroke = GOLD_D, w = 2.4) => {
  const p = new Path2D(path);
  if (fill) { c.fillStyle = fill; c.fill(p); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = w; c.lineJoin = "round"; c.stroke(p); }
};
const circle = (c, x, y, r, fill, stroke, w = 1.8) => {
  c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2);
  if (fill) { c.fillStyle = fill; c.fill(); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = w; c.stroke(); }
};
const cabochon = (c, x, y, r, hi, mid, dark) => {
  // Bezel + domed gemstone + crisp specular catchlight
  circle(c, x, y, r + 1.4, goldGrad(c, x - r, y - r, x + r, y + r), GOLD_D, 1.1);
  circle(c, x, y, r, gradRad(c, x - r * 0.32, y - r * 0.32, r * 0.1, x, y, r, [[0, hi], [0.45, mid], [1, dark]]), null);
  circle(c, x - r * 0.32, y - r * 0.32, Math.max(0.9, r * 0.28), "rgba(255,255,255,0.88)", null);
};
const pearl = (c, x, y, r) => {
  circle(c, x, y, r, gradRad(c, x - r * 0.35, y - r * 0.35, 0.2, x, y, r, [
    [0, "#ffffff"], [0.55, "#ebe1ca"], [1, "#9a8a6c"],
  ]), "#7c6d52", 0.7);
};
const star5 = (c, x, y, r, fill, stroke = GOLD_D) => {
  c.beginPath();
  for (let k = 0; k < 10; k++) {
    const a = -Math.PI / 2 + (k * Math.PI) / 5, rr = k % 2 ? r * 0.40 : r;
    c.lineTo(x + rr * Math.cos(a), y + rr * Math.sin(a));
  }
  c.closePath();
  c.fillStyle = fill || goldGrad(c, x - r, y - r, x + r, y + r);
  c.fill();
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = 0.9; c.stroke(); }
  circle(c, x, y, r * 0.22, GOLD_HI, null);
};
const rays = (c, x, y, r0, r1, n, w = 2.0) => {
  c.lineCap = "round";
  for (let k = 0; k < n; k++) {
    const a = (k / n) * Math.PI * 2;
    const major = k % 2 === 0;
    const r = major ? r1 : r1 * 0.76;
    const x0 = x + r0 * Math.cos(a), y0 = y + r0 * Math.sin(a);
    const x1 = x + r * Math.cos(a), y1 = y + r * Math.sin(a);
    const g = c.createLinearGradient(x0, y0, x1, y1);
    g.addColorStop(0, major ? "#ffefb8" : "#e5b84b");
    g.addColorStop(0.55, major ? "rgba(212,162,52,0.82)" : "rgba(200,148,44,0.55)");
    g.addColorStop(1, "rgba(180,126,24,0.12)");
    c.strokeStyle = g;
    c.lineWidth = major ? w : w * 0.65;
    c.beginPath(); c.moveTo(x0, y0); c.lineTo(x1, y1); c.stroke();
  }
};

const DRAW = {
  mitre(c) {
    // Fringed silk & gold lappets (infulae) with shadow under the circulus
    for (const [p, gx0, gx1] of [
      ["M72 164L63 195L79 197L87 164Z", 63, 87],
      ["M128 164L137 195L121 197L113 164Z", 113, 137],
    ]) {
      fillStroke(c, p, goldGrad(c, gx0, 164, gx1, 197), GOLD_D, 1.8);
      c.strokeStyle = GOLD_HI; c.lineWidth = 1.2;
      for (let f = 0; f < 4; f++) {
        const fx = gx0 + 4 + f * 4.5;
        c.beginPath(); c.moveTo(fx, 192); c.lineTo(fx, 199); c.stroke();
      }
    }
    // Sculpted ogival ivory silk body with central ridge highlight & side shading
    fillStroke(c, "M46 168L49 108C49 74 70 46 100 13C130 46 151 74 151 108L154 168Z",
      gradLin(c, 46, 90, 154, 90, [[0, "#b8a37b"], [0.22, "#f0e3c2"], [0.46, "#fffcf2"], [0.76, "#e3d2ab"], [1, "#9d8760"]]),
      GOLD_D, 3.2);
    // Subtle damask embroidery scrolls on ivory panels
    c.strokeStyle = "rgba(180,140,58,0.45)"; c.lineWidth = 1.4;
    for (const s of [-1, 1]) {
      c.beginPath();
      c.moveTo(100 + s * 22, 60); c.bezierCurveTo(100 + s * 40, 75, 100 + s * 42, 110, 100 + s * 24, 128);
      c.stroke();
    }
    // Chased gold titulus (vertical orphrey) & circulus (horizontal band)
    c.fillStyle = goldGrad(c, 88, 22, 112, 166); c.fillRect(89, 21, 22, 146);
    c.fillStyle = goldGrad(c, 46, 138, 154, 168); c.fillRect(47, 139, 106, 28);
    // Bevel borders & inner filigree trim
    c.strokeStyle = GOLD_HI; c.lineWidth = 1.4;
    c.strokeRect(90.5, 23, 19, 142); c.strokeRect(48.5, 140.5, 103, 25);
    c.strokeStyle = GOLD_D; c.lineWidth = 2.0;
    c.beginPath(); c.moveTo(47, 139); c.lineTo(153, 139); c.moveTo(47, 167); c.lineTo(153, 167); c.stroke();
    // Ruby enamel cross on titulus + cabochon jewels along circulus
    fillStroke(c, "M96 58H104V72H115V80H104V96H96V80H85V72H96Z", crimsonGrad(c, 85, 58, 115, 96), GOLD_HI, 1.2);
    cabochon(c, 63, 153, 4.6, "#ff7888", RED, "#4c060e");
    cabochon(c, 82, 153, 4.2, "#80d8a8", "#227a4d", "#0e3b24");
    cabochon(c, 100, 153, 5.2, "#ff7888", RED, "#4c060e");
    cabochon(c, 118, 153, 4.2, "#80d8a8", "#227a4d", "#0e3b24");
    cabochon(c, 137, 153, 4.6, "#ff7888", RED, "#4c060e");
    // Tiny pearl trim at top ogive
    for (let k = 0; k < 5; k++) {
      const f = k / 4;
      pearl(c, 100 - f * 48, 18 + f * f * 82, 2.0);
      pearl(c, 100 + f * 48, 18 + f * f * 82, 2.0);
    }
  },

  biretta(c) {
    const ED = "#695d51", HI = "#9b8c7b";
    // Structured wool/silk base band with pleated folds & satin sheen
    fillStroke(c, "M38 172L45 120L155 120L162 172C125 178 75 178 38 172Z",
      gradLin(c, 38, 145, 162, 145, [[0, "#14110f"], [0.25, "#3a322c"], [0.5, "#544940"], [0.78, "#29231e"], [1, "#120f0d"]]),
      ED, 2.6);
    c.strokeStyle = HI; c.lineWidth = 1.6;
    c.beginPath(); c.moveTo(41, 151); c.quadraticCurveTo(100, 156, 159, 151); c.stroke();
    // Three sculpted architectural horns (cornua) with crisp ridge highlights
    fillStroke(c, "M46 120C42 90 54 66 74 58L82 120Z", ebonyGrad(c, 42, 58, 82, 120), HI, 2.2);
    fillStroke(c, "M87 120C84 84 91 58 100 52C109 58 116 84 113 120Z",
      gradLin(c, 85, 86, 115, 86, [[0, "#1d1815"], [0.45, "#594e45"], [1, "#191512"]]), HI, 2.4);
    fillStroke(c, "M118 120L126 58C146 66 158 90 154 120Z", ebonyGrad(c, 118, 58, 158, 120), HI, 2.2);
    // Piped silk ribs
    c.strokeStyle = "#b5a491"; c.lineWidth = 1.3;
    c.beginPath(); c.moveTo(74, 58); c.lineTo(80, 119); c.moveTo(100, 53); c.lineTo(100, 119); c.moveTo(126, 58); c.lineTo(120, 119); c.stroke();
    // Silk pompom tuft with radial fibrous highlights
    c.strokeStyle = HI; c.lineWidth = 2.2; c.beginPath(); c.moveTo(100, 52); c.lineTo(100, 44); c.stroke();
    circle(c, 100, 35, 13.5, gradRad(c, 95, 30, 2, 100, 35, 14, [[0, "#75675a"], [0.5, "#362e28"], [1, "#151210"]]), HI, 2.0);
    for (let k = 0; k < 12; k++) {
      const a = (k / 12) * Math.PI * 2;
      c.strokeStyle = k % 2 ? HI : "#4b4139"; c.lineWidth = 1.2;
      c.beginPath(); c.moveTo(100 + 3 * Math.cos(a), 35 + 3 * Math.sin(a));
      c.lineTo(100 + 11.5 * Math.cos(a), 35 + 11.5 * Math.sin(a)); c.stroke();
    }
  },

  lily(c) {
    // Botanical arched stems with light/shadow edges
    c.lineCap = "round";
    for (const [x1, y1, cx, cy] of [[100, 58, 100, 120], [64, 88, 82, 142], [136, 88, 118, 142]]) {
      c.strokeStyle = foliageGrad(c, 70, 60, 130, 190); c.lineWidth = 4.5;
      c.beginPath(); c.moveTo(100, 192); c.quadraticCurveTo(cx, cy, x1, y1); c.stroke();
      c.strokeStyle = "rgba(195,228,145,0.55)"; c.lineWidth = 1.2;
      c.beginPath(); c.moveTo(99, 190); c.quadraticCurveTo(cx - 1, cy, x1 - 1, y1); c.stroke();
    }
    // Lanceolate leaves with central midrib
    for (const [x, y, rx, ry, a] of [[81, 162, 6, 20, -0.82], [119, 162, 6, 20, 0.82], [90, 130, 5, 17, -0.62], [110, 128, 5, 17, 0.62]]) {
      c.save(); c.translate(x, y); c.rotate(a);
      c.beginPath(); c.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
      c.fillStyle = foliageGrad(c, -rx, -ry, rx, ry); c.fill();
      c.strokeStyle = "#26401a"; c.lineWidth = 1.1; c.stroke();
      c.strokeStyle = "#a9ce7e"; c.lineWidth = 0.9;
      c.beginPath(); c.moveTo(0, -ry * 0.8); c.lineTo(0, ry * 0.8); c.stroke();
      c.restore();
    }
    // Three luminous trumpet-shaped Madonna lilies with shaded inner throats & golden anthers
    for (const [x, y, sc] of [[100, 60, 1.08], [64, 90, 0.94], [136, 90, 0.94]]) {
      c.save(); c.translate(x, y); c.scale(sc, sc);
      for (const [dx, dy, rx, ry, a] of [
        [-15, -10, 7.5, 19, -0.68], [15, -10, 7.5, 19, 0.68],
        [-7, -18, 7.5, 20, -0.25], [7, -18, 7.5, 20, 0.25], [0, -16, 8, 21, 0],
      ]) {
        c.save(); c.translate(dx, dy); c.rotate(a);
        c.beginPath(); c.ellipse(0, 0, rx, ry, 0, 0, Math.PI * 2);
        c.fillStyle = gradLin(c, 0, ry, 0, -ry, [[0, "#e0cf9b"], [0.35, "#faf4e2"], [0.85, "#ffffff"], [1, "#f2ead4"]]);
        c.fill();
        c.strokeStyle = "#b59656"; c.lineWidth = 1.3; c.stroke();
        c.restore();
      }
      // Golden stamens & pollen anthers
      c.strokeStyle = "#c49b36"; c.lineWidth = 1.1;
      for (const [sx, sy] of [[-6, -32], [0, -35], [6, -32]]) {
        c.beginPath(); c.moveTo(0, -10); c.quadraticCurveTo(sx * 0.4, -22, sx, sy); c.stroke();
        circle(c, sx, sy, 2.6, goldGrad(c, sx - 2, sy - 2, sx + 2, sy + 2), GOLD_D, 0.7);
      }
      c.restore();
    }
  },

  swords(c) {
    for (const a of [-0.62, 0.62]) {
      c.save(); c.translate(100, 102); c.rotate(a);
      // Hollow-ground bevelled steel blade with central ridge highlight
      fillStroke(c, "M-6.5 34L-5.5 -64L0 -86L5.5 -64L6.5 34Z", steelGrad(c, -6.5, 0, 6.5, 0), "#46505a", 1.8);
      c.strokeStyle = "#ffffff"; c.lineWidth = 1.6;
      c.beginPath(); c.moveTo(0, 30); c.lineTo(0, -78); c.stroke();
      // Fluted gilt quillons (crossguard) with turned finials
      fillStroke(c, "M-30 34C-20 38 20 38 30 34L27 43C18 45 -18 45 -27 43Z", goldGrad(c, -30, 34, 30, 44), GOLD_D, 1.8);
      circle(c, -29, 38.5, 3.6, goldGrad(c, -32, 35, -26, 42), GOLD_D, 1.1);
      circle(c, 29, 38.5, 3.6, goldGrad(c, 26, 35, 32, 42), GOLD_D, 1.1);
      // Cord-wrapped leather grip
      c.fillStyle = gradLin(c, -5, 43, 5, 43, [[0, "#3a1d0b"], [0.45, "#874e28"], [1, "#331909"]]);
      c.fillRect(-4.5, 43, 9, 26);
      c.strokeStyle = GOLD; c.lineWidth = 1.0;
      for (let gy = 47; gy <= 66; gy += 5) { c.beginPath(); c.moveTo(-4.5, gy); c.lineTo(4.5, gy + 2); c.stroke(); }
      // Faceted scent-stopper pommel with ruby inset
      circle(c, 0, 75, 8.2, goldGrad(c, -8, 67, 8, 83), GOLD_D, 1.8);
      cabochon(c, 0, 75, 3.4, "#ff7888", RED, "#4a060e");
      c.restore();
    }
  },

  sword(c) {
    c.save(); c.translate(100, 100);
    // Broad ceremonial sword of St. Paul / St. Michael
    fillStroke(c, "M-8 38L-6.5 -66L0 -89L6.5 -66L8 38Z", steelGrad(c, -8, 0, 8, 0), "#46505a", 2.0);
    // Engraved fuller groove + specular central ridge
    c.strokeStyle = "#525c66"; c.lineWidth = 2.6; c.beginPath(); c.moveTo(0, 32); c.lineTo(0, -45); c.stroke();
    c.strokeStyle = "#ffffff"; c.lineWidth = 1.5; c.beginPath(); c.moveTo(-1, 32); c.lineTo(-1, -82); c.stroke();
    // Chased gilt crossguard
    fillStroke(c, "M-36 38C-22 42 22 42 36 38L32 49C18 51 -18 51 -32 49Z", goldGrad(c, -36, 38, 36, 50), GOLD_D, 2.0);
    circle(c, -35, 43.5, 4.5, goldGrad(c, -39, 39, -31, 48), GOLD_D, 1.3);
    circle(c, 35, 43.5, 4.5, goldGrad(c, 31, 39, 39, 48), GOLD_D, 1.3);
    cabochon(c, 0, 44, 4.0, "#ff7888", RED, "#4a060e");
    // Wire-bound crimson leather grip
    c.fillStyle = crimsonGrad(c, -5.5, 49, 5.5, 80); c.fillRect(-5.5, 49, 11, 30);
    c.strokeStyle = GOLD_HI; c.lineWidth = 1.1;
    for (let gy = 53; gy <= 75; gy += 5.5) { c.beginPath(); c.moveTo(-5.5, gy); c.lineTo(5.5, gy + 2.5); c.stroke(); }
    circle(c, 0, 86, 9, goldGrad(c, -9, 77, 9, 95), GOLD_D, 2.0);
    circle(c, 0, 86, 4, GOLD_HI, GOLD_D, 1.0);
    c.restore();
  },

  crown(c) {
    // Martyr's crown: glossy crimson droplets with specular catchlights
    for (const [x, len] of [[58, 34], [79, 54], [100, 42], [121, 58], [142, 32]]) {
      const y = 116 + len;
      c.strokeStyle = crimsonGrad(c, x, 112, x, y); c.lineWidth = 2.8;
      c.beginPath(); c.moveTo(x, 112); c.lineTo(x, y - 8); c.stroke();
      fillStroke(c, `M${x} ${y - 15}C${x + 3.5} ${y - 6} ${x + 8.5} ${y + 1} ${x} ${y + 9}C${x - 8.5} ${y + 1} ${x - 3.5} ${y - 6} ${x} ${y - 15}Z`,
        gradRad(c, x - 2.2, y - 1, 0.5, x, y, 9, [[0, "#ff8896"], [0.4, "#c61c2e"], [1, "#5c0711"]]), "#5c0711", 0.8);
      circle(c, x - 2.3, y - 1, 1.4, "rgba(255,255,255,0.85)", null);
    }
    // Back rim of crown (gives 3D cylindrical depth)
    fillStroke(c, "M50 108C75 94 125 94 150 108L150 116L50 116Z", "#7d510e", GOLD_D, 1.5);
    // Front chased gold circlet & trefoil fleurons
    fillStroke(c, "M44 116L44 56L67 82L83 38L100 68L117 38L133 82L156 56L156 116C125 122 75 122 44 116Z",
      goldGrad(c, 44, 78, 156, 78), GOLD_D, 2.6);
    c.strokeStyle = GOLD_HI; c.lineWidth = 1.6;
    c.beginPath(); c.moveTo(46, 95); c.quadraticCurveTo(100, 101, 154, 95); c.stroke();
    c.strokeStyle = GOLD_D; c.lineWidth = 2.0;
    c.beginPath(); c.moveTo(45, 98); c.quadraticCurveTo(100, 104, 155, 98); c.stroke();
    // Cabochon rubies & sapphires + pearl finials
    cabochon(c, 64, 108, 5.4, "#ff7888", RED, "#4a060e");
    cabochon(c, 100, 110, 6.2, "#7aa8ff", BLUE, "#12244a");
    cabochon(c, 136, 108, 5.4, "#ff7888", RED, "#4a060e");
    for (const [x, y] of [[44, 52], [83, 34], [117, 34], [156, 52]]) pearl(c, x, y, 4.8);
  },

  tiara(c) {
    // Fringed papal lappets
    for (const [p, gx0, gx1] of [
      ["M75 166L68 196L80 197L86 166Z", 68, 86],
      ["M125 166L132 196L120 197L114 166Z", 114, 132],
    ]) fillStroke(c, p, goldGrad(c, gx0, 166, gx1, 197), GOLD_D, 1.8);
    // Beehive silver-ivory cloth-of-silver body with cylindrical shading
    fillStroke(c, "M62 170C58 116 72 64 100 46C128 64 142 116 138 170C118 176 82 176 62 170Z",
      gradLin(c, 60, 110, 140, 110, [[0, "#b8ac92"], [0.28, "#f3ebd6"], [0.48, "#ffffff"], [0.78, "#ddd2b8"], [1, "#9a8e76"]]),
      GOLD_D, 2.6);
    // Three dimensional golden crowns (triregnum) with jewel studs & fleurons
    for (const [y, w] of [[158, 39], [123, 34], [89, 25]]) {
      fillStroke(c, `M${100 - w} ${y - 6}Q100 ${y + 3} ${100 + w} ${y - 6}L${100 + w} ${y + 6}Q100 ${y + 15} ${100 - w} ${y + 6}Z`,
        goldGrad(c, 100 - w, y, 100 + w, y), GOLD_D, 1.8);
      for (let k = -2; k <= 2; k++) {
        const sx = 100 + k * w * 0.44;
        star5(c, sx, y - 9, 4.4, goldGrad(c, sx - 4, y - 13, sx + 4, y - 5), GOLD_D);
        if (k % 2 === 0) cabochon(c, sx, y + 3, 2.8, "#ff7888", RED, "#4a060e");
        else pearl(c, sx, y + 3, 2.3);
      }
    }
    // Globus cruciger at apex
    circle(c, 100, 46, 7.2, goldGrad(c, 93, 39, 107, 53), GOLD_D, 1.6);
    fillStroke(c, "M97 12H103V21H112V27H103V40H97V27H88V21H97Z", goldGrad(c, 88, 12, 112, 40), GOLD_D, 1.4);
  },

  keys(c) {
    // Interlaced crimson silk cord tying the crossed keys of St. Peter
    c.strokeStyle = crimsonGrad(c, 68, 110, 132, 165); c.lineWidth = 4.2; c.lineCap = "round";
    c.beginPath(); c.moveTo(72, 132); c.quadraticCurveTo(100, 118, 128, 132); c.stroke();
    for (const [a, isGold] of [[-0.58, true], [0.58, false]]) {
      c.save(); c.translate(100, 100); c.rotate(a);
      const metal = isGold ? goldGrad(c, -18, -80, 18, 80) : silverGrad(c, -18, -80, 18, 80);
      const dark = isGold ? GOLD_D : "#5a636d";
      // Quatrefoil bow
      circle(c, 0, 62, 16.5, null, metal, 7.5);
      circle(c, 0, 62, 16.5, null, dark, 1.5);
      circle(c, 0, 62, 9.5, null, dark, 1.2);
      // Turned shaft + decorative collars
      fillStroke(c, "M-4.2 -78H4.2V48H-4.2Z", metal, dark, 1.4);
      fillStroke(c, "M-7 38H7V44H-7Z M-6.5 -10H6.5V-4H-6.5Z", metal, dark, 1.2);
      // Pierced bit (ward) forming a subtle cross cutout
      fillStroke(c, "M4 -78H26V-50H4V-58H16V-62H4V-66H16V-70H4Z", metal, dark, 1.4);
      c.restore();
    }
    // Cord tassel knot at intersection
    cabochon(c, 100, 118, 4.5, "#ff7888", RED, "#4a060e");
  },

  book(c) {
    // Rich crimson leather binding boards + gold corner clasps
    fillStroke(c, "M22 148C50 139 82 142 100 158C118 142 150 139 178 148L178 160C150 150 118 153 100 169C82 153 50 150 22 160Z",
      crimsonGrad(c, 22, 140, 178, 168), GOLD_D, 2.2);
    // Gilt fore-edges (stacked vellum thickness)
    fillStroke(c, "M26 144C52 135 82 138 100 153C118 138 148 135 174 144L174 150C148 141 118 144 100 159C82 144 52 141 26 150Z",
      goldGrad(c, 26, 138, 174, 158), GOLD_D, 1.2);
    // Curved vellum pages with spine gutter shadow
    fillStroke(c, "M100 152C80 138 50 138 28 146L28 62C50 54 80 54 100 70Z",
      gradLin(c, 28, 100, 100, 100, [[0, "#f2e7ca"], [0.65, "#fffcf2"], [0.9, "#dfd0aa"], [1, "#a6926c"]]), GOLD_D, 2.4);
    fillStroke(c, "M100 152C120 138 150 138 172 146L172 62C150 54 120 54 100 70Z",
      gradLin(c, 100, 100, 172, 100, [[0, "#9c8762"], [0.14, "#e3d4b0"], [0.45, "#fffcf2"], [1, "#e8d9b5"]]), GOLD_D, 2.4);
    // Illuminated rubric lines & gilded drop-cap miniature
    fillStroke(c, "M40 72H56V89H40Z", crimsonGrad(c, 40, 72, 56, 89), GOLD, 1.8);
    c.fillStyle = GOLD_HI; c.fillRect(45, 76, 6, 9);
    c.strokeStyle = "#6c5b43"; c.lineWidth = 1.9;
    for (let k = 0; k < 6; k++) {
      const y = 78 + k * 10.5;
      c.beginPath(); c.moveTo(k < 2 ? 60 : 40, y - 2); c.quadraticCurveTo(72, y - 7, 92, y + 2); c.stroke();
      c.beginPath(); c.moveTo(108, y + 2); c.quadraticCurveTo(132, y - 7, 160, y - 2); c.stroke();
    }
    // Silk ribbon bookmark trailing from spine
    fillStroke(c, "M98 154L94 186L100 180L106 186L102 154Z", crimsonGrad(c, 94, 154, 106, 186), GOLD_D, 1.1);
  },

  stars(c) {
    // Marian glory: subtle celestial nimbus + crown of twelve sculpted gold stars + illuminated Auspice Maria monogram
    rays(c, 100, 100, 44, 88, 24, 1.6);
    for (let k = 0; k < 12; k++) {
      const a = -Math.PI / 2 + (k / 12) * Math.PI * 2;
      star5(c, 100 + 70 * Math.cos(a), 100 + 70 * Math.sin(a), 11.5, null, GOLD_D);
    }
    c.save();
    c.font = "italic 700 94px Georgia, 'Times New Roman', serif";
    c.textAlign = "center"; c.textBaseline = "middle";
    c.fillStyle = gradLin(c, 60, 56, 140, 154, [[0, "#6692e0"], [0.42, "#2b4f96"], [1, "#12244c"]]);
    c.fillText("M", 100, 106);
    c.strokeStyle = goldGrad(c, 60, 56, 140, 154); c.lineWidth = 2.4; c.strokeText("M", 100, 106);
    c.restore();
  },

  star(c) {
    // Star of Bethlehem: multi-layered 16-point faceted star with brilliant corona & golden tail
    rays(c, 100, 82, 22, 86, 32, 1.5);
    c.beginPath();
    for (let k = 0; k < 16; k++) {
      const a = -Math.PI / 2 + (k * Math.PI) / 8, long = k % 2 === 0;
      const r = !long ? 16 : k === 8 ? 96 : k % 4 === 0 ? 64 : 42;
      c.lineTo(100 + r * Math.cos(a), 82 + r * Math.sin(a));
    }
    c.closePath();
    c.fillStyle = gradRad(c, 100, 82, 4, 100, 82, 86, [[0, "#ffffff"], [0.22, "#ffefc0"], [0.55, "#d8a532"], [1, "#8f5d10"]]);
    c.fill(); c.strokeStyle = GOLD_D; c.lineWidth = 2.2; c.stroke();
    // Faceted inner star bevels
    c.strokeStyle = GOLD_HI; c.lineWidth = 1.4;
    for (let k = 0; k < 8; k++) {
      const a = -Math.PI / 2 + (k * Math.PI) / 4;
      const r = k === 4 ? 90 : k % 2 === 0 ? 60 : 38;
      c.beginPath(); c.moveTo(100, 82); c.lineTo(100 + r * Math.cos(a), 82 + r * Math.sin(a)); c.stroke();
    }
    circle(c, 100, 82, 11, gradRad(c, 97, 79, 1, 100, 82, 11, [[0, "#ffffff"], [0.6, "#fff2c6"], [1, "#d4a234"]]), null);
  },

  cross(c) {
    // Processional / altar cross fleury with bevelled gilt arms, radiant glory & central ruby cabochon
    rays(c, 100, 78, 28, 86, 28, 2.0);
    // Flared gold cross body
    const arm = "M91 26L100 18L109 26L108 68L142 69L150 78L142 87L108 88L111 176L100 184L89 176L92 88L58 87L50 78L58 69L92 68Z";
    fillStroke(c, arm, goldGrad(c, 50, 18, 150, 184), GOLD_D, 2.8);
    // Bevelled inner ridge lines giving faceted 3D gold relief
    c.strokeStyle = GOLD_HI; c.lineWidth = 1.8;
    c.beginPath();
    c.moveTo(100, 22); c.lineTo(100, 180);
    c.moveTo(54, 78); c.lineTo(146, 78);
    c.stroke();
    // Terminal pearls & central ruby boss
    for (const [x, y] of [[100, 24], [144, 78], [56, 78], [100, 174]]) pearl(c, x, y, 3.6);
    cabochon(c, 100, 78, 7.5, "#ff7888", RED, "#4a060e");
  },

  thorns(c) {
    // Woven 3D crown of thorns: intertwined twisted bramble strands + sharp shaded thorns + ruby drops
    for (const [rot, col, w] of [[0.0, "#473720", 11], [0.06, "#78603c", 7], [-0.05, "#a08558", 3.5]]) {
      c.strokeStyle = col; c.lineWidth = w;
      c.beginPath(); c.ellipse(100, 102, 66, 33, rot, 0, Math.PI * 2); c.stroke();
    }
    // Braided diagonal twine texture
    c.strokeStyle = "#3a2c18"; c.lineWidth = 2.0;
    for (let k = 0; k < 24; k++) {
      const a = (k / 24) * Math.PI * 2;
      const x = 100 + 66 * Math.cos(a), y = 102 + 33 * Math.sin(a);
      c.beginPath(); c.moveTo(x - 4, y - 4); c.lineTo(x + 4, y + 4); c.stroke();
    }
    // Sharp tapered thorns
    for (let k = 0; k < 20; k++) {
      const a = (k / 20) * Math.PI * 2, x = 100 + 66 * Math.cos(a), y = 102 + 33 * Math.sin(a);
      const nx = Math.cos(a), ny = Math.sin(a) * 1.45, m = Math.hypot(nx, ny), s = k % 2 ? 1 : -1;
      const tipX = x + s * 16 * nx / m, tipY = y + s * 16 * ny / m;
      fillStroke(c, `M${x - 4 * ny / m} ${y + 4 * nx / m}L${tipX} ${tipY}L${x + 4 * ny / m} ${y - 4 * nx / m}Z`,
        gradLin(c, x, y, tipX, tipY, [[0, "#473720"], [0.6, "#8c7148"], [1, "#382814"]]), "#2f2210", 0.9);
    }
    // Three glossy crimson drops below
    for (const [x, y] of [[72, 152], [100, 160], [128, 152]]) {
      fillStroke(c, `M${x} ${y - 10}C${x + 3} ${y - 3} ${x + 6.5} ${y + 2} ${x} ${y + 7}C${x - 6.5} ${y + 2} ${x - 3} ${y - 3} ${x} ${y - 10}Z`,
        gradRad(c, x - 1.5, y, 0.4, x, y, 7, [[0, "#ff8896"], [0.45, RED], [1, "#520710"]]), null);
    }
  },

  dove(c) {
    // Descending Paraclete: golden glory rays, cruciform nimbus, layered feathered wings & tail
    rays(c, 100, 100, 42, 92, 28, 1.8);
    // Cruciform golden nimbus behind head
    circle(c, 100, 64, 21, gradRad(c, 100, 64, 6, 100, 64, 21, [[0, "rgba(255,240,184,0.6)"], [1, "rgba(201,150,46,0.1)"]]), GOLD, 2.6);
    c.strokeStyle = GOLD; c.lineWidth = 2.6;
    c.beginPath(); c.moveTo(100, 44); c.lineTo(100, 64); c.moveTo(80, 64); c.lineTo(120, 64); c.stroke();
    // Layered wings with sculpted feather barbs
    for (const s of [1, -1]) {
      fillStroke(c, `M100 90C${100 - 22 * s} 68 ${100 - 56 * s} 56 ${100 - 86 * s} 62C${100 - 66 * s} 76 ${100 - 50 * s} 88 ${100 - 34 * s} 100C${100 - 50 * s} 98 ${100 - 62 * s} 103 ${100 - 70 * s} 112C${100 - 46 * s} 116 ${100 - 22 * s} 112 100 108Z`,
        gradLin(c, 100, 62, 100 - 84 * s, 112, [[0, "#ffffff"], [0.55, "#f3ebd6"], [1, "#cfc09e"]]), GOLD_D, 1.8);
      c.strokeStyle = "rgba(166,136,80,0.6)"; c.lineWidth = 1.2;
      for (let f = 0; f < 4; f++) {
        c.beginPath(); c.moveTo(100 - (24 + f * 12) * s, 86 + f * 4);
        c.quadraticCurveTo(100 - (48 + f * 8) * s, 72 + f * 8, 100 - (76 - f * 4) * s, 68 + f * 12); c.stroke();
      }
    }
    // Fan tail & sculpted plump breast + head
    fillStroke(c, "M89 124L80 160L93 153L100 162L107 153L120 160L111 124Z", ivoryGrad(c, 80, 124, 120, 162), GOLD_D, 1.8);
    c.beginPath(); c.ellipse(100, 102, 14, 30, 0, 0, Math.PI * 2);
    c.fillStyle = gradRad(c, 96, 92, 2, 100, 102, 30, [[0, "#ffffff"], [0.6, "#f5ecd6"], [1, "#c8b794"]]); c.fill();
    c.strokeStyle = GOLD_D; c.lineWidth = 1.8; c.stroke();
    circle(c, 100, 66, 10.5, gradRad(c, 97, 63, 1, 100, 66, 11, [[0, "#ffffff"], [0.65, "#f4ebd4"], [1, "#c7b590"]]), GOLD_D, 1.8);
    fillStroke(c, "M98 73L100 80L102 73Z", GOLD, GOLD_D, 0.8);
  },

  chalice(c) {
    // Radiant Eucharist Host above chalice with subtle embossed cross
    rays(c, 100, 56, 25, 56, 28, 1.8);
    circle(c, 100, 56, 22, gradRad(c, 94, 50, 2, 100, 56, 22, [[0, "#ffffff"], [0.7, "#faf3e0"], [1, "#dfd0aa"]]), GOLD_D, 2.2);
    c.strokeStyle = "rgba(180,140,58,0.72)"; c.lineWidth = 2.6;
    c.beginPath(); c.moveTo(100, 42); c.lineTo(100, 70); c.moveTo(88, 52); c.lineTo(112, 52); c.stroke();
    // Lathe-turned golden chalice cup with realistic cylindrical metallic reflection
    fillStroke(c, "M64 90C64 124 83 136 100 138C117 136 136 124 136 90Z",
      gradLin(c, 64, 110, 136, 110, [[0, "#85550f"], [0.22, "#e5b84b"], [0.38, "#fff4c7"], [0.62, "#c68e23"], [0.85, "#87560f"], [1, "#d9a93c"]]),
      GOLD_D, 2.4);
    // Engraved calyx cup overlay
    fillStroke(c, "M70 118C78 131 90 137 100 138C110 137 122 131 130 118C120 124 110 120 100 127C90 120 80 124 70 118Z",
      goldGrad(c, 70, 118, 130, 138), GOLD_HI, 1.1);
    // Lip rim highlight
    c.strokeStyle = GOLD_HI; c.lineWidth = 2.0; c.beginPath(); c.moveTo(65, 91); c.lineTo(135, 91); c.stroke();
    // Stem + chased knop with jewels
    fillStroke(c, "M95 138H105V166H95Z", goldGrad(c, 95, 138, 105, 166), GOLD_D, 1.6);
    circle(c, 100, 151, 9.5, gradRad(c, 96, 147, 1, 100, 151, 10, [[0, "#fff4c7"], [0.5, "#d4a234"], [1, "#7d510e"]]), GOLD_D, 1.8);
    cabochon(c, 100, 151, 3.4, "#ff7888", RED, "#4a060e");
    // Stepped domed foot
    fillStroke(c, "M66 184C76 164 124 164 134 184Z",
      gradLin(c, 66, 174, 134, 174, [[0, "#85550f"], [0.3, "#f7d97e"], [0.55, "#c68e23"], [1, "#7c4e0d"]]), GOLD_D, 2.4);
    c.strokeStyle = GOLD_HI; c.lineWidth = 1.4; c.beginPath(); c.moveTo(69, 182); c.lineTo(131, 182); c.stroke();
  },

  heart(c) {
    // Sacred Heart: radiant glory behind, living layered flame + cross, sculpted crimson heart, 3D crown of thorns
    rays(c, 100, 96, 46, 90, 24, 1.6);
    // Multi-layered golden-amber flame
    fillStroke(c, "M86 68C78 48 94 36 100 18C108 36 122 48 114 68Z",
      gradLin(c, 100, 18, 100, 68, [[0, "#fff6cc"], [0.4, "#f4b938"], [1, "#c95318"]]), GOLD_D, 1.8);
    fillStroke(c, "M93 66C90 52 97 44 100 32C104 44 110 52 107 66Z", "#fff4c2", null);
    // Cross rising from the flame
    fillStroke(c, "M97.5 6H102.5V28H97.5Z M90 12H110V17H90Z", goldGrad(c, 90, 6, 110, 28), GOLD_D, 1.2);
    // Back half of crown of thorns
    c.strokeStyle = "#473720"; c.lineWidth = 6;
    c.beginPath(); c.ellipse(100, 105, 52, 11, -0.1, Math.PI, Math.PI * 2); c.stroke();
    // Sculpted anatomical crimson heart with glossy upper-left highlight & wound
    fillStroke(c, "M100 174C38 132 40 66 78 66C92 66 100 79 100 92C100 79 108 66 122 66C160 66 162 132 100 174Z",
      gradRad(c, 80, 90, 8, 100, 118, 72, [[0, "#f04c5c"], [0.35, "#b81a2c"], [0.75, "#780d1a"], [1, "#45050d"]]),
      "#4f0710", 2.8);
    // Lance wound & luminous drop
    c.strokeStyle = "#3b0309"; c.lineWidth = 2.5;
    c.beginPath(); c.moveTo(118, 118); c.lineTo(132, 130); c.stroke();
    // Front woven half of crown of thorns wrapping over the heart
    c.strokeStyle = "#6e5834"; c.lineWidth = 6.5;
    c.beginPath(); c.ellipse(100, 106, 52, 11, -0.1, 0, Math.PI); c.stroke();
    c.strokeStyle = "#a38858"; c.lineWidth = 2.2;
    c.beginPath(); c.ellipse(100, 105, 52, 11, -0.1, 0.1, Math.PI - 0.1); c.stroke();
  },

  wings(c) {
    // Seraphic wings: layered primary, secondary, and golden covert feathers
    for (const s of [1, -1]) {
      c.save(); c.translate(100, 96); c.scale(s, 1);
      // Primary outer flight feathers
      for (let k = 0; k < 7; k++) {
        const a = -1.02 + k * 0.30, len = 88 - k * 8.5;
        c.save(); c.rotate(a);
        c.beginPath(); c.ellipse(len / 2 + 6, 0, len / 2, 9.2 - k * 0.45, 0, 0, Math.PI * 2);
        c.fillStyle = gradLin(c, 6, 0, len + 6, 0, [[0, "#d6c59e"], [0.35, "#faf3e0"], [0.85, "#ffffff"], [1, "#e2d4b4"]]);
        c.fill(); c.strokeStyle = GOLD_D; c.lineWidth = 1.6; c.stroke();
        // Feather rachis (quill shaft)
        c.strokeStyle = "rgba(180,145,75,0.65)"; c.lineWidth = 1.0;
        c.beginPath(); c.moveTo(8, 0); c.lineTo(len + 2, 0); c.stroke();
        c.restore();
      }
      // Golden upper covert tier
      for (let k = 0; k < 5; k++) {
        const a = -0.92 + k * 0.28, len = 48 - k * 4.5;
        c.save(); c.rotate(a);
        c.beginPath(); c.ellipse(len / 2 + 5, 0, len / 2, 6.2 - k * 0.3, 0, 0, Math.PI * 2);
        c.fillStyle = goldGrad(c, 5, -6, len + 5, 6); c.fill();
        c.strokeStyle = GOLD_D; c.lineWidth = 1.2; c.stroke();
        c.restore();
      }
      c.restore();
    }
    // Central radiant golden boss
    circle(c, 100, 96, 12, goldGrad(c, 88, 84, 112, 108), GOLD_D, 2.0);
    cabochon(c, 100, 96, 5.2, "#7aa8ff", BLUE, "#12244a");
  },

  triangle(c) {
    // Most Holy Trinity: radiant golden glory, bevelled equilateral gold triangle, all-seeing eye in sapphire & ivory
    rays(c, 100, 104, 52, 94, 32, 1.8);
    // Outer & inner bevelled triangle frame
    fillStroke(c, "M100 28L168 148L32 148Z", null, goldGrad(c, 32, 28, 168, 148), 11);
    fillStroke(c, "M100 28L168 148L32 148Z", null, GOLD_HI, 2.4);
    fillStroke(c, "M100 35L161 143L39 143Z", null, GOLD_D, 1.8);
    // Sculpted eye at centroid
    fillStroke(c, "M74 110Q100 90 126 110Q100 130 74 110Z", ivoryGrad(c, 74, 96, 126, 124), GOLD_D, 2.2);
    circle(c, 100, 110, 11, gradRad(c, 97, 107, 1, 100, 110, 11, [[0, "#7eb0ff"], [0.55, BLUE], [1, "#102044"]]), GOLD_D, 1.2);
    circle(c, 100, 110, 4.5, "#0d1118", null);
    circle(c, 96.5, 106.5, 2.2, "#ffffff", null);
  },
};
export const EMBLEMS = Object.keys(DRAW);

// —— which emblem(s) for the day ——
const SOLDIERS = /\b(Georgii|Sebastiani|Mauritii|Victoris|Theodori|Mennæ|Eustachii|Hadriani|Gereonis|Longini|Marcelli Centurionis|Martini Papæ)\b/;
export function emblemFor(day) {
  const t = (day?.primary?.title || "").replace(/\s+/g, " ")
    .replace(/\b[IVXL]+\b(?=\s+(die|infra|post|Adventus|Quadragesimæ|Paschæ|in|Dominica))/g, "")
    .replace(/\b(Dominica|Feria|Diei|Hebd\.?)\s+[IVXL]+\b/g, "$1")
    .replace(/\bB\.? ?M\.? ?V\.?/g, "BVM");
  const season = day?.season || "";
  const has = (re) => re.test(t);
  if (has(/Corporis Christi/)) return ["chalice"];
  if (has(/Cordis/)) return ["heart"];
  if (has(/Trinitat/)) return ["triangle"];
  if (has(/Pentecost(es|e)\b/) && !has(/post Pentecosten/)) return ["dove"];
  if (has(/Cruc/)) return ["cross"];
  if (has(/Nativitat.*(Domini|D\. N\.)|In Nativitate|Octavam Nativitatis|Circumcisio|Epiphan|Nominis/)) return ["star"];
  if (has(/Innocentium/)) return ["crown"];
  if (has(/D\.? ?N\.? ?J\.? ?C|Domini\b|Jesu|Christi|Salvatoris|Resurrection|Pasch|Ascension|Transfigur|Redemptoris/)) return ["cross"];
  if (has(/Joseph|Sponsi/)) return ["lily"];
  if (!/^SS?\. /.test(t) && has(/Mariæ|B\. ?M\. ?V|BVM|Immaculat|Assumption|Annuntiation|Purification|Rosarii|Dolorum/)) return ["stars"];
  if (has(/Mich(ae|æ|a)lis/)) return ["sword"];
  if (has(/Angel|Archang|\bArch\b/)) return ["wings"];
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
  if (/Nativitas|Epiphania/.test(season)) return ["star"];
  if (/Quadragesima|Passionis|Septuagesima/.test(season)) return ["thorns"];
  return ["cross"];
}

// —— Sculptural Relief Point Sampling ——
// Samples each emblem at 640 × 640 into FULL = 24,000 points with stride 8:
//   [x, y, r, g, b, edge, nx, ny]
// Contours AND internal luminance ridges (engraved filigree, bevels, jewel rims) get ~38% of
// points so every emblem condenses into a razor-sharp chased-metal / illuminated sculpture.
export const FULL = 24000;
export const STRIDE = 8;
let seed = 7;
const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
const cache = new Map();

function sampleFull(names) {
  const key = names.join("+");
  if (cache.has(key)) return cache.get(key);
  const S = 640, k = S / 200, cv = document.createElement("canvas");
  cv.width = cv.height = S;
  const c = cv.getContext("2d", { willReadFrequently: true });
  c.scale(k, k);
  if (names.length === 1) DRAW[names[0]](c);
  else names.forEach((nm, i) => {
    c.save(); c.translate(i ? 88 : -4, 42); c.scale(0.58, 0.58); DRAW[nm](c); c.restore();
  });
  const { data } = c.getImageData(0, 0, S, S);
  const lumAt = (x, y) => {
    if (x < 0 || y < 0 || x >= S || y >= S) return 0;
    const p = (y * S + x) * 4;
    return (data[p + 3] / 255) * (0.2126 * data[p] + 0.7152 * data[p + 1] + 0.0722 * data[p + 2]) / 255;
  };
  const A = (x, y) => (x < 0 || y < 0 || x >= S || y >= S ? 0 : data[(y * S + x) * 4 + 3]);
  const inside = (x, y) => A(x, y) >= 95;

  // Classify silhouette contour + high-gradient internal ridge points (engraved lines, jewel rims)
  const edge = [];
  let area = 0;
  const o = 3;
  for (let y = 2; y < S - 2; y++) for (let x = 2; x < S - 2; x++) {
    if (!inside(x, y)) continue;
    area++;
    const isSil = A(x - o, y) < 55 || A(x + o, y) < 55 || A(x, y - o) < 55 || A(x, y + o) < 55;
    if (isSil) {
      edge.push([x, y, 1]);
    } else if (((x + y) & 1) === 0) {
      // Internal sculptural detail ridge via luminance gradient
      const gx = lumAt(x + 2, y) - lumAt(x - 2, y);
      const gy = lumAt(x, y + 2) - lumAt(x, y - 2);
      if (gx * gx + gy * gy > 0.032) edge.push([x, y, 0.75]);
    }
  }

  seed = 7 + key.length * 131;
  const shuffle = (a) => {
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a;
  };
  const ne = Math.min(edge.length, Math.round(FULL * 0.38)), ni = FULL - ne;
  const d = Math.sqrt(Math.max(1, area) / ni);
  let inner = [];
  for (let gy = 2; gy < S - 2; gy += d) for (let gx = 2; gx < S - 2; gx += d) {
    const x = Math.min(S - 3, Math.max(2, Math.floor(gx + rnd() * d)));
    const y = Math.min(S - 3, Math.max(2, Math.floor(gy + rnd() * d)));
    if (inside(x, y)) inner.push([x, y, 0]);
  }
  shuffle(inner);
  while (inner.length < ni) inner.push(inner[inner.length % Math.max(1, inner.length)] || [S / 2, S / 2, 0]);
  inner = inner.slice(0, ni);
  const pts = shuffle([...shuffle(edge).slice(0, ne), ...inner]);

  const scale = 0.72 / 100 / k;
  const out = new Float32Array(FULL * STRIDE); // x, y, r, g, b, edge, nx, ny
  for (let i = 0; i < FULL; i++) {
    const [x, y, e] = pts[i];
    const p = (y * S + x) * 4;
    // Estimate 3D relief normal from Sobel luminance gradient + dome curvature around centre
    const gx = (lumAt(x + 2, y) - lumAt(x - 2, y)) * 2.4;
    const gy = (lumAt(x, y + 2) - lumAt(x, y - 2)) * 2.4;
    const dx = (x - S / 2) / (S * 0.42), dy = (y - S / 2) / (S * 0.42);
    let nx = -gx + dx * 0.32, ny = -gy + dy * 0.32;
    const m = Math.hypot(nx, ny, 0.75);
    nx /= m; ny /= m;
    out.set([
      (x - S / 2) * scale, (y - S / 2) * scale,
      data[p] / 255, data[p + 1] / 255, data[p + 2] / 255,
      e, nx, ny,
    ], i * STRIDE);
  }
  cache.set(key, out);
  return out;
}

// First n points of the emblem: Float32Array of [x, y, r, g, b, edge, nx, ny]
export function emblemPoints(names, n) {
  return sampleFull(names).subarray(0, Math.min(n, FULL) * STRIDE);
}
