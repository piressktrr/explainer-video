"""Efeitos sonoros sintetizados (24 kHz mono). Cada chamada com outra semente sai um pouco diferente,
para os videos nao repetirem o mesmo som (regra R4)."""
from __future__ import annotations

import math
import random

import numpy as np

TAXA = 24000


def _t(dur):
    return np.arange(int(TAXA * dur)) / TAXA


def _ruido_filtrado(n, rng, a_min=0.02, a_max=0.25):
    ruido = rng.standard_normal(n).astype(np.float32)
    out = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        a = a_min + (a_max - a_min) * math.sin(math.pi * i / n) ** 2
        acc += a * (ruido[i] - acc)
        out[i] = acc
    return out


def whoosh(seed):
    rng = np.random.default_rng(seed)
    dur = 0.22 + (seed % 7) * 0.02
    n = int(TAXA * dur)
    env = np.sin(np.linspace(0, math.pi, n)) ** 1.5
    return _ruido_filtrado(n, rng) * env * 0.55


def swoosh(seed):
    """whoosh que sobe de agudo."""
    rng = np.random.default_rng(seed)
    n = int(TAXA * 0.3)
    env = np.linspace(0, 1, n) ** 2 * np.exp(-np.linspace(0, 3, n))
    return _ruido_filtrado(n, rng, 0.05, 0.6) * env * 1.3


def pop(seed):
    t = _t(0.09)
    f0 = 800 + (seed % 5) * 60
    f = f0 * np.exp(-t * 25) + 180
    return (np.sin(2 * np.pi * np.cumsum(f) / TAXA) * np.exp(-t * 40) * 0.35).astype(np.float32)


def impacto(seed):
    t = _t(0.35)
    f = 50 + 70 * np.exp(-t * 30)
    corpo = np.sin(2 * np.pi * np.cumsum(f) / TAXA) * np.exp(-t * 10)
    rng = np.random.default_rng(seed)
    estalo = rng.standard_normal(len(t)) * np.exp(-t * 60) * 0.25
    return ((corpo + estalo) * 0.5).astype(np.float32)


def sino(seed):
    t = _t(0.7)
    base = [880, 1046, 1175, 1318][seed % 4]
    s = np.sin(2 * np.pi * base * t) + 0.4 * np.sin(2 * np.pi * base * 2.76 * t) * np.exp(-t * 6)
    return (s * np.exp(-t * 4.5) * 0.18).astype(np.float32)


def clique(seed):
    t = _t(0.05)
    f = 2200 + (seed % 3) * 300
    return (np.sin(2 * np.pi * f * t) * np.exp(-t * 120) * 0.3).astype(np.float32)


def boing(seed):
    t = _t(0.32)
    f = 220 + 140 * np.sin(2 * np.pi * 9 * t) * np.exp(-t * 6)
    return (np.sin(2 * np.pi * np.cumsum(f) / TAXA) * np.exp(-t * 7) * 0.25).astype(np.float32)


def subida(seed):
    """'riser' antes da virada da historia."""
    rng = np.random.default_rng(seed)
    t = _t(0.55)
    tom = np.sin(2 * np.pi * np.cumsum(300 + 900 * (t / t[-1]) ** 2) / TAXA) * 0.12
    n = len(t)
    ar = _ruido_filtrado(n, rng, 0.05, 0.5) * 0.4
    env = (t / t[-1]) ** 2
    return ((tom + ar) * env).astype(np.float32)


TIPOS = {"whoosh": whoosh, "swoosh": swoosh, "pop": pop, "impacto": impacto, "sino": sino, "clique": clique,
         "boing": boing, "subida": subida}


def gerar(nome: str, seed: int) -> np.ndarray:
    return TIPOS.get(nome, whoosh)(seed)
