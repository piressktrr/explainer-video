/**
 * Palco dos canais novos (Exagerópolis e A Casa do Troco).
 * Reaproveita só o motor 3D de videos/comum; letreiro, legenda, transição, raio X e tela de voto são daqui.
 * episodio({ id, titulo, bgm, frases, cortes, sons, voto }, canal, (kit) => [cenas]);
 *   frases: { nome: "trecho da narração" } na ordem falada. cortes: nomes que trocam de cena.
 *   voto: { a: [título, objeto3d], b: [título, objeto3d] }; a tela abre na frase "voto" e revela em "Letra A" / "Letra B".
 */
import { ExplainerStage } from "/core/runtime/stage.js";
import * as MO from "/core/runtime/motion.js";
import { carregar, criarDesenho } from "../../videos/comum/desenho.js";
import { criar3D, THREE } from "../../videos/comum/tresd.js";
import { criarMundo } from "../../videos/comum/mundo.js";
const { clamp, lerp, spring, Easing, TAU, createRng } = MO;
const INK = "#160F1E";
export const fontes = () => Promise.all([["Titan", "titan-one-latin-400-normal", "400"], ["Baloo", "baloo-2-latin-800-normal", "800"]].map(([n, f, w]) => new FontFace(n, `url(${new URL(`fonts/${f}.woff2`, import.meta.url)})`, { weight: w }).load().then((x) => document.fonts.add(x))));

/** Ferramentas de desenho e 3D; também usadas pelo gerador da marca, sem narração. */
export function criarKit(st, canal) {
  const base = criarDesenho(st, [], []), d3 = criar3D(st.ctx, { traco: canal.traco || 1.7 }), mundo = criarMundo(st, base, d3), { ctx } = st, P = st.isPortrait, X = st.W / 2;
  const pop = (t, t0, k = 230, d = 13) => (t < t0 ? 0 : spring(t - t0, { stiffness: k, damping: d }));
  const seg = (t, a, b) => clamp((t - a) / (b - a), 0, 1);
  const FAM = canal.fonte;
  const escreve = (s, x, y, size, cor = "#FFF", o = {}) => st.drawText(s, x, y, { size, color: cor, weight: canal.peso || 400, family: FAM, align: "center", baseline: "middle", strokeColor: INK, strokeWidth: size * 0.24, ...o });
  const bloco = (x, y, w, h, r, cor, tr = 12) => { ctx.beginPath(); ctx.roundRect(x, y, w, h, r); ctx.fillStyle = cor; ctx.fill(); if (tr) { ctx.lineWidth = tr; ctx.strokeStyle = INK; ctx.lineJoin = "round"; ctx.stroke(); } };
  const em = (x, y, s, r, fn) => { if (s < 0.003) return; ctx.save(); ctx.translate(x, y); ctx.rotate(r); ctx.scale(s, s); fn(); ctx.restore(); };
  /** Letreiro de capa: linhas [[texto, tamanho, cor, fundo?]]. o: { y, rot, x, ate } em coordenadas de 1080×1920. */
  function letreiro(linhas, o = {}) {
    const k = P ? 1 : 0.6; em(P ? o.x || X : X, (o.y || 250) * (P ? 1 : 0.42), k * (o.s ?? 1), o.rot || 0, () => { let y = 0, ant = 0; for (const [s, z, cor, fundo] of linhas) { const alt = z * (fundo ? 1.36 : 1.02); if (ant) y += (ant + alt) / 2; ant = alt;
      if (fundo) { ctx.font = `${canal.peso || 400} ${z}px ${FAM}`; const w = Math.min(980, ctx.measureText(s).width) + z * 0.6; bloco(-w / 2 + 9, y - z * 0.62 + 12, w, z * 1.24, z * 0.2, INK, 10); bloco(-w / 2, y - z * 0.62, w, z * 1.24, z * 0.2, fundo, 12); escreve(s, 0, y + z * 0.04, z, cor, { strokeWidth: 0, maxWidth: 980 }); } else escreve(s, 0, y, z, cor, { maxWidth: 1000 }); } });
  }
  /** Etiqueta que salta no alto da tela. */
  function etiqueta(s, t, t0, cor = canal.cores[0], o = {}) { if (t < t0) return; const z = o.z || 78, p = pop(t, t0); em(X, P ? o.y || 235 : 90, (P ? 1 : 0.62) * p, (o.rot ?? -0.03) + 0.02 * Math.sin(t * 2.4), () => { ctx.font = `${canal.peso || 400} ${z}px ${FAM}`; const w = Math.min(900, ctx.measureText(s).width) + 84; bloco(-w / 2 + 10, -z * 0.78 + 14, w, z * 1.56, z * 0.42, INK, 8); bloco(-w / 2, -z * 0.78, w, z * 1.56, z * 0.42, cor, 13); escreve(s, 0, z * 0.05, z, o.txt || "#FFF", { maxWidth: 900, strokeWidth: o.txt ? 0 : z * 0.2 }); }); }
  /** Número gigante que conta de a até b. */
  const conta = (t, t0, t1, a, b, y, z = 190, cor = "#FFE14A", suf = "") => { const v = lerp(a, b, Easing.easeOutCubic(seg(t, t0, t1))); em(X, P ? y : y * 0.42, P ? 1 : 0.6, 0, () => escreve(Math.round(v).toLocaleString("pt-BR") + suf, 0, 0, z, cor, { maxWidth: 980 })); };
  const ceu = (a, b) => base.bg(a, b);
  /** Raios de desenho girando no fundo. */
  const raios = (cor, t = 0, y = P ? 900 : 520, n = 16) => { ctx.save(); ctx.fillStyle = cor; for (let i = 0; i < n; i++) { const a = (i / n) * TAU + t * 0.12; ctx.beginPath(); ctx.moveTo(X, y); ctx.lineTo(X + Math.cos(a) * 2400, y + Math.sin(a) * 2400); ctx.lineTo(X + Math.cos(a + TAU / n / 2) * 2400, y + Math.sin(a + TAU / n / 2) * 2400); ctx.fill(); } ctx.restore(); };
  const malhaX = () => { ctx.save(); ctx.strokeStyle = "rgba(120,235,255,.17)"; ctx.lineWidth = 3; for (let i = 0; i < st.W; i += 72) { ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, st.H); ctx.stroke(); } for (let i = 0; i < st.H; i += 72) { ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(st.W, i); ctx.stroke(); } ctx.restore(); };
  /** Fundo azul de raio X para uma cena inteira em corte. */
  const fundoX = (t) => { base.bg("#0B2C5E", "#071633"); malhaX(); const y = ((t * 0.42) % 1.2 - 0.1) * st.H, g = ctx.createLinearGradient(0, y - 90, 0, y + 90); g.addColorStop(0, "rgba(110,240,255,0)"); g.addColorStop(0.5, "rgba(110,240,255,.32)"); g.addColorStop(1, "rgba(110,240,255,0)"); ctx.fillStyle = g; ctx.fillRect(0, y - 90, st.W, 180); };
  /** Lente de raio X: mostra outra cena dentro de um círculo. (x, y, r) em pixels de tela de 1080×1920. */
  function lente(t, t0, x, y, r, dentro) { const p = pop(t, t0, 160, 15); if (p < 0.01) return; const k = P ? 1 : 0.55, R = r * p * k, cx = P ? x : X + (x - 540) * k, cy = P ? y : y * 0.55 + 20;
    ctx.save(); ctx.lineCap = "round"; for (const [w, c] of [[74, INK], [42, canal.cores[1]]]) { ctx.lineWidth = w * k; ctx.strokeStyle = c; ctx.beginPath(); ctx.moveTo(cx + R * 0.74, cy + R * 0.74); ctx.lineTo(cx + R * 1.26, cy + R * 1.26); ctx.stroke(); }
    ctx.beginPath(); ctx.arc(cx, cy, R, 0, TAU); ctx.save(); ctx.clip(); fundoX(t); dentro(t); ctx.restore(); for (const [w, c] of [[54, INK], [28, "#FFFFFF"], [8, "#7FEBFF"]]) { ctx.lineWidth = w * k; ctx.strokeStyle = c; ctx.beginPath(); ctx.arc(cx, cy, R, 0, TAU); ctx.stroke(); } ctx.restore(); }
  /** Olhos de desenho com pálpebra. dist, r, cor da pálpebra. */
  function olhos(o = {}) { const g = new THREE.Group(), { G, bola } = mundo, r = o.r || 0.2, d = o.d || 0.19, L = [-1, 1].map((k) => { const e = G(bola(r, "#FFFFFF", [0, 0, 0], [1, 1.14, 0.62], { w: 0.022 })), p = G(bola(r * 0.5, INK, [0, 0, 0], [1, 1.12, 0.45], { w: 0 }), bola(r * 0.17, "#FFFFFF", [r * 0.17, r * 0.22, r * 0.2], [1, 1, 0.5], { w: 0 })); p.position.z = r * 0.54; e.children[0].children[0].material = mundo.basic('#FFFFFF'); const pal = new THREE.Mesh(new THREE.SphereGeometry(r * 1.13, 20, 12, 0, TAU, 0, Math.PI / 2), d3.toon(o.cor || "#888")); pal.scale.set(1, 1.14, 0.72); e.add(p, pal); e.position.x = k * d; e.p = p; e.pal = pal; g.add(e); return e; });
    /** m: "normal" | "fecha" | "meio" | "bravo" | "arregala"; vx, vy: para onde olha. */
    g.olha = (t, m = "normal", vx = 0, vy = 0) => { const pis = (t * 0.9 + (o.fase || 0)) % 3.1 < 0.14; L.forEach((e, i) => { const k = i ? 1 : -1, f = m === "fecha" || (pis && m !== "arregala"); e.p.position.x = vx * r * 0.42; e.p.position.y = vy * r * 0.42; e.p.visible = !f; e.pal.visible = f || m === "meio" || m === "bravo"; e.pal.rotation.set(f ? 1.5 : m === "meio" ? -0.12 : -0.22, 0, m === "bravo" ? -k * -0.5 : 0); if (f) e.pal.rotation.x = 0.0, e.pal.scale.y = 1.14; e.scale.setScalar(m === "arregala" ? 1.22 : 1); e.p.scale.setScalar(m === "arregala" ? 0.62 : 1); if (f) { e.pal.rotation.x = 1.35; } }); }; return g; }
  /** Boca desenhada: "sorri" | "o" | "triste" | "grita" | "reta" | "fala". */
  function boca(s = 1) { const g = new THREE.Group(), mk = (geo, cor = "#7A1430") => new THREE.Mesh(geo, mundo.basic(cor)), fio = (pts) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(([a, b]) => new THREE.Vector3(a * s, b * s, 0))), 14, 0.022 * s, 6), mundo.basic(INK));
    const arco = (R, a, b) => { const q = new THREE.CircleGeometry(R * s, 24, a, b); return q; }, comFio = (geo, w = 1.22) => { const h = mk(geo.clone(), INK); h.scale.setScalar(w); h.position.z = -0.006; const l = mk(new THREE.CircleGeometry(0.055 * s, 14), "#FF7A9A"); return mundo.G(h, mk(geo), l); };
    const B = { sorri: comFio(arco(0.15, Math.PI, Math.PI)), o: comFio(arco(0.075, 0, TAU)), grita: comFio(arco(0.17, 0, TAU), 1.16), reta: fio([[-0.11, 0], [0, 0.005], [0.11, 0]]), triste: fio([[-0.13, -0.05], [0, 0.03], [0.13, -0.05]]), leve: fio([[-0.13, 0.03], [0, -0.045], [0.13, 0.03]]) };
    B.sorri.children[2].position.set(0, -0.09 * s, 0.004); B.grita.children[2].position.set(0, -0.09 * s, 0.004); B.grita.children[2].scale.setScalar(1.6); B.o.children[2].visible = false; for (const k in B) g.add(B[k]);
    g.poe = (t, m = "leve") => { let q = m; if (m === "fala") q = ["sorri", "o", "leve", "sorri", "o"][Math.floor(t * 9) % 5]; for (const k in B) B[k].visible = k === q; if (q === "grita") B.grita.scale.y = 1 + 0.12 * Math.sin(t * 40); }; return g; }
  /** Braço ou perna de macarrão: sai de (0,0,0) e termina na mão. set(x, y, z, dobra). */
  function membro(cor, esp, corMao, rMao, sapato) { const N = 7, g = new THREE.Group(), S = Array.from({ length: N }, () => { const m = mundo.cil(esp, esp, 1, cor, [0, 0, 0], { w: 0.02, n: 10 }); g.add(m); return m; }), m = sapato ? mundo.bola(rMao, corMao, [0, 0, 0], [0.92, 0.62, 1.35], { w: 0.026 }) : mundo.bola(rMao, corMao, [0, 0, 0], null, { w: 0.026 }), mao = new THREE.Group(); mao.add(m); g.add(mao); g.mao = mao; const up = new THREE.Vector3(0, 1, 0), v = new THREE.Vector3();
    g.vai = (x, y, z = 0, dobra = 0.15, dz = 0) => { const f = (k) => { const q = Math.sin(k * Math.PI); const l = Math.hypot(x, y) || 1; return [x * k + (-y / l) * dobra * q, y * k + (x / l) * dobra * q, z * k + dz * q]; }; for (let i = 0; i < N; i++) { const a = f(i / N), b = f((i + 1) / N); v.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]); const l = v.length(); S[i].position.set((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2); S[i].quaternion.setFromUnitVectors(up, v.normalize()); S[i].scale.y = l * 1.12; } mao.position.set(x, y, z + (sapato ? rMao * 0.4 : 0)); }; return g; }
  /** Corpo + rosto + membros: base de todos os personagens. */
  function rig(corpo, o) { const g = new THREE.Group(), c = new THREE.Group(); g.add(c); c.add(corpo); const e = olhos({ ...o.olho, fase: o.fase }), b = boca(o.boca || 1); e.position.set(0, o.yo, o.zo); b.position.set(0, o.yb, o.zb); c.add(e, b); g.corpo = c; g.olhos = e;
    const br = [-1, 1].map((k) => { const m = membro(o.membro, o.esp || 0.055, o.mao, o.rm || 0.12); m.position.set(k * o.xb, o.ybr, 0.02); c.add(m); return m; }), pe = [-1, 1].map((k) => { const m = membro(o.perna || o.membro, (o.esp || 0.055) * 1.1, o.sapato, o.rs || 0.15, true); m.position.set(k * o.xp, o.yp, 0); g.add(m); return m; }); g.mao = (k) => br[k < 0 ? 0 : 1].mao;
    /** p: { bl, br (graus: 0 baixo, 90 lado, 180 cima), fl, fr (à frente 0..1), olho, boca, vx, vy, anda, pula (altura), tomba, incl, esp (amassa -1..1), treme, vira } */
    g.pose = (t, p = {}) => { const an = p.anda ? t * p.anda : 0, f = o.fase || 0, resp = Math.sin(t * 3.4 + f * 2) * 0.018, pul = p.pula ? Math.abs(Math.sin(t * (p.ritmo || 6) + f)) * p.pula : p.alto || 0, sq = (p.esp || 0) + resp + (p.pula ? (pul / p.pula - 0.4) * 0.12 : 0), h = p.anda ? Math.abs(Math.sin(an)) * 0.06 : 0; c.position.set((p.treme || 0) * Math.sin(t * 61 + f), pul + h + (p.baixa || 0), 0); c.scale.set(1 - sq * 0.6, 1 + sq, 1 - sq * 0.6); c.rotation.set(p.incl || 0, p.vira || 0, (p.tomba || 0) + (p.anda ? Math.sin(an) * 0.06 : 0));
      e.olha(t, p.olho, p.vx || 0, p.vy || 0); b.poe(t, p.boca); const L = o.lb || 0.42; [[-1, p.bl ?? 25, p.fl || 0], [1, p.br ?? 25, p.fr || 0]].forEach(([k, a, fz], i) => { const q = ((a + (p.anda ? Math.sin(an + i * Math.PI) * 14 : 0)) * Math.PI) / 180, kz = Math.cos(fz * 1.4), l = L * (p.longo || 1); br[i].vai(k * Math.sin(q) * l * kz, -Math.cos(q) * l * (fz ? kz : 1), Math.sin(fz * 1.4) * l + (p.anda ? Math.sin(an + i * Math.PI) * 0.16 : 0), k * (p.dob ?? 0.09)); });
      pe.forEach((m, i) => { const w = p.anda ? Math.sin(an + i * Math.PI) : 0, ab = p.abre || 0; m.position.y = o.yp + pul + h + (p.baixa || 0); const ch = p.solta || pul > 0.02 ? -o.yp - Math.sin(t * 9 + i * 2) * 0.03 : -o.yp - pul - h - (p.baixa || 0) + Math.max(0, w) * 0.12; m.vai((i ? 1 : -1) * (0.04 + ab), ch + (o.rs || 0.15) * 0.55, w * 0.22, (i ? 1 : -1) * 0.03, 0.03); }); }; g.pose(0); return g; }
  return { ...base, ...mundo, ...MO, d3, THREE, ctx, st, P, X, pop, seg, escreve, bloco2: bloco, em, letreiro, etiqueta, conta, ceu, raios, fundoX, malhaX, lente, olhos, boca, membro, rig, INK };
}

export async function episodio(def, canal, montar) {
  const [{ words, at, duration }] = await Promise.all([carregar(), fontes()]);
  const T = {}; for (const [k, f] of Object.entries(def.frases)) T[k] = at(f); T.voto = at(def.voto.em); T.a = at("Letra A"); T.b = at("Letra B"); T.comenta = at(def.voto.comenta || "Comenta");
  const CUTS = [...def.cortes, "voto"].map((k) => T[k] - 0.1), ev = (t, sfx, gain) => ({ t: Math.max(0, t), sfx, gain });
  const st = new ExplainerStage({ id: def.id, title: def.titulo, duration, fps: 30, bg: canal.fundo, bgm: def.bgm, lang: "pt",
    events: [...CUTS.map((c, i) => ev(c - 0.22, canal.somCorte[i % canal.somCorte.length], canal.ganhoCorte)), ...(def.sons || []).map(([k, s, g = 0.5, d = 0]) => ev((typeof k === "number" ? k : T[k]) + d, s, g)), ev(T.a, "voto", 0.45), ev(T.b, "voto", 0.45), ev(T.comenta, "pop", 0.5)] });
  const kit = criarKit(st, canal), { ctx, em, pop, escreve, P, X } = kit, extra = canal.montar(kit);
  const cenas = await montar({ ...kit, ...extra, T, inicio: (k) => T[k] - 0.1 });

  // legenda: a palavra falada cresce e ganha cor
  const grupos = []; { let b = []; words.forEach((w, i) => { b.push(w); const len = b.reduce((n, x) => n + x.text.length + 1, 0), nx = words[i + 1]; if (!nx || nx.start - w.end > 0.17 || len + nx.text.length > 15 || b.length === 3) { grupos.push(b); b = []; } }); }
  function legenda(t) { const i = grupos.findIndex((g, k) => t >= g[0].start - 0.04 && t < Math.min(g.at(-1).end + 0.3, grupos[k + 1]?.[0].start - 0.04 || 1e9)); if (i < 0) return;
    const g = grupos[i], z = P ? 92 : 62, y = P ? 1420 : 940, W = g.map((w) => { ctx.font = `${canal.peso || 400} ${z}px ${canal.fonte}`; return ctx.measureText(w.text.toUpperCase()).width; }), gap = z * 0.42, tot = W.reduce((a, b) => a + b, 0) + gap * (g.length - 1), k = Math.min(1, (P ? 900 : 1300) / tot);
    em(X, y, k, 0, () => { let x = -tot / 2; const des = []; g.forEach((w, j) => { const on = t >= w.start - 0.03 && (j === g.length - 1 || t < g[j + 1].start - 0.03), q = on ? 1 + 0.1 * clamp(pop(t, w.start - 0.03, 420, 16), 0, 1.3) : 1; des.push([on, w, x + W[j] / 2, q, j]); x += W[j] + gap; }); des.sort((a, b) => a[0] - b[0]).forEach(([on, w, cx, q, j]) => em(cx, 0, q, on ? (j % 2 ? 0.025 : -0.025) : 0, () => escreve(w.text.toUpperCase(), 0, 0, z, on ? canal.destaque[i % canal.destaque.length] : "#FFFFFF", { strokeWidth: 26, role: "caption" }))); }); }

  /** Tela de voto: duas metades, cada uma com letra, título e objeto 3D. */
  function voto(t) {
    const W = st.W, H = st.H, [c1, c2] = canal.voto, pa = pop(t, T.a, 150, 14), pb = pop(t, T.b, 150, 14), meio = P ? H * 0.4 : H;
    const metade = (i, [tit, obj], p, on) => { ctx.save(); ctx.beginPath(); if (P) { if (i) { ctx.moveTo(0, 740); ctx.lineTo(W, 620); ctx.lineTo(W, H); ctx.lineTo(0, H); } else { ctx.moveTo(0, 0); ctx.lineTo(W, 0); ctx.lineTo(W, 620); ctx.lineTo(0, 740); } } else { const m = W / 2; if (i) { ctx.moveTo(m + 60, 0); ctx.lineTo(W, 0); ctx.lineTo(W, H); ctx.lineTo(m - 60, H); } else { ctx.moveTo(0, 0); ctx.lineTo(m + 60, 0); ctx.lineTo(m - 60, H); ctx.lineTo(0, H); } } ctx.fillStyle = i ? c2 : c1; ctx.fill(); ctx.clip();
      const ox = P ? (i ? 790 : 285) : W * (i ? 0.75 : 0.25), oy = P ? (i ? 1010 : 380) : 470, lx = P ? (i ? 290 : 780) : ox - 250, ly = P ? (i ? 876 : 235) : 200; ctx.save(); ctx.translate(ox, oy); ctx.fillStyle = "rgba(255,255,255,.2)"; for (let j = 0; j < 12; j++) { const a = (j / 12) * TAU + t * (i ? -0.25 : 0.25); ctx.beginPath(); ctx.moveTo(0, 0); ctx.lineTo(Math.cos(a) * 1500, Math.sin(a) * 1500); ctx.lineTo(Math.cos(a + 0.26) * 1500, Math.sin(a + 0.26) * 1500); ctx.fill(); } ctx.restore();
      const s = on ? p : 0.0; if (!on) em(P ? X : ox, P ? (i ? 1000 : 370) : 470, 1, 0, () => escreve("?", 0, 0, 330, "rgba(255,255,255,.55)", { strokeWidth: 0 }));
      if (on) { kit.d3.mostrar(obj, ox, oy, (P ? 600 : 620) * Math.min(1.1, s), t, { ry: 0.45 * Math.sin(t * 1.8 + i), rx: 0.12, key: "voto" + i }); em(lx, ly, s * (P ? 1 : 0.8), -0.06 + 0.03 * Math.sin(t * 3 + i), () => escreve(i ? "B" : "A", 0, 0, 340, "#FFFFFF", { strokeWidth: 60 })); const L = [].concat(tit); em(P ? (i ? 330 : 745) : ox, P ? ly + 215 : 790, s * (P ? 1 : 0.8), 0, () => L.forEach((q, j) => escreve(q, 0, j * 78, 72, "#FFF6C8", { strokeWidth: 24, maxWidth: P ? 560 : 800 }))); } ctx.restore(); };
    metade(0, def.voto.a, pa, t >= T.a - 0.02); metade(1, def.voto.b, pb, t >= T.b - 0.02); ctx.strokeStyle = INK; ctx.lineWidth = 34; ctx.beginPath(); P ? (ctx.moveTo(-20, 742), ctx.lineTo(W + 20, 618)) : (ctx.moveTo(W / 2 + 60, -20), ctx.lineTo(W / 2 - 60, H + 20)); ctx.stroke(); ctx.lineWidth = 12; ctx.strokeStyle = "#FFF"; ctx.stroke();
    if (t < T.a) em(X, P ? 680 : 520, (P ? 1 : 0.8) * pop(t, T.voto), -0.06, () => { kit.bloco2(-430, -84, 860, 168, 60, canal.cores[1], 16); escreve(def.voto.frase || canal.fraseVoto, 0, 6, 92, "#FFF", { maxWidth: 780 }); }); else if (t > T.b - 0.1) em(P ? 555 : X, P ? 690 : 520, (P ? 1 : 0.7) * (0.55 + 0.45 * pop(t, T.b)), 0, () => kit.d3.mostrar(canal.mascoteObj, 0, -10, 300, t, { ry: 0.3 * Math.sin(t * 2) }));
    if (t > T.comenta) em(X, P ? 1286 : 80, (P ? 1 : 0.7) * pop(t, T.comenta) * (1 + 0.03 * Math.sin(t * 8)), 0, () => { kit.bloco2(-400, -62, 800, 124, 62, "#FFFFFF", 14); escreve(def.voto.pilula || "COMENTA A LETRA", 0, 5, 72, INK, { strokeWidth: 0, maxWidth: 720 }); });
  }

  const todas = [...cenas, voto]; if (todas.length !== CUTS.length + 1) throw new Error(`${cenas.length} cenas para ${CUTS.length} trechos`);
  st.start((t) => { ctx.lineJoin = "round"; const q = Math.floor(t * 15 + 1e-6) / 15; todas[CUTS.filter((c) => t >= c).length](q); CUTS.forEach((c, i) => { const p = (t - c + 0.24) / 0.48; if (p > 0 && p < 1) canal.corte(kit, p, i, t); }); legenda(t); });
}
