"""Camada de IA independente de provedor.

Quase todo provedor hoje aceita o formato de chat da OpenAI
(POST {base_url}chat/completions): Gemini, Groq, OpenRouter, Ollama, OpenAI e
a propria Anthropic. Por isso um unico cliente serve para todos; trocar de IA
e trocar 'provedor' em config/config.toml.

Provedor 'manual': nenhuma chave, nenhuma API. O prompt vai para um arquivo,
voce cola em qualquer chat de IA e salva a resposta com
`python -m fabrica importar <arquivo>`.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from pathlib import Path

import requests

from .config import FILA, RAIZ, config, segredo

PASTA_PROMPTS = FILA / "_prompts"


class ModoManual(Exception):
    def __init__(self, arquivo: Path):
        super().__init__(str(arquivo))
        self.arquivo = arquivo


def carregar_prompt(nome: str, **vars) -> str:
    txt = (RAIZ / "prompts" / f"{nome}.md").read_text(encoding="utf-8")
    for k, v in vars.items():
        txt = txt.replace("{{" + k + "}}", str(v))
    return txt


def gerar(prompt: str, nome_tarefa: str = "tarefa", temperatura: float = 0.8) -> str:
    cfg = config().get("ia", {})
    prov = cfg.get("provedor", "manual")
    if prov == "manual":
        PASTA_PROMPTS.mkdir(parents=True, exist_ok=True)
        arq = PASTA_PROMPTS / f"{datetime.now():%Y%m%d-%H%M%S}_{nome_tarefa}.md"
        arq.write_text(prompt + "\n", encoding="utf-8")
        raise ModoManual(arq)
    p = cfg.get("provedores", {}).get(prov)
    if not p:
        raise ValueError(f"Provedor '{prov}' nao configurado em [ia.provedores.{prov}]")
    chave = segredo(p["chave_env"]) if p.get("chave_env") else "ollama"
    if not chave:
        raise ValueError(f"Defina {p['chave_env']} no arquivo .env")
    url = p["base_url"].rstrip("/") + "/chat/completions"
    corpo = {"model": p["modelo"], "temperature": temperatura,
             "messages": [{"role": "user", "content": prompt}]}
    cab = {"Authorization": f"Bearer {chave}", "Content-Type": "application/json"}
    if prov == "claude":
        cab["x-api-key"] = chave
        cab["anthropic-version"] = "2023-06-01"
    for tentativa in range(4):
        r = requests.post(url, json=corpo, headers=cab, timeout=180)
        if r.status_code == 429 and tentativa < 3:  # cota por minuto: espera e tenta de novo
            time.sleep(20 * (tentativa + 1))
            continue
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]
    raise RuntimeError("limite de requisicoes")


def extrair_json(texto: str):
    """Pega o primeiro bloco JSON da resposta (com ou sem ```json)."""
    m = re.search(r"```(?:json)?\s*(.*?)```", texto, re.S)
    bruto = m.group(1) if m else texto
    ini = min([i for i in (bruto.find("{"), bruto.find("[")) if i >= 0], default=-1)
    if ini < 0:
        raise ValueError("Nenhum JSON na resposta")
    fim = max(bruto.rfind("}"), bruto.rfind("]"))
    return json.loads(bruto[ini:fim + 1])
