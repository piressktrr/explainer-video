"""Regras fixas de criacao do Pedrao (24/12/2026), checadas por codigo.

R1 Varie bem as capas e estruturas de titulo
R2 Roteiro proprio com narrativa real
R3 Cenas novas sem reciclar blocos de videos antigos
R4 Troque trilhas e use efeitos sonoros
R5 Usou cena realista de IA? Marque no Studio para evitar punicao

Uso: python -m fabrica regras [ID|todos]
Cada problema vem com o codigo da regra. O render avisa; o comando 'novo' recusa R2 e R3 sem --forcar.
"""
from __future__ import annotations

import difflib
import json
import re
import unicodedata
from pathlib import Path

REGRAS = {
    "R1": "Varie bem as capas e estruturas de título",
    "R2": "Roteiro próprio com narrativa real",
    "R3": "Cenas novas sem reciclar blocos de vídeos antigos",
    "R4": "Troque trilhas e use efeitos sonoros",
    "R5": "Usou cena realista de IA? Marque no Studio para evitar punição",
}

ESTRUTURAS = {
    "numero": "começa com número (\"3 achados...\")",
    "pergunta": "pergunta (\"Sobrou dinheiro de Natal?\")",
    "por_que": "explicação (\"Por que o mel não estraga\")",
    "como": "como fazer (\"Como estudar um PDF...\")",
    "comparacao": "comparação ou contraste (\"Cleópatra x iPhone\", \"mais velhos que\")",
    "historia": "começo de história (\"O dia em que...\", \"O Tico tentou...\")",
    "afirmacao": "afirmação surpreendente (\"O polvo tem três corações\")",
}


def _norm(t: str) -> str:
    t = unicodedata.normalize("NFKD", t or "").encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]+", " ", t).strip()


def estrutura_titulo(titulo: str) -> str:
    t = _norm(titulo)
    bruto = (titulo or "").strip()
    if re.match(r"^\d", t):
        return "numero"
    if t.startswith(("por que", "porque", "why", "por que")):
        return "por_que"
    if t.startswith(("como ", "how ")):
        return "como"
    if re.search(r"\b(o dia em que|tentou|descobriu|parte \d|tried|the day)\b", t):
        return "historia"
    if " x " in f" {t} " or " vs " in f" {t} " or re.search(r"\bmais (velhos?|perto|antigos?)\b|\bthan\b|>", bruto.lower()):
        return "comparacao"
    if "?" in bruto:
        return "pergunta"
    return "afirmacao"


def _titulo(r: dict) -> str:
    return r.get("metadados", {}).get("youtube", {}).get("titulo") or r.get("titulo", "")


def _cenas_comuns(r: dict) -> list[str]:
    return [_norm(c.get("fala", "")) for c in r.get("cenas", [])]


def checar(r: dict, outros: list[dict]) -> list[tuple[str, str]]:
    """Retorna [(codigo_regra, problema)]. 'outros' = demais roteiros da fila/historico."""
    probs: list[tuple[str, str]] = []
    mesmo_canal = [o for o in outros if o.get("canal") == r.get("canal") and o.get("id") != r.get("id")]
    compilado = r.get("tipo") == "compilado"

    # R1: estrutura de titulo e capa
    tit = _titulo(r)
    est = estrutura_titulo(tit)
    anteriores = sorted([o for o in mesmo_canal if o.get("id", "") < r.get("id", "")], key=lambda o: o.get("id", ""))[-3:]
    if len(anteriores) >= 2 and all(estrutura_titulo(_titulo(o)) == est for o in anteriores[-2:]):
        probs.append(("R1", f"título com a mesma estrutura ({ESTRUTURAS[est]}) dos 2 vídeos anteriores do canal"))
    duas = " ".join(_norm(tit).split()[:2])
    for o in mesmo_canal:
        if duas and " ".join(_norm(_titulo(o)).split()[:2]) == duas:
            probs.append(("R1", f"título começa igual a '{_titulo(o)}'"))
            break
    lay = (r.get("miniatura") or {}).get("layout")
    if lay and anteriores and (anteriores[-1].get("miniatura") or {}).get("layout") == lay:
        probs.append(("R1", f"capa com o mesmo layout ('{lay}') do vídeo anterior do canal"))

    if not compilado:
        # R2: narrativa
        cenas = r.get("cenas", [])
        arco = r.get("arco") or {}
        if not all(arco.get(k) for k in ("gancho", "virada", "fecho")):
            probs.append(("R2", "falta o campo 'arco' com gancho, virada e fecho (a narrativa do vídeo)"))
        if r.get("produtos") and len(cenas) <= len(r["produtos"]) + 2:
            probs.append(("R2", "é só lista de produtos (gancho + itens + chamada), sem história ou contexto entre eles"))
        # R3: blocos reciclados
        minhas = _cenas_comuns(r)
        pares = {(_norm(c.get("texto_tela", "")), str(c.get("icone", "")).split(":")[0]) for c in cenas}
        for o in outros:
            if o.get("id") == r.get("id"):
                continue
            for i, f in enumerate(minhas):
                for g in _cenas_comuns(o):
                    if f and g and difflib.SequenceMatcher(None, f, g).ratio() > 0.8:
                        probs.append(("R3", f"cena {i + 1} repete uma fala de {o.get('id')}"))
                        break
            iguais = pares & {(_norm(c.get("texto_tela", "")), str(c.get("icone", "")).split(":")[0]) for c in o.get("cenas", [])}
            iguais = {p for p in iguais if p[0]}
            if iguais:
                probs.append(("R3", f"mesmo bloco (texto + desenho) de {o.get('id')}: {', '.join(t for t, _ in sorted(iguais))}"))
        # R4: trilha e efeitos
        audio = r.get("_audio") or {}
        if not audio.get("trilha"):
            probs.append(("R4", "vídeo sem trilha de fundo (renderize de novo com a versão atual da fábrica)"))
        if audio.get("efeitos", 0) < 2:
            probs.append(("R4", "vídeo com menos de 2 tipos de efeito sonoro"))
    else:
        if not r.get("sementes_unicas", False):
            probs.append(("R4", "compilado feito antes do controle de trilhas repetidas"))

    # R5: cena realista de IA
    externas = [c for c in r.get("cenas", []) if c.get("imagem") and c.get("estilo_imagem") != "moldura"]
    if externas and "cena_realista_ia" not in r:
        probs.append(("R5", "usa imagem externa: declare 'cena_realista_ia': true ou false no roteiro"))
    return probs


def carregar_todos(fila_dir: Path) -> list[dict]:
    out = []
    for p in sorted(fila_dir.glob("*/*/roteiro.json")):
        try:
            r = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
        st = p.parent / "audio_info.json"
        if st.exists():
            r["_audio"] = json.loads(st.read_text(encoding="utf-8"))
        r["_pasta"] = str(p.parent)
        out.append(r)
    return out
