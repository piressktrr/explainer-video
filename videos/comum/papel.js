/**
 * Kit de papel recortado do canal: personagens, cenários, legenda palavra a palavra e transições.
 * Uso: veja videos/ano-novo-calendario/index.html.
 */
import { clamp, lerp, spring, createRng, Easing, TAU } from "/core/runtime/motion.js";

const VOICE_OFFSET = 0.25; // mix_master.py começa a voz aqui
const norm = (s) => s.toLowerCase().replace(/[^\p{L}\p{N} -]/gu, "").trim();

/** Fontes + narracao.json. `at("frase")` devolve o segundo em que ela começa, sempre em ordem de leitura. */
export async function carregar() {
  const fonte = (nome, arq, weight) => new FontFace(nome, `url(${new URL("fonts/" + arq, import.meta.url)})`, { weight }).load().then((f) => document.fonts.add(f));
  const [voz] = await Promise.all([
    fetch("narracao.json").then((r) => r.json()),
    fonte("Slab", "alfa-slab-one-latin-400-normal.woff2", "400"), fonte("Rubik", "rubik-latin-800-normal.woff2", "800"),
  ]);
  const words = voz.words.map((w) => ({ ...w, start: w.start + VOICE_OFFSET, end: w.end + VOICE_OFFSET }));
  let cursor = 0;
  function at(phrase) {
    const want = norm(phrase);
    for (let i = cursor; i < words.length; i++) {
      let acc = "";
      for (let j = i; j < words.length && acc.length < want.length; j++) acc = (acc + " " + norm(words[j].text)).trim();
      if (acc === want) { cursor = i + 1; return words[i].start; }
    }
    throw new Error("Frase não encontrada na narração: " + phrase);
  }
  return { words, at, duration: Math.ceil((words.at(-1).end + 0.9) * 10) / 10 };
}

export function criarPapel(st, words, CUTS) {
const art = (fn, zoom = 1, dy = 0) => group(X, Y + dy, A * zoom, 0, fn);
const X = st.W / 2, Y = st.isPortrait ? 830 : 500, A = st.isPortrait ? 1 : 0.64;
const { ctx } = st, C = {
  pine: "#12302F", pine2: "#1D4A45", pine3: "#2C6A5E", red: "#D8402B", red2: "#A92B1E", cream: "#F6E7C8", cream2: "#E5CFA3",
  gold: "#F2B43C", gold2: "#D98A1F", ink: "#221A1C", night: "#172447", night2: "#25396B", snow: "#FFF8EA", wood: "#6B3E26", wood2: "#8E5835", sky: "#F08A4B",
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
function paper(color, path, sh = 16) {
  ctx.save();
  if (sh) { ctx.shadowColor = "rgba(10,6,12,.42)"; ctx.shadowBlur = sh * 1.3; ctx.shadowOffsetY = sh * 0.55; }
  ctx.fillStyle = color; ctx.beginPath(); path(ctx); ctx.fill(); ctx.restore();
}
const box = (x, y, w, h, r = 6) => (c) => c.roundRect(x, y, w, h, r);
const disc = (x, y, r) => (c) => c.arc(x, y, r, 0, TAU);
const poly = (...p) => (c) => { p.forEach(([x, y], i) => (i ? c.lineTo(x, y) : c.moveTo(x, y))); c.closePath(); };
function group(x, y, s, rot, fn) { if (s <= 0.002) return; ctx.save(); ctx.translate(x, y); ctx.rotate(rot); ctx.scale(s, s); fn(); ctx.restore(); }
const text = (s, x, y, size, color, o = {}) => st.drawText(s, x, y, { size, color, weight: 400, family: SLAB, align: "center", baseline: "middle", ...o });
function line(pts, color, w) { ctx.save(); ctx.strokeStyle = color; ctx.lineWidth = w; ctx.lineCap = ctx.lineJoin = "round"; ctx.beginPath(); pts.forEach(([x, y], i) => (i ? ctx.lineTo(x, y) : ctx.moveTo(x, y))); ctx.stroke(); ctx.restore(); }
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
  text(big, x, y + h * 0.075, h * (o.k || 0.48), o.ink || C.ink, { maxWidth: w * 0.88, decorative: o.deco });
  if (sub) text(sub, x, y + h * 0.385, h * 0.105, C.red, { maxWidth: w * 0.86, decorative: o.deco });
}
function stamp(x, y, s, label, t, t0, rot = -0.1, color = C.red) {
  if (t < t0) return; const p = clamp((t - t0) / 0.16, 0, 1);
  group(x, y, lerp(2.3, 1, Easing.easeOutCubic(p)), rot, () => {
    ctx.save(); ctx.globalAlpha = p; ctx.font = `400 ${s}px ${SLAB}`; const w = ctx.measureText(label).width + s * 0.9; ctx.restore();
    paper(color, box(-w / 2, -s * 0.8, w, s * 1.6, 12), 16); text(label, 0, s * 0.04, s, C.cream, { alpha: p });
  });
}
function man(x, y, s, o) { // sábio de túnica: o.robe, o.skin, o.hair, o.beard, o.raise, o.look, o.mood
  group(x, y, s, Math.sin(o.t * 1.7 + x) * 0.015, () => {
    const blink = (o.t * 0.9 + x * 0.01) % 3 < 0.12 ? 0.12 : 1;
    if (o.raise !== undefined) { ctx.save(); ctx.translate(84, 60); ctx.rotate(lerp(0.9, -0.25, clamp(o.raise, 0, 1.2))); paper(o.robe2, box(-32, -170, 64, 200, 32), 10); paper(o.skin, disc(0, -180, 34), 6); ctx.restore(); }
    paper(o.robe, (c) => { c.moveTo(-90, 10); c.quadraticCurveTo(0, -50, 90, 10); c.lineTo(165, 430); c.lineTo(-165, 430); c.closePath(); }, 18);
    paper(o.robe2, (c) => { c.moveTo(-90, 12); c.quadraticCurveTo(-10, 40, 60, 430); c.lineTo(-30, 430); c.quadraticCurveTo(-50, 160, -90, 12); }, 6);
    paper(o.skin, box(-30, -60, 60, 80, 20), 0);
    paper(o.hair, disc(0, -138, 96), 10);
    paper(o.skin, (c) => c.ellipse(0, -122, 78, 84, 0, 0, TAU), 4);
    if (o.beard) paper(o.hair, (c) => { c.moveTo(-80, -120); c.quadraticCurveTo(-74, 14, 0, 46); c.quadraticCurveTo(74, 14, 80, -120); c.quadraticCurveTo(56, -82, 0, -88); c.quadraticCurveTo(-56, -82, -80, -120); }, 5);
    for (const e of [-1, 1]) {
      paper("#fff", (c) => c.ellipse(e * 30, -136, 17, 19 * blink, 0, 0, TAU), 0);
      if (blink === 1) paper(C.ink, disc(e * 30 + (o.look || 0) * 7, -134, 8.5), 0);
      line([[e * 48, -172 + (o.mood || 0) * 5], [e * 16, -168 - (o.mood || 0) * 9]], o.hair === C.cream ? C.cream2 : C.ink, 8);
    }
    paper(o.skin2, (c) => { c.moveTo(-9, -104); c.quadraticCurveTo(0, -146, 11, -104); c.closePath(); }, 0);
    if (o.smile) { ctx.save(); ctx.strokeStyle = "#7a2b22"; ctx.lineWidth = 8; ctx.lineCap = "round"; ctx.beginPath(); ctx.arc(0, -92, 26, 0.3, Math.PI - 0.3); ctx.stroke(); ctx.restore(); } else if (o.talk) paper("#7a2b22", (c) => c.ellipse(0, -74, 16, 5 + 9 * Math.abs(Math.sin(o.t * 11)), 0, 0, TAU), 0); else line([[-15, -76], [15, -76 - (o.mood || 0) * 5]], "#7a2b22", 6);
  });
}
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
  rays(x, y, r * 1.02, r * 1.62, 16, t * 0.18, C.gold2, 14); rays(x, y, r * 1.02, r * 1.42, 16, -t * 0.12 + 0.2, C.gold, 8);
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
    scenes[CUTS.filter((c) => t >= c).length](t);
    wipe(t); captions(t);
    ctx.save(); ctx.fillStyle = ctx.createPattern(grain, "repeat"); ctx.fillRect(0, 0, st.W, st.H); ctx.restore();
  });
}
return { X, Y, A, rodar, SLAB, pop, ease, paper, box, disc, poly, group, text, line, rays, hills, bg, snow, stars, sheet, stamp, man, tree, sun, temple, church, art, tag, ctx, C, RUB };
}
