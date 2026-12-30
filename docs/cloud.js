// cloud.js — the dial's 24,000-point cloud, drawn by the GPU (WebGL2).
//
// Foundational constitution preserved:
//   - 24,000 points. By night: the sky of the chosen Hour (constellations, bright & faint stars,
//     and Milky Way wheeling about the pole). By day: sculpted condensation into the emblem of
//     the day's saint or feast (emblems.js).
//   - Stateless critically damped closed-form spring on the GPU (shader-dev: particle-system),
//     angle-paired flights, and 2D canvas fallback when WebGL2 is unavailable.
//
// Sculptural realism upgrade (shader-dev: lighting-model + particle-system):
//   - Each emblem point carries its 3D surface normal (aNorm) estimated from relief shading.
//   - The vertex & fragment shaders apply live Half-Lambert sculptural diffuse, Blinn-Phong
//     metallic specular glint, and Fresnel contour rim light driven by the dial's moving
//     sun/moon light direction (uLightDir), plus delicate tangential swirl in flight and
//     whisper-quiet organic breathing at rest (disabled under prefers-reduced-motion).

import { emblemPoints, FULL, STRIDE } from "./emblems.js?v=91dd958bf6";

const TAU = Math.PI * 2;
const W = 8.5;                    // spring: settles in about 0.7 s, no overshoot
const POLE_Y = -0.18;

const VS = `#version 300 es
in vec4 aStar;   // star place: radius and angle about the pole, size, alpha
in vec4 aMisc;   // twinkle phase, twinkle speed, constellation node, mote size
in vec2 aOff;    // where it started, as an offset from its target
in vec2 aVel;    // its velocity then
in float aT0;    // when it set off
in vec2 aMote;   // its place in the emblem
in vec4 aState;  // star-ness from, to; alpha from, to
in vec3 aColF;
in vec3 aColT;
in vec2 aNorm;   // 3D relief normal (nx, ny); nz derived on the hemisphere
uniform float uTime, uW, uSkyRot, uPoleY, uPx, uReduced;
uniform vec3 uStarCol, uNodeCol, uLightDir;
out vec4 vCol;
out vec2 vP;
out float vSpec;
out float vStar;
void main() {
  float t = max(0.0, uTime - aT0);
  float e = exp(-uW * t);
  float prog = 1.0 - (1.0 + uW * t) * e;
  float moving = step(1e-4, length(aOff));
  float ang = aStar.y + uSkyRot;
  vec2 starP = vec2(aStar.x * cos(ang), uPoleY + aStar.x * sin(ang));
  vec2 to = mix(aMote, starP, step(0.5, aState.y));

  // Closed-form critically damped spring + delicate tangential curl in mid-flight
  vec2 springOff = (aOff + (aVel + uW * aOff) * t) * e;
  float arc = sin(3.14159265 * prog) * moving * (1.0 - uReduced);
  vec2 perp = vec2(-aOff.y, aOff.x);
  vec2 swirl = perp * (0.11 * arc * (0.6 + 0.4 * sin(aMisc.x)));
  // Whisper-quiet alive breathing once condensed into the emblem
  float live = (1.0 - uReduced) * (1.0 - step(0.5, aState.y)) * smoothstep(0.75, 1.0, prog);
  vec2 breath = vec2(cos(uTime * 0.9 + aMisc.x), sin(uTime * 1.15 + aMisc.x * 1.3)) * (0.0022 * live);
  vec2 pos = to + springOff + swirl + breath;

  float c = mix(aState.x, aState.y, prog);
  float tw = 0.72 + 0.28 * sin(uTime * aMisc.y + aMisc.x);
  float a = mix(aState.z, aState.w, prog) * (1.0 - 0.46 * arc) * mix(1.0, tw, c);

  // Live sculptural relief lighting on emblem points (Half-Lambert + Blinn-Phong + Fresnel rim)
  vec3 baseCol = mix(aColF, aColT, prog);
  float nz = sqrt(max(0.08, 1.0 - dot(aNorm, aNorm)));
  vec3 N = normalize(vec3(aNorm.x, -aNorm.y, nz));
  vec3 L = normalize(uLightDir);
  vec3 V = vec3(0.0, 0.0, 1.0);
  vec3 H = normalize(L + V);
  float NdotL = max(0.0, dot(N, L));
  float halfLamb = 0.56 + 0.44 * NdotL;
  // Detect metallic warmth (gold / steel / ruby brightness) for selective specular glint
  float sat = max(max(baseCol.r, baseCol.g), baseCol.b) - min(min(baseCol.r, baseCol.g), baseCol.b);
  float lum = dot(baseCol, vec3(0.2126, 0.7152, 0.0722));
  float metal = clamp(sat * 1.4 + smoothstep(0.55, 0.95, lum) * 0.55, 0.15, 1.0);
  float spec = pow(max(0.0, dot(N, H)), 26.0) * metal * (0.55 + 0.45 * sin(uTime * 1.4 + aMisc.x * 2.0) * (1.0 - uReduced));
  float rim = pow(1.0 - max(0.0, N.z), 2.4) * 0.28;
  vec3 sculpted = baseCol * halfLamb + vec3(1.0, 0.95, 0.82) * (spec * 0.55 + rim * 0.35);

  vec3 starFinal = mix(uStarCol, uNodeCol, aMisc.z);
  vec3 col = mix(sculpted, starFinal, c);

  float sz = mix(aMisc.w, aStar.z, c) * (1.0 + 0.52 * arc * (1.0 - c) + spec * 0.25 * (1.0 - c));
  vCol = vec4(col, a);
  vP = pos;
  vSpec = spec * (1.0 - c);
  vStar = c;
  gl_Position = vec4(pos.x, -pos.y, 0.0, 1.0);
  gl_PointSize = max(1.5, sz * uPx * 3.15);
}`;

const FS = `#version 300 es
precision highp float;
in vec4 vCol;
in vec2 vP;
in float vSpec;
in float vStar;
out vec4 fragColor;
void main() {
  float r2p = dot(vP, vP);
  if (r2p > 1.0) discard;
  vec2 d = gl_PointCoord - 0.5;
  float r2 = dot(d, d);
  // Crisp pinpoint core + soft optical aura (within shader-dev brightness budget)
  float core = exp(-r2 * 36.0);
  float halo = 0.20 * exp(-r2 * 9.5) * (0.55 + 0.45 * vStar + vSpec * 0.9);
  float g = min(1.0, core + halo);
  // Soft inner bevel vignette right at the dial rim
  float rimFade = 1.0 - smoothstep(0.92, 1.0, r2p);
  float a = vCol.a * g * rimFade;
  vec3 rgb = vCol.rgb + vec3(0.32, 0.28, 0.20) * (vSpec * core);
  fragColor = vec4(rgb * a, a);
}`;

export function createCloud({ canvas, asterisms, reduced }) {
  const N = FULL;
  // —— the points' fixed nature: their star places ——
  let seed = 23;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  const gauss = () => Math.sqrt(-2 * Math.log(1 - rnd())) * Math.cos(TAU * rnd());
  const nodes = asterisms.flatMap((A, ai) => A.pts.map((_, pi) => ({ ai, pi })));
  const NN = nodes.length;
  const star = new Float32Array(N * 4), misc = new Float32Array(N * 4), H = new Float32Array(N);
  const toPolar = (x, y) => [Math.hypot(x, y - POLE_Y), Math.atan2(y - POLE_Y, x)];
  for (let i = 0; i < N; i++) {
    let r, a, size, alpha;
    if (i < NN) {
      const { ai, pi } = nodes[i], A = asterisms[ai];
      const cx = A.r * Math.cos(A.a), cy = POLE_Y + A.r * Math.sin(A.a), sc = 0.16;
      const ca = Math.cos(A.a + Math.PI / 2), sa = Math.sin(A.a + Math.PI / 2), [u, v] = A.pts[pi];
      [r, a] = toPolar(cx + (u * ca - v * sa) * sc, cy + (u * sa + v * ca) * sc);
      size = 2.35; alpha = 1;
    } else {
      const kind = rnd();
      if (kind < 0.28) {
        const u = (rnd() * 2 - 1) * 1.35, v = gauss() * 0.1 * (1 - 0.4 * Math.abs(u));
        const ba = 0.62, x = u * Math.cos(ba) - v * Math.sin(ba), y = POLE_Y + u * Math.sin(ba) + v * Math.cos(ba);
        [r, a] = toPolar(x, y);
        size = 0.55 + rnd() * 0.35; alpha = 0.08 + rnd() * 0.14;
      } else {
        r = Math.sqrt(rnd()) * 1.2; a = rnd() * TAU;
        const b = rnd();
        if (b > 0.985) { size = 1.85 + rnd() * 0.7; alpha = 0.85 + rnd() * 0.15; }
        else if (b > 0.82) { size = 1.05 + rnd() * 0.5; alpha = 0.35 + rnd() * 0.3; }
        else { size = 0.5 + rnd() * 0.35; alpha = 0.06 + rnd() * 0.12; }
      }
    }
    star.set([r, a, size, alpha], i * 4);
    misc.set([rnd() * TAU, 0.6 + rnd() * 1.8, i < NN ? 1 : 0, 1.15], i * 4);
    H[i] = rnd();
  }

  // —— where each point is now (the state the shader evaluates) ——
  const off = new Float32Array(N * 2), vel = new Float32Array(N * 2), t0 = new Float32Array(N);
  const mote = new Float32Array(N * 2), state = new Float32Array(N * 4);
  const colF = new Float32Array(N * 3), colT = new Float32Array(N * 3), norm = new Float32Array(N * 2);
  for (let i = 0; i < N; i++) {
    state.set([1, 1, 0, 0], i * 4);
    colF.set([1, 0.9, 0.7], i * 3);
    colT.set([1, 0.9, 0.7], i * 3);
  }
  const T0 = performance.now();
  const clock = (now) => (now - T0) / 1000;
  let lastStart = -10;

  function starPos(i, skyRot) {
    const r = star[i * 4], a = star[i * 4 + 1] + skyRot;
    return [r * Math.cos(a), POLE_Y + r * Math.sin(a)];
  }
  function evalPoint(i, now, skyRot) {
    const t = Math.max(0, clock(now) - t0[i]), e = Math.exp(-W * t), prog = 1 - (1 + W * t) * e;
    const s = state.subarray(i * 4, i * 4 + 4);
    const [sx, sy] = starPos(i, skyRot);
    const tx = s[1] > 0.5 ? sx : mote[i * 2], ty = s[1] > 0.5 ? sy : mote[i * 2 + 1];
    const ox = off[i * 2], oy = off[i * 2 + 1], vx = vel[i * 2], vy = vel[i * 2 + 1];
    return {
      x: tx + (ox + (vx + W * ox) * t) * e, y: ty + (oy + (vy + W * oy) * t) * e,
      vx: (vx - W * (vx + W * ox) * t) * e, vy: (vy - W * (vy + W * oy) * t) * e,
      prog, c: s[0] + (s[1] - s[0]) * prog, a: s[2] + (s[3] - s[2]) * prog,
    };
  }

  // —— re-aim every point at a new figure ——
  function retarget({ t, phi, night, emblem, lightSky, skyRot, instant, now }) {
    const isStar = new Uint8Array(N);
    for (let i = 0; i < N; i++) {
      let lim = night;
      if (i < NN) {
        const A = asterisms[nodes[i].ai], d = Math.abs(t - A.at) % 24, hd = Math.min(d, 24 - d);
        lim = night * (Math.exp(-0.5 * (hd / 2.4) ** 2) > 0.2 ? 1.6 : 0.6);
      }
      isStar[i] = H[i] < lim ? 1 : 0;
    }
    let m = 0;
    for (let i = 0; i < N; i++) if (!isStar[i]) m++;
    const motes = new Uint32Array(m);
    for (let i = 0, k = 0; i < N; i++) if (!isStar[i]) motes[k++] = i;
    const E = emblemPoints(emblem, m);

    const tNow = clock(now);
    const cx = new Float32Array(N), cy = new Float32Array(N), cvx = new Float32Array(N), cvy = new Float32Array(N);
    const cpr = new Float32Array(N), cc = new Float32Array(N), ca = new Float32Array(N);
    for (let i = 0; i < N; i++) {
      const dt = Math.max(0, tNow - t0[i]), e = Math.exp(-W * dt), pr = 1 - (1 + W * dt) * e;
      const s0 = state[i * 4], s1 = state[i * 4 + 1];
      let tx, ty;
      if (s1 > 0.5) { const r = star[i * 4], a = star[i * 4 + 1] + skyRot; tx = r * Math.cos(a); ty = POLE_Y + r * Math.sin(a); }
      else { tx = mote[i * 2]; ty = mote[i * 2 + 1]; }
      const ox = off[i * 2], oy = off[i * 2 + 1], vx = vel[i * 2], vy = vel[i * 2 + 1];
      cx[i] = tx + (ox + (vx + W * ox) * dt) * e; cy[i] = ty + (oy + (vy + W * oy) * dt) * e;
      cvx[i] = (vx - W * (vx + W * ox) * dt) * e; cvy[i] = (vy - W * (vy + W * oy) * dt) * e;
      cpr[i] = pr; cc[i] = s0 + (s1 - s0) * pr; ca[i] = state[i * 4 + 2] + (state[i * 4 + 3] - state[i * 4 + 2]) * pr;
    }

    const angM = new Float32Array(m), angE = new Float32Array(m);
    for (let k = 0; k < m; k++) {
      const i = motes[k];
      angM[k] = Math.atan2(cx[i], -cy[i]);
      angE[k] = Math.atan2(E[k * STRIDE], -E[k * STRIDE + 1]);
    }
    const oM = Array.from({ length: m }, (_, k) => k).sort((a, b) => angM[a] - angM[b]);
    const oE = Array.from({ length: m }, (_, k) => k).sort((a, b) => angE[a] - angE[b]);
    const slot = new Int32Array(N).fill(-1);
    for (let n = 0; n < m; n++) slot[motes[oM[n]]] = oE[n];

    const ox = Math.sin(phi), oy = -Math.cos(phi);
    const moteSz = 1.08;
    const deepen = (r, g, b) => {
      const L = 0.2126 * r + 0.7152 * g + 0.0722 * b;
      if (lightSky && L > 0.58) return [r * 0.78 + 0.14, g * 0.72 + 0.10, b * 0.62 + 0.05];
      if (!lightSky && L < 0.09) return [r + (0.82 - r) * 0.45, g + (0.76 - g) * 0.45, b + (0.68 - b) * 0.45];
      return [r, g, b];
    };

    for (let i = 0; i < N; i++) {
      const st = isStar[i], pr = cpr[i];
      for (let q = 0; q < 3; q++) colF[i * 3 + q] += (colT[i * 3 + q] - colF[i * 3 + q]) * pr;
      let tx, ty, aTo;
      if (st) {
        const r = star[i * 4], a = star[i * 4 + 1] + skyRot;
        tx = r * Math.cos(a); ty = POLE_Y + r * Math.sin(a);
        aTo = star[i * 4 + 3] * (0.3 + 0.7 * night ** 1.1);
        colT[i * 3] = colF[i * 3]; colT[i * 3 + 1] = colF[i * 3 + 1]; colT[i * 3 + 2] = colF[i * 3 + 2];
        norm[i * 2] = 0; norm[i * 2 + 1] = 0;
      } else {
        const j = slot[i], b0 = j * STRIDE;
        tx = E[b0]; ty = E[b0 + 1];
        mote[i * 2] = tx; mote[i * 2 + 1] = ty;
        const [r, g, b] = deepen(E[b0 + 2], E[b0 + 3], E[b0 + 4]);
        colT[i * 3] = r; colT[i * 3 + 1] = g; colT[i * 3 + 2] = b;
        const edgeW = E[b0 + 5];
        norm[i * 2] = E[b0 + 6]; norm[i * 2 + 1] = E[b0 + 7];
        aTo = (edgeW >= 0.9 ? 1.0 : edgeW > 0 ? 0.94 : 0.85) * (1 - night * 0.28);
        misc[i * 4 + 3] = edgeW >= 0.9 ? moteSz * 1.18 : edgeW > 0 ? moteSz * 1.08 : moteSz * 0.96;
      }
      state[i * 4] = cc[i]; state[i * 4 + 1] = st; state[i * 4 + 2] = ca[i]; state[i * 4 + 3] = aTo;
      off[i * 2] = instant ? 0 : cx[i] - tx; off[i * 2 + 1] = instant ? 0 : cy[i] - ty;
      vel[i * 2] = instant ? 0 : cvx[i]; vel[i * 2 + 1] = instant ? 0 : cvy[i];
      const inFlight = cvx[i] * cvx[i] + cvy[i] * cvy[i] > 0.0025;
      t0[i] = instant ? tNow - 100 : tNow + (inFlight ? 0 : 0.04 + Math.hypot(cx[i] - ox, cy[i] - oy) * 0.12 + H[i] * 0.06);
    }
    lastStart = instant ? -10 : tNow + 0.35;
    upload();
  }
  const busy = (now) => clock(now) < lastStart + 1.25;

  // —— WebGL2 ——
  let gl = null, prog = null, bufs = {}, U = {};
  function initGL() {
    gl = canvas?.getContext("webgl2", { premultipliedAlpha: true, antialias: false, alpha: true });
    if (!gl) return false;
    const sh = (type, src) => {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      return s;
    };
    prog = gl.createProgram();
    gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS));
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(prog));
    gl.useProgram(prog);
    const attr = (name, data, size) => {
      const b = gl.createBuffer(), loc = gl.getAttribLocation(prog, name);
      gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, data, gl.DYNAMIC_DRAW);
      gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, size, gl.FLOAT, false, 0, 0);
      bufs[name] = { b, data };
    };
    attr("aStar", star, 4); attr("aMisc", misc, 4); attr("aOff", off, 2); attr("aVel", vel, 2); attr("aT0", t0, 1);
    attr("aMote", mote, 2); attr("aState", state, 4); attr("aColF", colF, 3); attr("aColT", colT, 3); attr("aNorm", norm, 2);
    for (const n of ["uTime", "uW", "uSkyRot", "uPoleY", "uPx", "uReduced", "uStarCol", "uNodeCol", "uLightDir"]) {
      U[n] = gl.getUniformLocation(prog, n);
    }
    gl.uniform1f(U.uW, W); gl.uniform1f(U.uPoleY, POLE_Y);
    gl.enable(gl.BLEND);
    return true;
  }
  function upload() {
    if (!gl) return;
    for (const n of ["aMisc", "aOff", "aVel", "aT0", "aMote", "aState", "aColF", "aColT", "aNorm"]) {
      gl.bindBuffer(gl.ARRAY_BUFFER, bufs[n].b); gl.bufferSubData(gl.ARRAY_BUFFER, 0, bufs[n].data);
    }
  }
  let ok = false;
  try { ok = initGL(); } catch (e) { console.warn("cloud: WebGL2 unavailable, drawing on the 2D sky", e); ok = false; gl = null; }
  canvas?.addEventListener("webglcontextlost", (e) => { e.preventDefault(); ok = false; gl = null; });
  canvas?.addEventListener("webglcontextrestored", () => { try { ok = initGL(); upload(); } catch { ok = false; } });

  // —— drawing ——
  function draw({ now, skyRot, px, starCol, nodeCol, additive, lightDir = [0.4, 0.5, 0.78] }) {
    if (!ok || !gl) return false;
    const w = canvas.width, h = canvas.height;
    gl.viewport(0, 0, w, h);
    gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT);
    gl.blendFunc(gl.ONE, additive ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform1f(U.uTime, clock(now));
    gl.uniform1f(U.uSkyRot, skyRot);
    gl.uniform1f(U.uPx, px);
    gl.uniform1f(U.uReduced, reduced.matches ? 1.0 : 0.0);
    gl.uniform3fv(U.uStarCol, starCol); gl.uniform3fv(U.uNodeCol, nodeCol);
    gl.uniform3fv(U.uLightDir, lightDir);
    gl.drawArrays(gl.POINTS, 0, N);
    return true;
  }

  // the 2D fallback: one point in eight, shaded with the same live lightDir
  function drawFallback(ctx, c, r, { now, skyRot, dpr, starCol, nodeCol, additive, lightDir = [0.4, 0.5, 0.78] }) {
    if (additive) ctx.globalCompositeOperation = "lighter";
    const col = (v) => `${Math.max(0, Math.min(255, Math.round(v * 255)))}`;
    for (let i = 0; i < N; i += i < NN ? 1 : 8) {
      const p = evalPoint(i, now, skyRot);
      if (p.x * p.x + p.y * p.y > 1 || p.a < 0.02) continue;
      const k = p.prog, sc = i < NN ? nodeCol : starCol;
      const nx = norm[i * 2], ny = -norm[i * 2 + 1], nz = Math.sqrt(Math.max(0.1, 1 - nx * nx - ny * ny));
      const shade = 0.62 + 0.38 * Math.max(0, nx * lightDir[0] + ny * lightDir[1] + nz * lightDir[2]);
      const m = [0, 1, 2].map((j) => (colF[i * 3 + j] + (colT[i * 3 + j] - colF[i * 3 + j]) * k) * shade);
      const cc = m.map((v, j) => v + (sc[j] - v) * p.c);
      const sz = (misc[i * 4 + 3] + (star[i * 4 + 2] - misc[i * 4 + 3]) * p.c) * dpr * 1.25;
      ctx.fillStyle = `rgba(${col(cc[0])},${col(cc[1])},${col(cc[2])},${Math.min(1, p.a * 1.2)})`;
      ctx.beginPath(); ctx.arc(c + p.x * r, c + p.y * r, sz, 0, TAU); ctx.fill();
    }
    ctx.globalCompositeOperation = "source-over";
  }

  function nodePositions(now, skyRot) {
    const out = [];
    for (let i = 0; i < NN; i++) out.push(evalPoint(i, now, skyRot));
    return out;
  }
  return { retarget, draw, drawFallback, nodePositions, busy, get gpu() { return ok; }, nodes, N };
}
