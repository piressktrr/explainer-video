"""Fila de aprovacao: cada video e uma pasta que anda entre estados.

fila/ideias/      ideias soltas (ideias.md por canal)
fila/pendentes/   roteiro pronto (e video, se ja renderizado) esperando voce
fila/aprovados/   voce aprovou: pronto para postar
fila/recusados/   voce recusou (o motivo fica em status.json, para a IA aprender)
fila/publicados/  ja postado (links em status.json)

Cada pasta de video contem:
  roteiro.json        roteiro, cenas e textos de cada plataforma (fonte da verdade)
  status.json         historico: criado, renderizado, aprovado/recusado, publicado
  video.mp4, capa.png, miniatura_16x9.png, legendas.srt   (depois do render)
  POSTAR.md           textos prontos para copiar e colar em cada rede
  produtos/           fotos dos produtos (canais de achados)
"""
from __future__ import annotations

import json
import re
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from .config import ESTADOS, FILA, canais

CAMPOS_RAIZ_EXTRA = {"arco", "cena_realista_ia"}
CAMPOS_CENA = {"fala", "texto_tela", "icone", "fundo", "paleta", "imagem", "estilo_imagem", "preco", "movimento", "enfeites"}


def slug(txt: str, n=40) -> str:
    t = unicodedata.normalize("NFKD", txt).encode("ascii", "ignore").decode()
    t = re.sub(r"[^a-zA-Z0-9]+", "-", t).strip("-").lower()
    return t[:n].strip("-") or "video"


def agora() -> str:
    return datetime.now().isoformat(timespec="seconds")


def todos() -> list[tuple[str, Path]]:
    out = []
    for e in ESTADOS[1:]:
        d = FILA / e
        if d.exists():
            out += [(e, p) for p in sorted(d.iterdir()) if p.is_dir() and (p / "roteiro.json").exists()]
    return out


def achar(ident: str) -> tuple[str, Path]:
    cands = [(e, p) for e, p in todos() if p.name == ident or p.name.startswith(ident) or ident in p.name]
    if not cands:
        raise FileNotFoundError(f"Nenhum video com '{ident}' na fila")
    if len(cands) > 1 and not any(p.name == ident for _, p in cands):
        raise ValueError("Mais de um video combina: " + ", ".join(p.name for _, p in cands))
    return next(((e, p) for e, p in cands if p.name == ident), cands[0])


def ler_status(pasta: Path) -> dict:
    f = pasta / "status.json"
    return json.loads(f.read_text(encoding="utf-8")) if f.exists() else {"historico": []}


def registrar(pasta: Path, evento: str, **dados):
    st = ler_status(pasta)
    st["historico"].append({"quando": agora(), "evento": evento, **dados})
    st.update({k: v for k, v in dados.items() if k in ("motivo", "nota")})
    (pasta / "status.json").write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def validar(roteiro: dict) -> list[str]:
    """Retorna lista de problemas (vazia = ok)."""
    from .visual import ICONES, PALETAS
    erros = []
    if roteiro.get("tipo") == "compilado":
        return [f"falta o campo '{k}'" for k in ("id", "canal", "faixas", "metadados") if k not in roteiro]
    for k in ("id", "canal", "idioma", "titulo", "cenas"):
        if k not in roteiro:
            erros.append(f"falta o campo '{k}'")
    if roteiro.get("canal") and roteiro["canal"] not in canais():
        erros.append(f"canal '{roteiro['canal']}' nao existe em config/canais.toml")
    cenas = roteiro.get("cenas", [])
    c_info = canais().get(roteiro.get("canal"), {})
    longo = (roteiro.get("formato") or c_info.get("formato")) == "longo"
    max_cenas = 300 if longo else 14
    if not 3 <= len(cenas) <= max_cenas:
        erros.append(f"use de 3 a {max_cenas} cenas (tem {len(cenas)})")
    total_pal = 0
    for i, c in enumerate(cenas, 1):
        if not c.get("fala"):
            erros.append(f"cena {i}: falta 'fala'")
        total_pal += len(str(c.get("fala", "")).split())
        extra = set(c) - CAMPOS_CENA
        if extra:
            erros.append(f"cena {i}: campos desconhecidos {sorted(extra)}")
        if str(c.get("imagem", "")).startswith("produto:") or str(c.get("preco", "")).startswith("produto:"):
            try:
                roteiro.get("produtos", [])[int(str(c.get("imagem") or c.get("preco")).split(":")[1]) - 1]
            except (ValueError, IndexError):
                erros.append(f"cena {i}: aponta para um produto que nao existe em 'produtos'")
        ic = str(c.get("icone", "")).lower()
        if ic and not (ic in ICONES or ic.startswith("numero:") or ic.startswith("texto:") or ic.startswith("personagem")):
            erros.append(f"cena {i}: icone '{ic}' nao existe (veja python -m fabrica icones)")
        if c.get("paleta") and c["paleta"] not in PALETAS:
            erros.append(f"cena {i}: paleta '{c['paleta']}' nao existe")
        if len(str(c.get("texto_tela", ""))) > 28:
            erros.append(f"cena {i}: texto_tela muito longo (max 28 caracteres)")
    if total_pal > 190 and not longo:
        erros.append(f"roteiro longo demais para short: {total_pal} palavras (max ~190, ~60 s)")
    meta = roteiro.get("metadados", {})
    for plat in (("youtube",) if longo else ("youtube", "tiktok", "instagram")):
        if plat not in meta:
            erros.append(f"faltam metadados de '{plat}'")
    if "youtube" in meta and len(meta["youtube"].get("titulo", "")) > 100:
        erros.append("titulo do YouTube passa de 100 caracteres")
    return erros


def criar_item(roteiro: dict, estado: str = "pendentes", sobrescrever=False) -> Path:
    if not roteiro.get("id"):
        roteiro["id"] = f"{datetime.now():%Y-%m-%d}_{roteiro.get('canal', 'canal')}_{slug(roteiro.get('titulo', 'video'))}"
    pasta = FILA / estado / roteiro["id"]
    if pasta.exists() and not sobrescrever:
        raise FileExistsError(f"Ja existe: {pasta}")
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / "roteiro.json").write_text(json.dumps(roteiro, ensure_ascii=False, indent=2), encoding="utf-8")
    registrar(pasta, "criado")
    escrever_postar(pasta)
    return pasta


def mover(ident: str, destino: str, **dados) -> Path:
    if destino not in ESTADOS:
        raise ValueError(destino)
    _, pasta = achar(ident)
    nova = FILA / destino / pasta.name
    nova.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(pasta), str(nova))
    registrar(nova, destino, **dados)
    return nova


def escrever_postar(pasta: Path):
    """POSTAR.md: textos de cada plataforma prontos para copiar."""
    r = json.loads((pasta / "roteiro.json").read_text(encoding="utf-8"))
    m = r.get("metadados", {})
    yt, tk, ig, x, pin, fb = (m.get(k, {}) for k in ("youtube", "tiktok", "instagram", "x", "pinterest", "facebook"))
    tags = lambda l: " ".join(t if t.startswith("#") else "#" + t for t in (l or []))
    linhas = [f"# {r.get('titulo', '')}", "", f"Canal: `{r.get('canal')}` · idioma: `{r.get('idioma')}` · id: `{r.get('id')}`", ""]
    if r.get("tipo") == "compilado":
        linhas += ["Compilado de música: suba `video.mp4` no YouTube com `miniatura_16x9.png`.",
                   "As faixas e a animação foram geradas pelo código do projeto (originais).", ""]
    if r.get("produtos"):
        linhas += ["## Produtos (troque pelos seus links de afiliado antes de postar)", ""]
        for p in r["produtos"]:
            linhas.append(f"- **{p.get('nome', '?')}** · preço: {p.get('preco', 'R$ ?')} · link: {p.get('link', 'COLE_SEU_LINK')} · foto: `{p.get('foto', 'produtos/?.jpg')}`")
        linhas.append("")
    if yt:
        linhas += ["## YouTube Shorts", "", "**Título**", "", "```", yt.get("titulo", ""), "```", "", "**Descrição**", "", "```",
                   yt.get("descricao", "") + ("\n\n" + tags(yt.get("hashtags")) if yt.get("hashtags") else ""), "```", "",
                   "**Tags**: " + ", ".join(yt.get("tags", [])), ""]
    if tk:
        linhas += ["## TikTok", "", "```", tk.get("legenda", "") + "\n\n" + tags(tk.get("hashtags")), "```", ""]
    if ig:
        linhas += ["## Instagram Reels", "", "```", ig.get("legenda", "") + "\n\n" + tags(ig.get("hashtags")), "```", ""]
    if fb:
        linhas += ["## Facebook Reels", "", "```", fb.get("legenda", "") + ("\n\n" + tags(fb.get("hashtags")) if fb.get("hashtags") else ""), "```", ""]
    if pin:
        linhas += ["## Pinterest (pin com produto marcado)" if r.get("produtos") else "## Pinterest (pin de vídeo)", "", "**Título**", "", "```", pin.get("titulo", ""), "```", "",
                   "**Descrição**", "", "```", pin.get("descricao", ""), "```", ""]
    if x:
        linhas += ["## X", "", "```", x.get("texto", ""), "```", ""]
    realista = r.get("cena_realista_ia")
    aviso_r5 = ("- [ ] **TEM CENA REALISTA FEITA COM IA: marque 'Conteúdo alterado ou sintético' no YouTube Studio "
                "e o rótulo de IA no TikTok (regra R5, evita punição)**" if realista else
                "- [ ] Usou alguma cena realista de IA (foto ou vídeo que parece real)? Se sim, marque "
                "'Conteúdo alterado ou sintético' no YouTube Studio e o rótulo de IA no TikTok (regra R5)")
    linhas += ["## Antes de postar", "", "- [ ] Assisti o vídeo inteiro e os fatos/preços estão certos",
               "- [ ] Links de afiliado colocados (se for achadinho)",
               aviso_r5,
               "- [ ] Capa e estrutura do título diferentes dos últimos vídeos do canal (regra R1)",
               "- [ ] Depois de postar: `python -m fabrica publicado " + str(r.get("id")) + " --plataforma tiktok --url ...`", ""]
    if r.get("fontes"):
        linhas += ["## Fontes para checar os fatos", ""] + [f"- {f}" for f in r["fontes"]] + [""]
    (pasta / "POSTAR.md").write_text("\n".join(linhas), encoding="utf-8")
