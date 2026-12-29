"""Leitura de configuracao (TOML, so biblioteca padrao)."""
from __future__ import annotations

import os
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
FILA = RAIZ / "fila"
ESTADOS = ["ideias", "pendentes", "aprovados", "recusados", "publicados"]


def _ler(caminho: Path) -> dict:
    with open(caminho, "rb") as f:
        return tomllib.load(f)


def config() -> dict:
    """config/config.toml (seu, fora do git) ou config/config.exemplo.toml."""
    p = RAIZ / "config" / "config.toml"
    if not p.exists():
        p = RAIZ / "config" / "config.exemplo.toml"
    return _ler(p)


def canais() -> dict[str, dict]:
    return _ler(RAIZ / "config" / "canais.toml").get("canais", {})


def canal(cid: str) -> dict:
    c = canais()
    if cid not in c:
        raise KeyError(f"Canal '{cid}' nao existe em config/canais.toml. Canais: {', '.join(c)}")
    d = dict(c[cid])
    d["id"] = cid
    return d


def segredo(nome_env: str) -> str | None:
    """Chaves de API vem de variaveis de ambiente ou do arquivo .env (nunca do git)."""
    if os.environ.get(nome_env):
        return os.environ[nome_env]
    env = RAIZ / ".env"
    if env.exists():
        for linha in env.read_text(encoding="utf-8").splitlines():
            if "=" in linha and not linha.strip().startswith("#"):
                k, v = linha.split("=", 1)
                if k.strip() == nome_env:
                    return v.strip().strip('"').strip("'")
    return None
