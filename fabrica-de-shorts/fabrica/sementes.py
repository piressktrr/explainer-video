"""Registro de sementes de musica ja usadas (memoria/sementes_usadas.json): garante que nenhuma trilha
se repete entre videos (regra R4). Uma semente gera sempre a mesma musica, entao basta nao reutilizar."""
from __future__ import annotations

import json

from .config import RAIZ

ARQ = RAIZ / "memoria" / "sementes_usadas.json"


def _ler() -> dict:
    if ARQ.exists():
        return json.loads(ARQ.read_text(encoding="utf-8"))
    return {}


def reservar(dono: str, preferida: int) -> int:
    """Devolve uma semente unica para 'dono' (ex.: 'trilha:ID'). Re-renders do mesmo video reutilizam a dele."""
    usadas = _ler()
    if dono in usadas:
        return usadas[dono]
    ocupadas = set(usadas.values())
    s = preferida
    while s in ocupadas:
        s += 7919
    usadas[dono] = s
    ARQ.write_text(json.dumps(usadas, ensure_ascii=False, indent=1, sort_keys=True), encoding="utf-8")
    return s
