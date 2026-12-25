/**
 * Monta um vídeo do canal: narração, cenas, sons, legenda e tela final "próximo vídeo".
 * def.frases: { nome: "trecho da narração" } na ordem em que são ditos; def.cortes: nomes que trocam de cena.
 */
import { ExplainerStage } from "/core/runtime/stage.js";
import * as M from "/core/runtime/motion.js";
import { carregar, criarDesenho } from "./desenho.js";

export async function video(def, montar) {
  const { words, at, duration } = await carregar();
  const T = {}; for (const [k, f] of Object.entries(def.frases)) T[k] = at(f);
  T.fim = at("Segue") - 0.1;
  const cortes = [...def.cortes, "fim"], CUTS = cortes.map((k) => T[k] - 0.12);
  const ev = (t, sfx, gain) => ({ t: Math.max(0, t), sfx, gain });
  const st = new ExplainerStage({
    id: def.id, title: def.titulo, duration, fps: 30, bg: "#172447", bgm: def.bgm || "bento_warm", lang: "pt",
    events: [ev(0.02, "stamp", 0.6), ...CUTS.map((c) => ev(c - 0.2, "whoosh", 0.42)), ...(def.sons || []).map(([k, s, g = 0.55, d = 0]) => ev(T[k] + d, s, g)), ev(T.fim + 0.45, "chime", 0.6)],
  });
  const kit = criarDesenho(st, words, CUTS);
  const inicio = (k) => T[k] - 0.12;
  /** Frase grande dos primeiros segundos, que também serve de capa. */
  const gancho = (l1, l2, t, ate) => { if (t >= ate || !st.isPortrait) return; const o = { strokeColor: kit.C.ink, strokeWidth: 26, maxWidth: 930 }; kit.text(l1, kit.X, 215, 112, kit.C.cream, o); kit.text(l2, kit.X, 335, 128, kit.C.gold, o); };
  const d3 = def.tresd || def.mundo ? (await import("./tresd.js")).criar3D(kit.ctx) : null;
  const mundo = def.mundo ? (await import("./mundo.js")).criarMundo(st, kit, d3) : {};
  const cenas = await montar({ ...kit, ...M, T, st, inicio, gancho, d3, ...mundo });
  kit.rodar([...cenas, (t) => kit.fim(t, T.fim, ...def.proximo)]);
}
