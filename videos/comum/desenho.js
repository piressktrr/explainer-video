/**
 * Kit padrão do canal: desenho à mão com contorno grosso que "treme" (boil), animado a 12 quadros por segundo.
 * Traz personagens, cenários, mascote, legenda palavra a palavra, transições e tela final.
 * Uso: veja videos/02-sete-ondas/index.html. Objetos 3D com o mesmo traço: tresd.js.
 */
import { clamp, lerp, spring, createRng, noise2D, Easing, TAU } from "/core/runtime/motion.js";

const VOICE_OFFSET = 0.25; // mix_master.py começa a voz aqui
const norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{N} -]/gu, "").trim();

/** Fontes + narracao.json. `at("frase")` devolve o segundo em que ela começa, sempre em ordem de leitura. */
export async function carregar() {
  const fonte = (nome, arq, weight) => new FontFace(nome, `url(${new URL("fonts/" + arq, import.meta.url)})`, { weight }).load().then((f) => document.fonts.add(f));
  const [voz] = await Promise.all([
    fetch("narracao.json").then((r) => r.json()),
    fonte("Slab", "lilita-one-latin-400-normal.woff2", "400"), fonte("Rubik", "rubik-latin-800-normal.woff2", "800"),
  ]);
  const words = voz.words.map((w) => ({ ...w, start: w.start + VOICE_OFFSET, end: w.end + VOICE_OFFSET }));
  let cursor = 0;
  function at(phrase) {
    const want = norm(phrase);
    for (let i = cursor; i < words.length; i++) {
      let acc = "";
      for (let j = i; j < words.length && acc.length < want.length; j++) acc = (acc + " " + norm(words[j].text)).trim();
      if (acc === want || acc.startsWith(want + " ")) { cursor = i + 1; return words[i].start; }
    }
    throw new Error("Frase não encontrada na narração: " + phrase);
  }
  return { words, at, duration: Math.ceil((words.at(-1).end + 0.9) * 10) / 10 };
}

export function criarDesenho(st, words, CUTS) {
const art = (fn, zoom = 1, dy = 0) => group(X, Y + dy, A * zoom, 0, fn);
const X = st.W / 2, Y = st.isPortrait ? 830 : 500, A = st.isPortrait ? 1 : 0.64;
const { ctx } = st, C = {
  pine: "#12302F", pine2: "#1D4A45", pine3: "#2C6A5E", red: "#D8402B", red2: "#A92B1E", cream: "#F6E7C8", cream2: "#E5CFA3",
  gold: "#F2B43C", gold2: "#D98A1F", ink: "#1B1418", night: "#172447", night2: "#25396B", snow: "#FFF8EA", wood: "#6B3E26", wood2: "#8E5835", sky: "#F08A4B",
};
const SLAB = "Slab, serif", RUB = "Rubik, sans-serif";
const grain = (() => {
  const c = document.createElement("canvas"); c.width = c.height = 360;
  const g = c.getContext("2d"), im = g.createImageData(360, 360), r = createRng(9);
  for (let i = 0; i < im.data.length; i += 4) { const v = r() < 0.5 ? 0 : 255; im.data[i] = im.data[i + 1] = im.data[i + 2] = v; im.data[i + 3] = r() * 20; }
  g.putImageData(im, 0, 0); return c;
})();

// ---------- ferramentas de papel ----------
const pop = (t, t0, k = 210, d = 15) => (t < t0 ? 0 : spring(t - t0, { stiffness: k, damping: d }));
const ease = (t, a, b) => Easing.easeInOutCubic(clamp((t - a) / (b - a), 0, 1));
let boil = 0; // muda 8 vezes por segundo e redesenha o tremor do traço
/** Grava os comandos de caminho do canvas como polilinhas, para poder tremer o contorno. */
function gravar(path) {
  const subs = []; let p = null, x0 = 0, y0 = 0;
  const go = (x, y) => { x0 = x; y0 = y; };
  const curve = (n, f) => { for (let i = 1; i <= n; i++) p.pts.push(f(i / n)); const l = p.pts.at(-1); go(l[0], l[1]); };
  const c = {
    moveTo(x, y) { p = { pts: [[x, y]], closed: false }; subs.push(p); go(x, y); },
    lineTo(x, y) { if (!p) return c.moveTo(x, y); p.pts.push([x, y]); go(x, y); },
    quadraticCurveTo(a, b, x, y) { const [u, v] = [x0, y0]; curve(9, (k) => { const m = 1 - k; return [m * m * u + 2 * m * k * a + k * k * x, m * m * v + 2 * m * k * b + k * k * y]; }); },
    bezierCurveTo(a, b, d, e, x, y) { const [u, v] = [x0, y0]; curve(12, (k) => { const m = 1 - k; return [m ** 3 * u + 3 * m * m * k * a + 3 * m * k * k * d + k ** 3 * x, m ** 3 * v + 3 * m * m * k * b + 3 * m * k * k * e + k ** 3 * y]; }); },
    ellipse(x, y, rx, ry, rot, a, b, ccw) {
      let d = b - a; if (ccw && d > 0) d -= TAU; if (!ccw && d < 0) d += TAU;
      const n = Math.max(5, Math.ceil(Math.abs(d) * Math.max(3, Math.min(9, Math.sqrt(Math.max(rx, ry)) * 0.55)))), cs = Math.cos(rot), sn = Math.sin(rot);
      const f = (k) => { const q = a + d * k, ex = Math.cos(q) * rx, ey = Math.sin(q) * ry; return [x + ex * cs - ey * sn, y + ex * sn + ey * cs]; };
      const s = f(0); c[p && !p.closed ? "lineTo" : "moveTo"](s[0], s[1]); curve(n, f);
      if (Math.abs(d) >= TAU - 0.001) p.closed = true;
    },
    arc(x, y, r, a, b, ccw) { c.ellipse(x, y, r, r, 0, a, b, ccw); },
    roundRect(x, y, w, h, rr = 0) {
      const m = Math.min(Math.abs(w), Math.abs(h)) / 2, [a, b, d, e] = (Array.isArray(rr) ? rr : [rr, rr, rr, rr]).map((v) => Math.min(v, m));
      c.moveTo(x + a, y); c.lineTo(x + w - b, y); if (b) c.quadraticCurveTo(x + w, y, x + w, y + b); c.lineTo(x + w, y + h - d); if (d) c.quadraticCurveTo(x + w, y + h, x + w - d, y + h);
      c.lineTo(x + e, y + h); if (e) c.quadraticCurveTo(x, y + h, x, y + h - e); c.lineTo(x, y + a); if (a) c.quadraticCurveTo(x, y, x + a, y); p.closed = true;
    },
    closePath() { if (p) { p.closed = true; go(p.pts[0][0], p.pts[0][1]); p = null; } },
  };
  path(c); return subs;
}
function escala() { const m = ctx.getTransform(); return Math.max(0.05, Math.hypot(m.a, m.b)); }
/** Subdivide e desloca os pontos com ruído suave; amp e passo em pixels de tela. */
function tremer(subs, seed, amp, k) {
  const step = 42 / k, a = amp / k;
  return subs.map(({ pts, closed }) => {
    const src = closed ? [...pts, pts[0]] : pts, out = [];
    for (let i = 0; i < src.length - 1; i++) { const [x, y] = src[i], [u, v] = src[i + 1], n = Math.min(60, Math.max(1, Math.round(Math.hypot(u - x, v - y) / step))); for (let j = 0; j < n; j++) out.push([lerp(x, u, j / n), lerp(y, v, j / n)]); }
    if (!closed) out.push(src.at(-1));
    return { closed, pts: out.map(([x, y]) => [x + noise2D(x * k * 0.021 + seed, y * k * 0.021, 11) * a * 2, y + noise2D(x * k * 0.021, y * k * 0.021 + seed, 23) * a * 2]) };
  });
}
function tracar(subs) { ctx.beginPath(); for (const { pts, closed } of subs) { pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); if (closed) ctx.closePath(); } }
/** Forma preenchida com contorno. sh = 0: detalhe com traço fino; sh > 0: traço grosso e sombra chapada. */
function paper(color, path, sh = 16, o = {}) {
  const k = escala(), veil = /^rgba/.test(color), subs = gravar(path);
  if (!subs.length) return;
  const s = tremer(subs, boil * 7.3, veil ? 0 : sh ? 2.6 : 1.5, k);
  ctx.save(); ctx.lineJoin = ctx.lineCap = "round"; ctx.fillStyle = color; tracar(s); ctx.fill();
  if (!veil && sh >= 8 && o.sombra !== false) { // sombra de desenho animado no lado direito e embaixo
    ctx.save(); ctx.clip(); const d = Math.min(17, sh + 3) / k; ctx.beginPath(); ctx.rect(-9e3, -9e3, 18e3, 18e3);
    for (const { pts } of s) { pts.forEach(([x, y], i) => (i ? ctx.lineTo(x - d, y - d) : ctx.moveTo(x - d, y - d))); ctx.closePath(); }
    ctx.fillStyle = "rgba(24,10,34,.17)"; ctx.fill("evenodd"); ctx.restore(); tracar(s);
  }
  if (!veil && o.w !== 0) { ctx.strokeStyle = o.ink || C.ink; ctx.lineWidth = (o.w || (sh ? 10.5 : 5)) * (0.4 + 0.6 * Math.min(1.2, k)) / k; ctx.stroke(); }
  ctx.restore();
}
const box = (x, y, w, h, r = 6) => (c) => c.roundRect(x, y, w, h, r);
const disc = (x, y, r) => (c) => c.arc(x, y, r, 0, TAU);
const poly = (...p) => (c) => { p.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); };
function group(x, y, s, rot, fn) { if (s <= 0.002) return; ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); fn(); ctx.restore(); }
const text = (s, x, y, size, color, o = {}) => st.drawText(s, x, y, { size, color, weight: 400, family: SLAB, align: "center", baseline: "middle", ...o });
/** Risco solto de tinta (sem contorno). */
function line(pts, color, w) { const k = escala(), s = tremer([{ pts, closed: false }], boil * 7.3, 1.6, k); ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = ctx.lineJoin = "round"; tracar(s); ctx.stroke(); ctx.restore(); }
/** Membro, corda ou mastro: linha grossa colorida com contorno. */
function limb(pts, color, w) { const e = 10.5 * (0.4 + 0.6 * Math.min(1.2, escala())) / escala(); line(pts, C.ink, w + e); line(pts, color, w - e * 0.5); }
function rays(x, y, r0, r1, n, rot, color, sh = 0) {
  paper(color, (c) => { for (let i = 0; i < n; i++) { const a = rot + (i / n) * TAU, h = (TAU / n) * 0.27; c.moveTo(x + Math.cos(a - h) * r0, y + Math.sin(a - h) * r0); c.lineTo(x + Math.cos(a) * r1, y + Math.sin(a) * r1); c.lineTo(x + Math.cos(a + h) * r0, y + Math.sin(a + h) * r0); c.closePath(); } }, sh);
}
function hills(y, amp, seed, color, sh = 22) {
  const W = st.W, k = seed * 1.7;
  paper(color, (c) => { c.moveTo(-60, st.H + 60); for (let x = -60; x <= W + 60; x += 30) c.lineTo(x, y + Math.sin(x * 0.0042 + k) * amp + Math.sin(x * 0.0093 + k * 2) * amp * 0.4); c.lineTo(W + 60, st.H + 60); c.closePath(); }, sh);
}
function bg(top, bottom) { const g = ctx.createLinearGradient(0, 0, 0, st.H); g.addColorStop(0, top); g.addColorStop(1, bottom); ctx.fillStyle = g; ctx.fillRect(0, 0, st.W, st.H); }
function snow(t, n = 70, alpha = 0.9) {
  const r = createRng(31); ctx.save(); ctx.fillStyle = C.snow;
  for (let i = 0; i < n; i++) {
    const s = 3 + r() * 9, x0 = r() * st.W, y0 = r() * st.H, v = 60 + s * 16;
    ctx.globalAlpha = alpha * (0.45 + 0.55 * r()); ctx.beginPath();
    ctx.arc(x0 + Math.sin(t * 0.9 + i) * 26, ((y0 + t * v) % (st.H + 40)) - 20, s, 0, TAU); ctx.fill();
  }
  ctx.restore();
}
function stars(t, n = 60) {
  const r = createRng(5); ctx.save(); ctx.fillStyle = C.cream;
  for (let i = 0; i < n; i++) { ctx.globalAlpha = 0.35 + 0.5 * Math.abs(Math.sin(t * 1.3 + i * 2.1)); ctx.beginPath(); ctx.arc(r() * st.W, r() * st.H * 0.6, 2 + r() * 4, 0, TAU); ctx.fill(); }
  ctx.restore();
}
function sheet(x, y, w, h, top, big, sub, o = {}) { // folhinha de parede
  paper(o.paper || C.cream, box(x - w / 2, y - h / 2, w, h, 10), 22);
  paper(o.head || C.red, (c) => c.roundRect(x - w / 2, y - h / 2, w, h * 0.22, [10, 10, 0, 0]), 0);
  for (const k of [-0.3, 0.3]) { paper(C.ink, disc(x + w * k, y - h * 0.39, w * 0.028), 0); }
  if (top) text(top, x, y - h * 0.385, h * 0.095, C.cream, { decorative: o.deco });
  text(big, x, y + h * 0.075, h * (o.k || 0.52), o.ink || C.ink, { maxWidth: w * 0.88, decorative: o.deco });
  if (sub) text(sub, x, y + h * 0.385, h * 0.105, C.red, { maxWidth: w * 0.86, decorative: o.deco });
}
function stamp(x, y, s, label, t, t0, rot = -0.1, color = C.red) {
  if (t < t0) return; const p = clamp((t - t0) / 0.16, 0, 1);
  group(x, y, lerp(2.3, 1, Easing.easeOutCubic(p)), rot, () => {
    ctx.save(); ctx.globalAlpha = p; ctx.font = `400 ${s}px ${SLAB}`; const w = ctx.measureText(label).width + s * 0.9; ctx.restore();
    paper(color, box(-w / 2, -s * 0.8, w, s * 1.6, 12), 16); text(label, 0, s * 0.04, s, C.cream, { alpha: p });
  });
}
/**
 * Personagem. Origem no pescoço; cabeça em y = -125 e pés em y = 430.
 * roupa: "tunica" | "normal" | "vestido"; cabelo: "curto" | "afro" | "longo" | "coque" | "careca" | "lenco"; bl/br: ângulo dos braços em graus (0 = para baixo, 180 = para cima).
 */
function pessoa(x, y, s, o = {}) {
  const t = o.t || 0, skin = o.skin || "#C98A5B", hair = o.hair || "#2A1B18", robe = o.robe || C.red, robe2 = o.robe2 || C.gold, roupa = o.roupa || "normal", estilo = o.cabelo || "curto";
  group(x, y, s, Math.sin(t * 2.1 + x * 0.01) * 0.018 + (o.rot || 0), () => {
    const braco = (k, deg, frente) => { if (deg === undefined) return; const a = (deg * Math.PI) / 180, sx = k * 80, sy = 48, dob = o.dobra ?? 0.35, ex = sx + k * Math.sin(a) * 88, ey = sy + Math.cos(a) * 88, b = a + dob, hx = ex + k * Math.sin(b) * 82, hy = ey + Math.cos(b) * 82;
      limb([[sx, sy], [ex, ey], [hx, hy]], roupa === "normal" || roupa === "tunica" ? robe : skin, 50); paper(skin, disc(hx, hy, 29), 5); if (frente && o.mao) { ctx.save(); ctx.translate(hx, hy); o.mao(k); ctx.restore(); } };
    if (roupa !== "tunica") { const cal = o.calca || C.night2; for (const k of [-1, 1]) { limb([[k * 38, 200], [k * 44, 395]], roupa === "vestido" ? skin : cal, 60); paper(o.sapato || C.ink, (c) => c.ellipse(k * 56, 414, 44, 21, 0, 0, TAU), 5); } }
    braco(-1, o.bl, true);
    if (estilo === "longo") paper(hair, (c) => { c.moveTo(-98, -150); c.quadraticCurveTo(-130, 40, -92, 92); c.lineTo(92, 92); c.quadraticCurveTo(130, 40, 98, -150); c.closePath(); }, 10);
    if (roupa === "tunica" || roupa === "vestido") { const b = roupa === "tunica" ? 430 : 300, w = roupa === "tunica" ? 160 : 150;
      paper(robe, (c) => { c.moveTo(-88, 14); c.quadraticCurveTo(0, -44, 88, 14); c.lineTo(w, b); c.quadraticCurveTo(0, b + 22, -w, b); c.closePath(); }, 16);
      if (roupa === "tunica") paper(robe2, (c) => { c.moveTo(-88, 14); c.quadraticCurveTo(-10, 40, 60, 436); c.lineTo(-30, 438); c.quadraticCurveTo(-50, 160, -88, 14); c.closePath(); }, 5); else paper(robe2, (c) => { c.moveTo(-150, 262); c.quadraticCurveTo(0, 290, 150, 262); c.lineTo(152, 300); c.quadraticCurveTo(0, 326, -152, 300); c.closePath(); }, 0); }
    else { paper(robe, (c) => { c.moveTo(-92, 18); c.quadraticCurveTo(0, -46, 92, 18); c.lineTo(84, 232); c.lineTo(-84, 232); c.closePath(); }, 16); if (o.listra) { line([[-86, 108], [86, 108]], robe2, 24); line([[-85, 162], [85, 162]], robe2, 24); } }
    paper(skin, box(-29, -58, 58, 74, 20), 5);
    if (estilo === "afro") paper(hair, disc(0, -160, 128), 12); else if (estilo === "coque") { paper(hair, disc(0, -252, 46), 10); paper(hair, disc(0, -140, 98), 10); } else if (estilo !== "careca") paper(hair, disc(0, -140, 98), 10);
    for (const k of [-1, 1]) paper(skin, disc(k * 82, -116, 19), 4);
    paper(skin, (c) => c.ellipse(0, -118, 82, 86, 0, 0, TAU), 7);
    if (estilo === "curto" || estilo === "longo" || estilo === "coque") paper(hair, (c) => { c.moveTo(-84, -128); c.quadraticCurveTo(-88, -226, 0, -222); c.quadraticCurveTo(88, -226, 84, -128); c.quadraticCurveTo(58, -178, 6, -172); c.quadraticCurveTo(-44, -178, -84, -128); c.closePath(); }, 4);
    if (estilo === "lenco") { paper(o.lenco || C.snow, (c) => { c.moveTo(-94, -138); c.quadraticCurveTo(-100, -246, 0, -240); c.quadraticCurveTo(100, -246, 94, -138); c.quadraticCurveTo(0, -196, -94, -138); c.closePath(); }, 10); paper(o.lenco || C.snow, disc(62, -218, 30), 8); }
    if (o.beard) paper(hair, (c) => { c.moveTo(-83, -118); c.quadraticCurveTo(-76, 14, 0, 46); c.quadraticCurveTo(76, 14, 83, -118); c.quadraticCurveTo(58, -82, 0, -90); c.quadraticCurveTo(-58, -82, -83, -118); c.closePath(); }, 7);
    const piscar = (t * 0.9 + x * 0.013) % 3 < 0.14, m = o.mood ?? 0.6, claro = hair === C.cream || hair === C.cream2 || hair === C.snow;
    for (const e of [-1, 1]) {
      if (piscar) line([[e * 46, -134], [e * 18, -132]], C.ink, 7); else { paper("#fff", (c) => c.ellipse(e * 32, -136, 21, 24, 0, 0, TAU), 0); ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(e * 32 + (o.look || 0) * 9, -133 + (o.lookY || 0) * 8, 10.5, 0, TAU); ctx.fill(); }
      line([[e * 52, -174 + m * 5], [e * 16, -171 - m * 9]], claro ? "#9b8f7c" : C.ink, 10);
    }
    line([[-3, -114], [9, -104], [-5, -100]], C.ink, 5.5);
    if (o.talk) paper("#8a2430", (c) => c.ellipse(0, -72, 19, 6 + 12 * Math.abs(Math.sin(t * 11)), 0, 0, TAU), 0);
    else if (o.boca === "o") paper("#8a2430", (c) => c.ellipse(0, -70, 15, 18, 0, 0, TAU), 0);
    else if (o.cheia) { for (const k of [-1, 1]) paper(skin, disc(k * 52, -82, 31), 0); line([[-13, -76], [13, -76]], C.ink, 7); }
    else if (o.smile ?? m > 0) { paper("#8a2430", (c) => { c.moveTo(-28, -84); c.quadraticCurveTo(0, -42, 28, -84); c.closePath(); }, 0); }
    else line([[-20, -70], [0, -78], [20, -70]], C.ink, 7);
    if (!o.beard) { ctx.fillStyle = "rgba(226,80,60,.32)"; for (const k of [-1, 1]) { ctx.beginPath(); ctx.ellipse(k * 56, -98, 15, 10, 0, 0, TAU); ctx.fill(); } }
    if (o.chapeu) o.chapeu();
    braco(1, o.br, true);
  });
}
/** Compatível com os primeiros vídeos: sábio de túnica. */
function man(x, y, s, o) { pessoa(x, y, s, { ...o, roupa: "tunica", cabelo: "curto", br: o.raise === undefined ? undefined : lerp(20, 165, clamp(o.raise, 0, 1.1)), smile: o.smile ?? (!o.talk && (o.mood ?? 0) > 0) }); }
function tree(x, y, s, o = {}) {
  group(x, y, s, o.rot || 0, () => {
    paper(C.wood, box(-34, -70, 68, 120, 6), 10);
    [[300, 0, 250], [245, -165, 235], [180, -320, 215]].forEach(([w, yy, h], i) => paper(["#1F5A43", "#28704F", "#33875D"][i], (c) => { c.moveTo(0, yy - 60 - h); c.lineTo(w, yy - 40); for (let k = 0; k < 6; k++) { const a = w - (k * w) / 3, b = w - ((k + 1) * w) / 3; c.quadraticCurveTo((a + b) / 2, yy + 2, b, yy - 40); } c.closePath(); }, 16));
    if (o.deco) {
      [[-150, -75], [-30, -110], [110, -70], [215, -62], [-215, -58], [-95, -215], [35, -195], [140, -225], [-10, -290], [-60, -385], [65, -375], [5, -470]].forEach(([x, y], i) => { const on = pop(o.t, o.deco + i * 0.07); if (on > 0) paper([C.red, C.gold, C.cream][i % 3], disc(x, y, 21 * on), 6); });
      const p = pop(o.t, o.deco + 0.6); if (p > 0) group(0, -595, p, Math.sin(o.t * 2) * 0.12, () => paper(C.gold, (c) => { for (let i = 0; i < 10; i++) { const an = -TAU / 4 + (i / 10) * TAU, q = i % 2 ? 30 : 70; c.lineTo(Math.cos(an) * q, Math.sin(an) * q); } c.closePath(); }, 12));
    }
  });
}
function sun(x, y, r, t, o = {}) {
  group(x, y, 1, t * 0.18, () => paper(C.gold2, (c) => { for (let i = 0; i < 24; i++) { const a = (i / 24) * TAU, q = i % 2 ? r * 1.06 : r * 1.5; c[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q); } c.closePath(); }, 10));
  paper(C.gold, disc(x, y, r), 18);
  if (o.face) { const b = (t % 2.8) < 0.12 ? 0.1 : 1; for (const e of [-1, 1]) { paper(C.ink, (c) => c.ellipse(x + e * r * 0.34, y - r * 0.12, r * 0.09, r * 0.13 * b, 0, 0, TAU), 0); line([[x + e * r * 0.52, y - r * 0.36], [x + e * r * 0.18, y - r * 0.3]], C.wood, r * 0.06); paper("#E8792B", disc(x + e * r * 0.58, y + r * 0.2, r * 0.12), 0); }
    ctx.save(); ctx.strokeStyle = C.ink; ctx.lineWidth = r * 0.07; ctx.lineCap = "round"; ctx.beginPath(); ctx.arc(x, y + r * 0.12, r * 0.34, 0.25, Math.PI - 0.25); ctx.stroke(); ctx.restore(); }
}
function temple(x, y, s, color, dark) {
  group(x, y, s, 0, () => {
    paper(dark, box(-330, -330, 660, 320, 0), 0);
    for (let i = 0; i < 6; i++) { const cx = -290 + i * 116; paper(color, box(cx - 27, -330, 54, 330, 4), 12); paper(color, box(cx - 38, -342, 76, 24, 4), 4); paper(color, box(cx - 38, -20, 76, 24, 4), 4); }
    paper(color, box(-370, -388, 740, 50, 4), 14); paper(color, poly([-385, -386], [0, -540], [385, -386]), 14); paper(dark, poly([-270, -402], [0, -508], [270, -402]), 0);
    for (let i = 0; i < 3; i++) paper(color, box(-370 - i * 34, i * 26, 740 + i * 68, 28, 2), 6);
  });
}
function church(x, y, s, dome) { // dome=true: cúpula cônica armênia
  group(x, y, s, 0, () => {
    if (dome) {
      paper("#C98A5B", poly([-250, 0], [-250, -230], [0, -330], [250, -230], [250, 0]), 18); paper("#A9683F", box(-250, -20, 500, 26, 2), 0);
      paper("#D99F70", box(-95, -480, 190, 210, 4), 14); paper(C.red2, poly([-122, -470], [0, -700], [122, -470]), 14);
      for (const k of [-55, 0, 55]) paper("#5b3020", box(k - 13, -430, 26, 100, 13), 0);
      paper("#5b3020", (c) => c.roundRect(-46, -150, 92, 150, [46, 46, 0, 0]), 0); line([[0, -700], [0, -765]], C.cream, 11); line([[-22, -742], [22, -742]], C.cream, 11);
    } else {
      paper(C.cream, box(-230, -300, 460, 300, 2), 18); paper(C.red, poly([-265, -290], [0, -450], [265, -290]), 14);
      paper(C.cream, box(-75, -560, 150, 270, 2), 14); paper(C.red2, poly([-98, -550], [0, -720], [98, -550]), 12);
      paper(C.ink, (c) => c.roundRect(-52, -160, 104, 160, [52, 52, 0, 0]), 0); paper(C.gold, disc(0, -470, 34), 0);
      line([[0, -720], [0, -800]], C.cream, 13); line([[-28, -770], [28, -770]], C.cream, 13);
    }
  });
}

const tag = (s, t, t0, color = C.red) => { const p = pop(t, t0, 240, 17); if (p > 0) stamp(X, st.isPortrait ? 330 : 120, st.isPortrait ? 74 : 56, s, t, t0, -0.035, color); };

// ---------- adereços do canal ----------
/** Folhinha, a mascote: um calendário com rosto. n = número no peito. */
function mascote(x, y, s, o = {}) {
  const t = o.t || 0;
  group(x, y + Math.abs(Math.sin(t * 3.2)) * -14 * (o.pula ?? 1), s, Math.sin(t * 2.2) * 0.045, () => {
    for (const k of [-1, 1]) { limb([[k * 62, 150], [k * 66, 238]], C.ink, 20); paper(C.red, (c) => c.ellipse(k * 82, 250, 42, 21, 0, 0, TAU), 6); }
    const ac = o.acena ? 150 + Math.sin(t * 9) * 22 : 35; for (const [k, a] of [[-1, o.braco ?? 40], [1, ac]]) { const q = (a * Math.PI) / 180, hx = k * (146 + Math.sin(q) * 96), hy = 30 + Math.cos(q) * 96; limb([[k * 140, 30], [hx, hy]], C.ink, 20); paper("#fff", disc(hx, hy, 27), 6); }
    paper(C.cream, box(-150, -170, 300, 340, 26), 18); paper(C.red, (c) => c.roundRect(-150, -170, 300, 84, [26, 26, 0, 0]), 8);
    for (const k of [-70, 70]) { limb([[k, -206], [k, -140]], C.gold, 24); }
    const pisca = (t * 0.8) % 2.6 < 0.13; for (const e of [-1, 1]) { if (pisca) line([[e * 74, -14], [e * 34, -14]], C.ink, 10); else { paper("#fff", (c) => c.ellipse(e * 54, -14, 36, 42, 0, 0, TAU), 6); ctx.fillStyle = C.ink; ctx.beginPath(); ctx.arc(e * 54 + (o.look || 0) * 14, -8 + (o.lookY || 0) * 12, 19, 0, TAU); ctx.fill(); ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(e * 54 + (o.look || 0) * 14 + 7, -16 + (o.lookY || 0) * 12, 6, 0, TAU); ctx.fill(); } }
    if (o.boca === "o") paper("#8a2430", (c) => c.ellipse(0, 84, 24, 28, 0, 0, TAU), 5); else paper("#8a2430", (c) => { c.moveTo(-50, 62); c.quadraticCurveTo(0, 138, 50, 62); c.closePath(); }, 5);
    ctx.fillStyle = "rgba(226,80,60,.35)"; for (const k of [-1, 1]) { ctx.beginPath(); ctx.ellipse(k * 104, 50, 22, 15, 0, 0, TAU); ctx.fill(); }
    paper(C.cream2, poly([150, 118], [150, 144], [124, 170], [98, 170]), 6);
  });
}
/** Relógio de parede; min = minutos até a meia-noite (negativo) ou depois dela. */
function relogio(x, y, r, min, o = {}) {
  group(x, y, 1, o.rot || 0, () => { paper(o.aro || C.wood2, disc(0, 0, r * 1.13), 18); paper(C.cream, disc(0, 0, r), 5);
    for (let i = 0; i < 12; i++) { const an = (i / 12) * TAU; line([[Math.sin(an) * r * 0.82, -Math.cos(an) * r * 0.82], [Math.sin(an) * r * 0.92, -Math.cos(an) * r * 0.92]], C.ink, i % 3 ? r * 0.03 : r * 0.06); }
    const m = (min / 60) * TAU; line([[0, 0], [Math.sin(m / 12) * r * 0.5, -Math.cos(m / 12) * r * 0.5]], C.ink, r * 0.085); line([[0, 0], [Math.sin(m) * r * 0.76, -Math.cos(m) * r * 0.76]], C.red, r * 0.055); paper(C.ink, disc(0, 0, r * 0.075), 0); if (o.depois) o.depois(); });
}
/** Queima de fogos desenhada a partir de t0. */
function fogos(t, t0, o = {}) {
  const cores = o.cores || [C.gold, C.red, C.cream, "#5FC7B0", "#7FA8F0"];
  for (let i = 0; i < (o.n || 16); i++) { const r = createRng((o.seed || 80) + i), k = (t - t0 - i * (o.gap || 0.42)) / 1.4, x = (0.1 + 0.8 * r()) * st.W, y = (0.09 + 0.36 * r()) * st.H, col = cores[i % cores.length]; if (k <= 0 || k >= 1) continue;
    ctx.save(); ctx.globalAlpha = Math.min(1, 1.6 * (1 - k)); const R = 260 * A * Easing.easeOutCubic(k); for (let j = 0; j < 12; j++) { const an = (j / 12) * TAU + i, f = (q) => [x + Math.cos(an) * R * q, y + Math.sin(an) * R * q + 70 * k * k]; line([f(0.5), f(1)], C.ink, 24 * (1 - k * 0.5)); line([f(0.5), f(1)], col, 13 * (1 - k * 0.5)); } ctx.restore(); }
}
/** Mar em camadas. entre(i) desenha algo entre as ondas i e i+1. */
function mar(t, y0, n = 5, passo = 78, entre) {
  const cols = ["#2E5C8A", "#2A7090", "#2F8496", "#3E9A9F", "#5FB0AC", "#8CC7BC", "#C4E2D6"];
  for (let i = 0; i < n; i++) { const y = Y + (y0 + i * passo) * A, ph = t * (1.2 + i * 0.12) * (i % 2 ? 1 : -1), col = cols[Math.min(6, Math.round((i * 6) / Math.max(1, n - 1)))];
    paper(col, (q) => { q.moveTo(-60, st.H + 60); for (let x = -60; x <= st.W + 60; x += 45) q.lineTo(x, y + Math.sin(x * 0.012 + ph + i) * 19 * A); q.lineTo(st.W + 60, st.H + 60); q.closePath(); }, 7);
    for (let x = -100 + ((i * 170) % 260); x < st.W; x += 300) { const u = x + Math.sin(t + i) * 30, v = y + Math.sin(u * 0.012 + ph + i) * 19 * A + 30 * A; line([[u, v], [u + 40, v + 7], [u + 84, v]], "rgba(255,255,255,.75)", 7); } if (entre) entre(i, y); }
}
/** Prédios com janelas acesas. */
function predios(y, o = {}) {
  const r = createRng(o.seed || 4), cs = o.cores || ["#6E5A8E", "#574A7D", "#8B6B93", "#4B4270"]; let x = -40, i = 0;
  while (x < st.W + 40) { const w = (120 + r() * 90) * A, h = (240 + r() * 330) * A * (o.alt || 1), px = x; paper(cs[i % cs.length], box(px, y - h, w, h + 60, 4), 12); for (let a = 0; a < 3; a++) for (let b = 0; b < Math.floor(h / (70 * A)) - 1; b++) { ctx.fillStyle = r() > 0.42 ? "#FFD97A" : "rgba(20,12,40,.5)"; ctx.fillRect(px + w * (0.17 + a * 0.26), y - h + (34 + b * 66) * A, w * 0.15, 32 * A); } x += w + 6; i++; }
}
function coracao(x, y, s, cor = C.red) { group(x, y, s, 0, () => paper(cor, (c) => { c.moveTo(0, 48); c.bezierCurveTo(-85, -10, -52, -72, 0, -28); c.bezierCurveTo(52, -72, 85, -10, 0, 48); c.closePath(); }, 9)); }
function flor(x, y, s, cor = C.snow, rot = 0) { group(x, y, s, rot, () => { limb([[0, 0], [4, 92]], C.pine3, 13); for (let i = 0; i < 6; i++) { const a = (i / 6) * TAU; paper(cor, disc(Math.cos(a) * 27, Math.sin(a) * 27, 20), 6); } paper(C.gold, disc(0, 0, 17), 0); }); }
function vela(x, y, s, t) { group(x, y, s, 0, () => { paper(C.snow, box(-17, -78, 34, 88, 5), 6); paper(C.gold, (c) => { const q = Math.sin(t * 13 + x) * 6; c.moveTo(0, -88); c.quadraticCurveTo(-24, -108, q, -152); c.quadraticCurveTo(24, -108, 0, -88); c.closePath(); }, 6); }); }
function tambor(x, y, s, cor = C.wood2) { group(x, y, s, 0, () => { paper(cor, (c) => { c.moveTo(-78, -120); c.lineTo(78, -120); c.lineTo(52, 130); c.lineTo(-52, 130); c.closePath(); }, 14); for (let i = -2; i <= 2; i++) line([[i * 32, -98], [i * 22, 40]], C.cream, 6); paper(C.cream, (c) => c.ellipse(0, -122, 84, 26, 0, 0, TAU), 8); }); }
/** Nuvem de contorno único. */
function nuvem(x, y, s, cor = C.snow) { group(x, y, s, 0, () => { const b = [[-190, 0, 70], [-100, -50, 95], [20, -75, 115], [130, -35, 88], [205, 5, 62]], w = 10 / escala(); for (const [c, e] of [[C.ink, w], [cor, 0]]) { ctx.fillStyle = c; ctx.beginPath(); for (const [u, v, r] of b) { ctx.moveTo(u + r + e, v); ctx.arc(u, v, r + e, 0, TAU); } ctx.rect(-190, -40, 395, 107 + e); ctx.fill(); } }); }
/** Placa de papel com uma ou duas linhas. */
function placa(x, y, w, h, l1, l2, o = {}) { group(x, y, o.s ?? 1, o.rot || 0, () => { paper(o.cor || C.cream, box(-w / 2, -h / 2, w, h, 16), 14); text(l1, 0, l2 ? -h * 0.14 : 4, o.t1 || h * (l2 ? 0.42 : 0.62), o.ink || C.ink, { maxWidth: w * 0.88 }); if (l2) text(l2, 0, h * 0.27, o.t2 || h * 0.2, o.ink2 || C.red, { maxWidth: w * 0.86 }); }); }
/** Balão de fala; lado = -1 ou 1 indica para onde a ponta desce. */
function balao(x, y, s, txt, o = {}) { group(x, y, s, o.rot || 0, () => { const k = o.lado || 1; paper(o.cor || C.snow, (c) => { c.ellipse(0, 0, 150, 92, 0, k > 0 ? 0.95 : 1.55, (k > 0 ? 0.95 : 1.55) + TAU - 0.6); c.lineTo(k * 105, 158); c.closePath(); }, 12); text(txt, 0, 4, o.t || 100, o.ink || C.red, { maxWidth: 240 }); }); }
function risco(x0, y0, x1, y1, t, t0, w = 24, cor = C.red) { const p = clamp((t - t0) / 0.2, 0, 1); if (p > 0) { line([[x0, y0], [lerp(x0, x1, p), lerp(y0, y1, p)]], C.ink, w + 12); line([[x0, y0], [lerp(x0, x1, p), lerp(y0, y1, p)]], cor, w); } }
const PELES = ["#8B5434", "#E2AE84", "#C98A5B", "#6E3F25", "#F0C6A0"];
/** Grupo variado de pessoas lado a lado. */
function turma(t, y, o = {}) {
  const n = o.n || 5, larg = o.larg || 680, meio = Math.floor(n / 2), ordem = [...Array(n).keys()].filter((i) => i !== meio).concat(meio); for (const i of ordem) { const mid = i === Math.floor(n / 2) && o.crianca !== false, x = n > 1 ? (o.dx || 0) - larg / 2 + (i * larg) / (n - 1) : 0;
    pessoa(x, y + (mid ? 85 : 0) - (o.pula ? Math.abs(Math.sin(t * 5 + i)) * o.pula : 0), (o.s || 0.6) * (mid ? 0.78 : 1), { t: t + i, skin: PELES[i % 5], cabelo: ["curto", "afro", "coque", "longo", "curto"][i % 5], hair: ["#2A1B18", "#2A1B18", "#6b3b1f", "#1f1512", C.cream][i % 5], beard: i % 5 === 4, robe: o.branco ? C.snow : [C.pine3, C.gold, C.red, "#5B8FC7", C.red2][i % 5], robe2: o.branco ? C.cream2 : C.snow, calca: o.branco ? "#EFE3CC" : [C.night2, C.wood, C.night2, C.wood, C.night2][i % 5], roupa: i % 5 === 3 || i % 5 === 1 ? "vestido" : "normal", look: x < 0 ? 1 : x > 0 ? -1 : 0, bl: o.bl ?? 40, br: o.br ?? 40, smile: true, mood: 0.8, ...(o.extra || {}) }); }
}
/** Tela final padrão: a mascote chama o próximo vídeo. */
function fim(t, t0, titulo, l2) {
  bg("#E0533B", "#B93326"); rays(X, Y, 10, 1900, 18, t * 0.12, "rgba(255,214,110,.22)");
  art(() => { mascote(0, 215, lerp(0.4, 1.12, clamp(pop(t, t0, 130, 13), 0, 1.1)), { t, acena: true }); placa(0, -275, 860, 250, titulo, l2, { s: pop(t, t0 + 0.35), rot: -0.03, t1: 104, t2: 62 }); });
  tag("PRÓXIMO VÍDEO", t, t0 + 0.2, C.ink);
}

// ---------- legenda palavra a palavra ----------
const chunks = []; { let b = [];
  words.forEach((w, i) => { // a voz não devolve pontuação; pausas separam as frases
    b.push(w); const len = b.reduce((n, x) => n + x.text.length + 1, 0), next = words[i + 1];
    if (!next || next.start - w.end > 0.2 || len + next.text.length > 21) { chunks.push(b); b = []; } }); }
function captions(t) {
  const i = chunks.findIndex((c, k) => t >= c[0].start - 0.05 && t < Math.min(c.at(-1).end + 0.35, chunks[k + 1]?.[0].start - 0.05 || 1e9)); if (i < 0) return;
  const c = chunks[i], y = st.isPortrait ? 1455 : 965, size = st.isPortrait ? 72 : 56, s = lerp(0.86, 1, clamp(pop(t, c[0].start - 0.05, 420, 24), 0, 1.05));
  ctx.save(); ctx.font = `800 ${size}px ${RUB}`; const gap = size * 0.28, ws = c.map((w) => ctx.measureText(w.text).width), tot = ws.reduce((x, w) => x + w, 0) + gap * (c.length - 1); ctx.restore();
  const k = Math.min(1, (st.isPortrait ? 860 : 1300) / tot);
  group(st.W / 2, y, s * k, 0, () => { let x = -tot / 2; c.forEach((w, j) => { const on = t >= w.start - 0.03 && (j === c.length - 1 || t < c[j + 1].start - 0.03); st.drawText(w.text, x, 0, { size, weight: 800, family: RUB, color: on ? "#FFD04A" : "#FFFFFF", baseline: "middle", strokeColor: C.ink, strokeWidth: 17, role: "caption" }); x += ws[j] + gap; }); });
}
const SHEETS = [C.cream, C.gold, C.pine2, C.cream, C.red, C.gold, C.night2, C.red];
function wipe(t) { CUTS.forEach((c, i) => { const p = (t - c + 0.24) / 0.48; if (p <= 0 || p >= 1) return; const h = st.H * 1.25, y = lerp(st.H + 60, -h - 60, Easing.easeInOutCubic(p)), r = createRng(i + 40);
  paper(SHEETS[i % SHEETS.length], (q) => { q.moveTo(-20, y); for (let x = -20; x <= st.W + 40; x += 45) q.lineTo(x, y + r() * 34); for (let x = st.W + 40; x >= -20; x -= 45) q.lineTo(x, y + h + r() * 34); q.closePath(); }, 34); }); }


/** Desenha a cena ativa, a transição, a legenda e a textura de papel. */
function rodar(scenes) {
  st.start((t) => {
    ctx.lineJoin = "round";
    boil = Math.floor(t * 8) % 5;
    scenes[CUTS.filter((c) => t >= c).length](Math.floor(t * 12 + 1e-6) / 12); // desenho em 12 quadros por segundo
    wipe(t); captions(t);
    ctx.save(); ctx.fillStyle = ctx.createPattern(grain, "repeat"); ctx.fillRect(0, 0, st.W, st.H); ctx.restore();
  });
}
return { X, Y, A, rodar, SLAB, pop, ease, paper, box, disc, poly, group, text, line, rays, hills, bg, snow, stars, sheet, stamp, man, pessoa, mascote, relogio, fogos, mar, predios, coracao, flor, vela, tambor, nuvem, placa, balao, risco, turma, fim, limb, PELES, tree, sun, temple, church, art, tag, ctx, C, RUB };
}
