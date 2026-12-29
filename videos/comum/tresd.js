/**
 * Objetos 3D com a mesma cara do desenho: cor chapada em 3 tons, contorno grosso que treme e 12 quadros por segundo.
 * O resultado é desenhado dentro do canvas 2D, então mistura com personagens, legenda e transições.
 */
import * as THREE from "/node_modules/three/build/three.module.js";
import { mergeVertices } from "/node_modules/three/examples/jsm/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "/node_modules/three/examples/jsm/geometries/RoundedBoxGeometry.js";
import { WORLD_LANDMASSES } from "/core/runtime/primitives.js";
import { createRng, TAU } from "/core/runtime/motion.js";
export { THREE };
const INK = "#1B1418", PX = 1000;

/** traco multiplica a espessura de todos os contornos (1 = padrão do Por Trás da Data). */
export function criar3D(ctx, { traco = 1 } = {}) {
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(PX, PX, false); renderer.setClearColor(0, 0);
  const cam = new THREE.PerspectiveCamera(28, 1, 0.1, 60); cam.position.set(0, 0, 8.1);
  const key = new THREE.DirectionalLight(0xffffff, 2.6); key.position.set(-3, 4, 5);
  const amb = new THREE.AmbientLight(0xffffff, 1.35), uSeed = { value: 0 };
  const ramp = new THREE.DataTexture(new Uint8Array([120, 120, 120, 255, 200, 200, 200, 255, 255, 255, 255, 255]), 3, 1); ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.needsUpdate = true;
  const toon = (color, map) => new THREE.MeshToonMaterial({ color: map ? "#ffffff" : color, map: map || null, gradientMap: ramp });
  const contorno = (w0) => { const w = w0 * traco, m = new THREE.MeshBasicMaterial({ color: INK, side: THREE.BackSide });
    m.onBeforeCompile = (s) => { s.uniforms.uSeed = uSeed; s.vertexShader = "uniform float uSeed;\n" + s.vertexShader.replace("#include <begin_vertex>", `vec3 transformed = position + normal * ${w.toFixed(4)} * (1.0 + 0.32 * sin(dot(position, vec3(5.1, 7.3, 4.7)) + uSeed * 2.4));`); }; m.customProgramCacheKey = () => "ink" + w; return m; };
  /** Malha com contorno. Aceita cor ou textura de canvas. */
  function malha(geo, cor, o = {}) {
    const g = new THREE.Group(); g.add(new THREE.Mesh(geo, toon(cor, o.map)));
    if (o.w !== 0) { let h = geo.clone(); for (const k of Object.keys(h.attributes)) if (k !== "position") h.deleteAttribute(k); h = mergeVertices(h, 1e-3); h.computeVertexNormals(); g.add(new THREE.Mesh(h, contorno(o.w || 0.045))); }
    if (o.p) g.position.set(...o.p); if (o.r) g.rotation.set(...o.r); if (o.s) g.scale.setScalar(o.s); return g;
  }
  const grupo = (...f) => { const g = new THREE.Group(); f.flat(Infinity).forEach((x) => g.add(x)); return g; };
  function textura(w, h, fn) { const c = document.createElement("canvas"); c.width = w; c.height = h; fn(c.getContext("2d"), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; }
  const geo = { caixa: (w, h, d, r = 0.08) => new RoundedBoxGeometry(w, h, d, 3, r), esfera: (r) => new THREE.SphereGeometry(r, 40, 26), cil: (a, b, h, n = 28) => new THREE.CylinderGeometry(a, b, h, n), cone: (r, h, n = 28) => new THREE.ConeGeometry(r, h, n), anel: (r, q, arc = TAU) => new THREE.TorusGeometry(r, q, 14, 44, arc) };
  const cache = {}, obj = {
    globo() {
      const map = textura(2048, 1024, (g, w, h) => { g.fillStyle = "#4FA3C7"; g.fillRect(0, 0, w, h); g.lineJoin = "round"; for (const l of WORLD_LANDMASSES) { g.beginPath(); l.forEach(([a, b], i) => g[i ? "lineTo" : "moveTo"](((a + 180) / 360) * w, ((90 - b) / 180) * h)); g.closePath(); g.fillStyle = "#79B85A"; g.fill(); g.strokeStyle = INK; g.lineWidth = 11; g.stroke(); } g.fillStyle = "#F6F1E4"; g.fillRect(0, h - 95, w, 95); });
      return malha(geo.esfera(1.5), "", { map, w: 0.06 });
    },
    lua() {
      const map = textura(1024, 512, (g, w, h) => { g.fillStyle = "#F6E7B8"; g.fillRect(0, 0, w, h); const r = createRng(8); for (let i = 0; i < 26; i++) { g.beginPath(); g.ellipse(r() * w, h * (0.15 + 0.7 * r()), 14 + r() * 40, 12 + r() * 32, 0, 0, TAU); g.fillStyle = "#DEC98C"; g.fill(); g.lineWidth = 6; g.strokeStyle = "#A78F55"; g.stroke(); } });
      return malha(geo.esfera(1.5), "", { map, w: 0.06 });
    },
    sol() { const g = grupo(malha(geo.esfera(1), "#F6B93B", { w: 0.055 })); for (let i = 0; i < 12; i++) { const a = (i / 12) * TAU; g.add(malha(geo.cone(0.2, 0.55, 14), "#EE8A2B", { p: [Math.cos(a) * 1.42, Math.sin(a) * 1.42, 0], r: [0, 0, a - TAU / 4] })); } return g; },
    bambu() { const g = grupo(); for (let i = 0; i < 4; i++) { g.add(malha(geo.cil(0.3, 0.3, 0.8), i % 2 ? "#8CC152" : "#7DB045", { p: [0, -1.29 + i * 0.86, 0] }), malha(geo.anel(0.3, 0.07), "#5E8E32", { p: [0, -0.87 + i * 0.86, 0], r: [TAU / 4, 0, 0], w: 0.03 })); } for (const [y, k] of [[0.4, 1], [-0.5, -1]]) { const f = malha(geo.esfera(0.42), "#5FA83C", { p: [k * 0.72, y + 0.2, 0], r: [0, 0, k * 0.6] }); f.scale.set(1, 0.3, 0.16); g.add(f); } return g; },
    foguete() { const map = textura(512, 256, (g, w, h) => { g.fillStyle = "#D8402B"; g.fillRect(0, 0, w, h); g.fillStyle = "#F6E7C8"; for (let i = -4; i < 14; i++) { g.beginPath(); g.moveTo(i * 64, h); g.lineTo(i * 64 + 32, h); g.lineTo(i * 64 + 160, 0); g.lineTo(i * 64 + 128, 0); g.fill(); } }); return grupo(malha(geo.cil(0.42, 0.42, 1.5), "", { map, p: [0, 0.35, 0] }), malha(geo.cone(0.56, 0.75), "#F2B43C", { p: [0, 1.47, 0] }), malha(geo.cil(0.05, 0.05, 2), "#8E5835", { p: [0.36, -0.75, 0.1], w: 0.035 })); },
    bombinhas() { const g = grupo(malha(geo.cil(0.035, 0.035, 3.2), "#8E5835", { w: 0.025 })); for (let i = 0; i < 9; i++) for (const k of [-1, 1]) g.add(malha(geo.cil(0.13, 0.13, 0.52), i % 3 ? "#D8402B" : "#C2321F", { p: [k * 0.27, 1.15 - i * 0.3, i % 2 ? 0.12 : -0.05], r: [0, 0, k * 0.75], w: 0.035 })); g.add(malha(geo.caixa(0.62, 0.42, 0.42), "#F2B43C", { p: [0, 1.5, 0] })); return g; },
    lanterna() { const c = malha(geo.esfera(0.95), "#D8402B", { w: 0.055 }); c.scale.y = 0.8; const g = grupo(c, malha(geo.cil(0.42, 0.42, 0.22), "#F2B43C", { p: [0, 0.82, 0] }), malha(geo.cil(0.42, 0.42, 0.22), "#F2B43C", { p: [0, -0.82, 0] }), malha(geo.cil(0.03, 0.03, 0.6), "#F2B43C", { p: [0, 1.2, 0], w: 0.025 })); for (let i = -2; i <= 2; i++) g.add(malha(geo.cil(0.04, 0.03, 0.62), "#F2B43C", { p: [i * 0.13, -1.22, 0], w: 0.025 })); for (let i = 0; i < 4; i++) { const m = malha(geo.anel(0.965, 0.022), "#A92B1E", { w: 0 , r: [0, (i * TAU) / 8, 0] }); m.scale.y = 0.8; g.add(m); } return g; },
    uvas() { const g = grupo(), L = [[0, 0.75, 4], [0, 0.25, 5], [0, -0.25, 3], [0, -0.7, 1]]; const lin = [4, 4, 3, 1]; lin.forEach((n, j) => { for (let i = 0; i < n; i++) g.add(malha(geo.esfera(0.37), (i + j) % 2 ? "#9CCB4A" : "#86B93A", { p: [(i - (n - 1) / 2) * 0.62, 0.65 - j * 0.56, ((i + j) % 2) * 0.24] })); }); g.add(malha(geo.cil(0.06, 0.08, 0.7), "#8E5835", { p: [0, 1.25, 0], r: [0, 0, 0.2] })); const f = malha(geo.esfera(0.5), "#4E9A3F", { p: [0.55, 1.2, 0], r: [0, 0, -0.4] }); f.scale.set(1, 0.55, 0.16); g.add(f); return g; },
    uva() { return malha(geo.esfera(1), "#9CCB4A", { w: 0.09 }); },
    sino() { const pts = [[0.02, 1], [0.34, 0.98], [0.55, 0.72], [0.62, 0], [0.8, -0.55], [1.08, -0.86], [1.08, -1], [0.9, -1]].map(([a, b]) => new THREE.Vector2(a, b)).reverse(); return grupo(malha(new THREE.LatheGeometry(pts, 36), "#F2B43C", { w: 0.055 }), malha(geo.esfera(0.24), "#D98A1F", { p: [0, -1.12, 0] }), malha(geo.anel(0.22, 0.08), "#D98A1F", { p: [0, 1.18, 0] })); },
    ampulheta() { const f = [[0.02, 0], [0.16, 0.06], [0.7, 0.66], [0.72, 1.1]].map(([a, b]) => new THREE.Vector2(a, b)); const v = () => malha(new THREE.LatheGeometry(f, 28), "#CFE6E8"); const b = v(); b.rotation.x = Math.PI; return grupo(v(), b, malha(geo.cil(0.98, 0.98, 0.2), "#8E5835", { p: [0, 1.22, 0] }), malha(geo.cil(0.98, 0.98, 0.2), "#8E5835", { p: [0, -1.22, 0] }), [0, 1, 2].map((i) => malha(geo.cil(0.07, 0.07, 2.4), "#B9794A", { p: [Math.cos(i * 2.1 + 0.5) * 0.84, 0, Math.sin(i * 2.1 + 0.5) * 0.84] }))); },
    frasco() { return grupo(malha(geo.cone(0.95, 1.7), "#9BD3C7", { p: [0, -0.3, 0] }), malha(geo.cil(0.24, 0.24, 0.9), "#CFE6E8", { p: [0, 0.75, 0] }), malha(geo.cil(0.32, 0.32, 0.14), "#CFE6E8", { p: [0, 1.22, 0] })); },
    /** Folhinha em bloco: use bloco("JAN", "1", "2027"). */
    bloco(top, num, sub, cor = "#D8402B") { const map = textura(512, 600, (g, w, h) => { g.fillStyle = "#F6E7C8"; g.fillRect(0, 0, w, h); g.fillStyle = cor; g.fillRect(0, 0, w, 150); g.strokeStyle = INK; g.lineWidth = 12; g.beginPath(); g.moveTo(0, 150); g.lineTo(w, 150); g.stroke(); g.textAlign = "center"; g.textBaseline = "middle"; const T = (s, y, z, c) => { g.font = `400 ${z}px Slab`; const q = Math.min(1, 440 / g.measureText(s).width); g.font = `400 ${z * q}px Slab`; g.fillStyle = c; g.fillText(s, w / 2, y); }; T(top, 82, 96, "#F6E7C8"); T(num, sub ? 330 : 385, 270, INK); if (sub) T(sub, 520, 76, cor); });
      const face = new THREE.Mesh(new THREE.PlaneGeometry(1.88, 2.2), new THREE.MeshBasicMaterial({ map })); face.position.z = 0.256; return grupo(malha(geo.caixa(2, 2.32, 0.5, 0.09), "#E5CFA3", { w: 0.055 }), face, [-0.5, 0.5].map((x) => malha(geo.anel(0.17, 0.055), "#F2B43C", { p: [x, 1.18, 0.05], r: [0, TAU / 4, 0], w: 0.03 }))); },
    /** Bolo de dois andares; acesa = 1 deixa as velas com chama. */
    bolo(n = 5, acesa = 1) { const g = grupo(malha(geo.cil(1.65, 1.65, 0.14, 40), "#CFE6E8", { p: [0, -1.12, 0] }), malha(geo.cil(1.32, 1.32, 0.85, 40), "#F2A0A8", { p: [0, -0.64, 0] }), malha(geo.cil(0.92, 0.92, 0.72, 40), "#F6E7C8", { p: [0, 0.14, 0] })); for (let i = 0; i < 16; i++) { const a = (i / 16) * TAU; g.add(malha(geo.esfera(0.17), "#FFF8EA", { p: [Math.cos(a) * 1.27, -0.2, Math.sin(a) * 1.27], w: 0.03 })); if (i < 12) { const b = (i / 12) * TAU; g.add(malha(geo.esfera(0.14), i % 2 ? "#D8402B" : "#FFF8EA", { p: [Math.cos(b) * 0.88, 0.52, Math.sin(b) * 0.88], w: 0.03 })); } } for (let i = 0; i < n; i++) { const a = (i / Math.max(1, n - 1)) * TAU, r = i === n - 1 ? 0 : 0.55, x = Math.cos(a) * r, z = Math.sin(a) * r; g.add(malha(geo.cil(0.06, 0.06, 0.55), i % 2 ? "#5B8FC7" : "#5FC7B0", { p: [x, 0.76, z], w: 0.03 })); if (acesa) { const f = malha(geo.esfera(0.11), "#F6B93B", { p: [x, 1.19, z], w: 0.03 }); f.scale.y = 1.7; g.add(f); } } return g; },
    ovo(cor = "#D8402B", cor2 = "#F6E7C8") { const pts = []; for (let i = 0; i <= 22; i++) { const a = -Math.PI / 2 + (i / 22) * Math.PI, y = Math.sin(a); pts.push(new THREE.Vector2(Math.max(0.001, Math.cos(a) * (1.02 - 0.17 * y)), y * 1.36)); } const map = textura(1024, 512, (g, w, h) => { g.fillStyle = cor2; g.fillRect(0, 0, w, h); if (cor === cor2) return; g.lineJoin = "round"; for (const [y, c] of [[0.3, cor], [0.7, cor]]) { g.fillStyle = c; g.fillRect(0, h * y - 46, w, 92); g.strokeStyle = INK; g.lineWidth = 8; g.strokeRect(-20, h * y - 46, w + 40, 92); } g.strokeStyle = cor; g.lineWidth = 22; g.beginPath(); for (let i = 0; i <= 32; i++) g[i ? "lineTo" : "moveTo"]((i / 32) * w, h * (i % 2 ? 0.44 : 0.56)); g.stroke(); }); return malha(new THREE.LatheGeometry(pts, 40), "", { map, w: 0.055 }); },
    coelho(cor = "#F6F0E2") { const e = (r, c, p, s, o = {}) => { const m = malha(geo.esfera(r), c, { p, ...o }); if (s) m.scale.set(...s); return m; }; const g = grupo(e(0.8, cor, [0, -0.62, 0], [1, 1.05, 0.9]), e(0.45, "#FFFFFF", [0, -0.6, 0.5], [1, 1.25, 0.6], { w: 0.02 }), e(0.62, cor, [0, 0.45, 0.1]), [-1, 1].map((k) => grupo(e(0.24, cor, [k * 0.27, 1.35, 0], [0.75, 2.5, 0.5], { r: [0, 0, -k * 0.16] }), e(0.15, "#F2A0A8", [k * 0.27, 1.33, 0.12], [0.7, 2.5, 0.3], { r: [0, 0, -k * 0.16], w: 0 }), e(0.1, INK, [k * 0.23, 0.55, 0.66], [1, 1.35, 0.5], { w: 0 }), e(0.035, "#FFFFFF", [k * 0.23 + 0.03, 0.61, 0.72], null, { w: 0 }), e(0.1, "#F2A0A8", [k * 0.42, 0.32, 0.55], [1, 0.7, 0.4], { w: 0 }), e(0.27, cor, [k * 0.42, -1.38, 0.32], [0.9, 0.6, 1.5]), e(0.19, cor, [k * 0.62, -0.42, 0.5], [0.85, 1.5, 0.85], { r: [0, 0, -k * 0.5] }))), e(0.09, "#E8657A", [0, 0.36, 0.72], [1.2, 0.8, 0.8], { w: 0.02 }), malha(geo.caixa(0.17, 0.17, 0.05, 0.02), "#FFFFFF", { p: [0, 0.13, 0.7], w: 0.02 }), e(0.26, "#FFFFFF", [0, -0.9, -0.75])); g.scale.setScalar(0.86); g.position.y = -0.14; return grupo(g); },
    /** Cabra do zodíaco. */
    cabra() { const w = "#F6F0E2", d = "#8E5835"; return grupo(malha(geo.caixa(1.75, 1, 0.9, 0.4), w, { p: [-0.15, 0, 0] }), [[-0.75, 0.25], [-0.65, -0.25], [0.45, 0.25], [0.5, -0.25]].map(([x, z]) => grupo(malha(geo.cil(0.13, 0.11, 0.85), w, { p: [x, -0.8, z] }), malha(geo.cil(0.14, 0.15, 0.2), d, { p: [x, -1.24, z] }))), malha(geo.cil(0.26, 0.34, 0.8), w, { p: [0.75, 0.55, 0], r: [0, 0, -0.5] }), malha(geo.caixa(0.85, 0.55, 0.52, 0.22), w, { p: [1.15, 0.98, 0], r: [0, 0, -0.18] }), [-1, 1].map((k) => grupo(malha(geo.anel(0.4, 0.085, 2.1), d, { p: [0.75, 1.2, k * 0.17], r: [k * 0.2, 0, 0.9] }), malha(geo.esfera(0.075), INK, { p: [1.2, 1.12, k * 0.265], w: 0 }), malha(geo.esfera(0.11), "#8E5835", { p: [0.82, 1.02, k * 0.33] }))), malha(geo.cone(0.13, 0.42, 12), d, { p: [1.33, 0.56, 0], r: [Math.PI, 0, 0] }), malha(geo.esfera(0.2), w, { p: [-1.12, 0.35, 0] })); },
  };
  /**
   * Desenha um objeto no canvas 2D, centrado em (x, y) nas coordenadas atuais, com ~size de lado (objeto de raio 1,5 ocupa ~75%).
   * o: { rx, ry, rz, args, key, mexe(grupo) }
   */
  function mostrar(nome, x, y, size, t, o = {}) {
    if (size < 4) return; const key2 = o.key || nome + (o.args || []).join("|"), g = (cache[key2] ??= obj[nome](...(o.args || [])));
    const sc = new THREE.Scene(); const w = new THREE.Group(); w.add(g); w.rotation.set(o.rx || 0, o.ry || 0, o.rz || 0); if (o.mexe) o.mexe(g); sc.add(w, key, amb); uSeed.value = Math.floor(t * 8) % 5; renderer.render(sc, cam);
    ctx.drawImage(renderer.domElement, x - size / 2, y - size / 2, size, size);
  }
  return { mostrar, malha, grupo, geo, obj, toon, textura, contorno, uSeed };
}
