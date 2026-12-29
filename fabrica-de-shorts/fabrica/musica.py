"""Gerador de musica lo-fi / jazz chill por codigo (sem IA, sem samples de terceiros).

Tudo e sintetizado aqui: piano eletrico (FM), baixo, bateria, melodia, chiado de vinil.
Como a composicao e feita por regras escritas por voce (e nao por um modelo treinado em
musica alheia), a faixa e sua: pode usar comercialmente. Cada 'seed' gera uma faixa diferente.

Qualidade: boa para fundo de estudo/relaxar. Para faixas mais ricas, veja
docs/MUSICA.md (ACE-Step, open source, Apache 2.0, roda no seu PC com placa de video).
"""
from __future__ import annotations

import math
import random
import wave
from pathlib import Path

import numpy as np

try:
    from scipy.signal import butter, lfilter
except ImportError:  # fallback simples
    butter = lfilter = None

SR = 44100

NOTAS = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
ESCALA_MAIOR = [0, 2, 4, 5, 7, 9, 11]

# progressoes em graus (1 = tonica) e tipo de acorde
PROGRESSOES = [
    [(2, "m9"), (5, "7"), (1, "maj9"), (6, "m7")],
    [(1, "maj7"), (6, "m9"), (2, "m7"), (5, "9")],
    [(4, "maj7"), (3, "m7"), (2, "m9"), (1, "maj7")],
    [(6, "m9"), (2, "m7"), (5, "7"), (1, "maj9")],
    [(1, "maj9"), (4, "maj7"), (3, "m7"), (6, "m9")],
    [(2, "m7"), (5, "9"), (3, "m7"), (6, "m7")],
]
TIPOS = {"maj7": [0, 4, 7, 11], "maj9": [0, 4, 11, 14], "m7": [0, 3, 7, 10], "m9": [0, 3, 10, 14],
         "7": [0, 4, 10, 14], "9": [0, 4, 10, 14]}

CLIMAS = {
    # bpm, tons, brilho do filtro (Hz), swing, densidade da melodia
    "estudo":  {"bpm": (72, 84), "tons": ["C", "D", "F", "G", "A"], "corte": 3800, "swing": 0.58, "melodia": 0.55},
    "chuva":   {"bpm": (66, 76), "tons": ["D", "E", "A", "B"], "corte": 3000, "swing": 0.6, "melodia": 0.4},
    "jazz":    {"bpm": (84, 96), "tons": ["F", "A#", "D#", "C"], "corte": 5200, "swing": 0.63, "melodia": 0.7},
    "dormir":  {"bpm": (58, 66), "tons": ["C", "F", "G"], "corte": 2400, "swing": 0.55, "melodia": 0.3},
}


def hz(midi: float) -> float:
    return 440.0 * 2 ** ((midi - 69) / 12)


def _lp(x, corte):
    if butter is None:
        a = math.exp(-2 * math.pi * corte / SR)
        y = np.empty_like(x)
        acc = 0.0
        for i, v in enumerate(x):
            acc = (1 - a) * v + a * acc
            y[i] = acc
        return y
    b, a = butter(2, corte / (SR / 2), "low")
    return lfilter(b, a, x)


def _hp(x, corte):
    if butter is None:
        return x - _lp(x, corte)
    b, a = butter(2, corte / (SR / 2), "high")
    return lfilter(b, a, x)


def _bp(x, f1, f2):
    return _lp(_hp(x, f1), f2)


def _env(n, ataque=0.005, decaimento=1.0):
    t = np.arange(n) / SR
    e = np.exp(-t / max(decaimento, 1e-3))
    a = int(ataque * SR)
    if a > 0:
        e[:a] *= np.linspace(0, 1, a)
    return e


def piano_eletrico(f, dur, vel=0.5):
    """FM simples com cara de Rhodes: portadora f, moduladora f, indice decaindo + 'sino' no ataque."""
    n = int(dur * SR)
    t = np.arange(n) / SR
    indice = 1.6 * np.exp(-t * 5) + 0.25
    som = np.sin(2 * np.pi * f * t + indice * np.sin(2 * np.pi * f * t))
    sino = 0.18 * np.sin(2 * np.pi * f * 7.03 * t) * np.exp(-t * 28)
    return (som + sino) * _env(n, 0.004, 1.1) * vel


def baixo(f, dur, vel=0.6):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)
    return np.tanh(1.4 * s) * _env(n, 0.01, 0.55) * vel


def bumbo(vel=0.9):
    n = int(0.42 * SR)
    t = np.arange(n) / SR
    freq = 46 + 85 * np.exp(-t * 32)
    fase = 2 * np.pi * np.cumsum(freq) / SR
    return np.sin(fase) * np.exp(-t * 9) * vel


def caixa(rng, vel=0.5):
    n = int(0.25 * SR)
    t = np.arange(n) / SR
    ruido = _bp(rng.standard_normal(n), 900, 5000) * np.exp(-t * 22)
    corpo = 0.5 * np.sin(2 * np.pi * 185 * t) * np.exp(-t * 30)
    return (ruido * 0.9 + corpo) * vel


def chimbal(rng, vel=0.25, aberto=False):
    n = int((0.22 if aberto else 0.06) * SR)
    t = np.arange(n) / SR
    return _hp(rng.standard_normal(n), 7000) * np.exp(-t * (14 if aberto else 70)) * vel


def flauta(f, dur, vel=0.3):
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip(t * 2, 0, 1)
    fase = 2 * np.pi * f * np.cumsum(vib) / SR
    s = np.sin(fase) + 0.12 * np.sin(2 * fase)
    e = np.minimum(1, t / 0.06) * np.exp(-t / (dur * 0.9))
    return s * e * vel


def _somar(destino, sinal, inicio):
    i = int(inicio * SR)
    if i >= len(destino):
        return
    fim = min(len(destino), i + len(sinal))
    destino[i:fim] += sinal[: fim - i]


def gerar_faixa(seed: int, duracao: float = 120.0, clima: str = "estudo") -> tuple[np.ndarray, dict]:
    """Retorna (audio estereo float32 [n, 2], info)."""
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    c = CLIMAS.get(clima, CLIMAS["estudo"])
    bpm = rng.randint(*c["bpm"])
    tom = rng.choice(c["tons"])
    raiz = 48 + NOTAS[tom]               # C3
    prog = rng.choice(PROGRESSOES)
    batida = 60 / bpm
    compasso = 4 * batida
    n_comp = max(4, int(duracao / compasso))
    total = n_comp * compasso + 2.5
    n = int(total * SR)
    ep, bx, bt, md = (np.zeros(n) for _ in range(4))
    swing = c["swing"]

    padrao_bumbo = rng.choice([[0, 2.5], [0, 1.75, 2.5], [0, 2, 2.75], [0, 0.75, 2.5]])
    padrao_comp = rng.choice([[0], [0, 2.5], [0, 1.5], [0, 3.5]])
    for k in range(n_comp):
        t0 = k * compasso
        grau, tipo = prog[k % len(prog)]
        fund = raiz + ESCALA_MAIOR[grau - 1]
        intervalos = TIPOS[tipo]
        # piano: voicing no registro medio, notas 'dedilhadas'
        for b in padrao_comp:
            for j, iv in enumerate(intervalos):
                nota = fund + 12 + iv
                while nota > 74:
                    nota -= 12
                _somar(ep, piano_eletrico(hz(nota), compasso * 1.1, 0.16 + rng.uniform(-0.03, 0.03)),
                       t0 + b * batida + j * 0.018 + rng.uniform(0, 0.01))
        # baixo
        _somar(bx, baixo(hz(fund - 12), batida * 1.8), t0)
        _somar(bx, baixo(hz(fund - 12 + rng.choice([7, 12, 7])), batida * 1.2, 0.45), t0 + 2.5 * batida)
        # bateria (entra depois do compasso 2 para ter introducao)
        if k >= 2 and k < n_comp - 1:
            for b in padrao_bumbo:
                _somar(bt, bumbo(0.5 + rng.uniform(-0.06, 0.03)), t0 + b * batida)
            for b in (1, 3):
                _somar(bt, caixa(nrng, 0.42 + rng.uniform(-0.05, 0.05)), t0 + b * batida + rng.uniform(0, 0.012))
            for colc in range(8):
                desloc = (colc // 2) * batida + (0 if colc % 2 == 0 else swing * batida)
                _somar(bt, chimbal(nrng, 0.16 + 0.08 * (colc % 2 == 0) + rng.uniform(-0.03, 0.03),
                                   aberto=(colc == 7 and rng.random() < 0.2)), t0 + desloc)
        # melodia esparsa (pentatonica do tom)
        if k >= 4 and rng.random() < c["melodia"] and k < n_comp - 2:
            penta = [0, 2, 4, 7, 9]
            pos = 0.0
            while pos < 3.5:
                nota = raiz + 24 + rng.choice(penta) + rng.choice([0, 0, 12])
                dur = rng.choice([0.5, 1, 1, 1.5]) * batida
                if rng.random() < 0.75:
                    _somar(md, flauta(hz(nota), dur * 1.4, 0.13), t0 + pos * batida)
                pos += dur / batida
    # sidechain leve do piano no bumbo
    duck = np.ones(n)
    for k in range(2, n_comp - 1):
        for b in padrao_bumbo:
            i = int((k * compasso + b * batida) * SR)
            m = min(n - i, int(0.25 * SR))
            if m > 0:
                duck[i:i + m] *= 1 - 0.35 * np.exp(-np.arange(m) / (0.08 * SR))
    ep *= duck
    # vinil
    chiado = _bp(nrng.standard_normal(n), 1500, 9000) * 0.006
    estalos = np.zeros(n)
    idx = nrng.integers(0, n, int(total * 6))
    estalos[idx] = nrng.uniform(-0.25, 0.25, len(idx))
    estalos = _hp(estalos, 2000)
    # mixagem estereo
    esq = 1.7 * ep + 0.55 * bx + 1.1 * bt + 1.4 * md + chiado + estalos
    dir_ = 1.55 * ep + 0.55 * bx + 1.1 * bt + 1.5 * md + chiado + np.roll(estalos, 37)
    global _ultimo_rms
    _ultimo_rms = {k: float(np.sqrt(np.mean(v ** 2))) for k, v in (("piano", 1.7 * ep), ("baixo", 0.55 * bx), ("bateria", 0.75 * bt), ("melodia", 0.9 * md))}
    out = np.stack([_lp(esq, c["corte"]), _lp(dir_, c["corte"])], axis=1)
    out = np.tanh(out * 1.3)
    out /= max(1e-6, np.max(np.abs(out))) / 0.89
    fade = int(2.0 * SR)
    out[:fade] *= np.linspace(0, 1, fade)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    info = {"seed": seed, "bpm": bpm, "tom": tom, "clima": clima, "duracao": round(total, 1),
            "progressao": " - ".join(f"{g}{t}" for g, t in prog)}
    return out.astype(np.float32), info


def salvar_wav_estereo(a: np.ndarray, caminho: Path):
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(a, -1, 1) * 32767).astype("<i2").tobytes())


def juntar(faixas: list[np.ndarray], cruzamento: float = 3.0) -> tuple[np.ndarray, list[float]]:
    """Concatena com crossfade; devolve audio e o instante de inicio de cada faixa (s)."""
    cf = int(cruzamento * SR)
    out = faixas[0].copy()
    inicios = [0.0]
    for f in faixas[1:]:
        inicios.append((len(out) - cf) / SR)
        rampa = np.linspace(0, 1, cf)[:, None]
        mistura = out[-cf:] * (1 - rampa) + f[:cf] * rampa
        out = np.concatenate([out[:-cf], mistura, f[cf:]])
    return out, inicios


# ---------------------------------------------------------------- medieval / taverna
MODOS = {"dorico": [0, 2, 3, 5, 7, 9, 10], "eolio": [0, 2, 3, 5, 7, 8, 10], "mixolidio": [0, 2, 4, 5, 7, 9, 10]}
PROG_MEDIEVAL = [[1, 7, 1, 4], [1, 7, 6, 7], [1, 4, 1, 5], [1, 3, 7, 1], [1, 7, 4, 1]]


def alaude(f, dur, vel=0.4, brilho=0.5):
    """Corda dedilhada (Karplus-Strong via filtro de pente: rapido com lfilter)."""
    n = int(dur * SR)
    N = max(2, int(SR / f))
    rng = np.random.default_rng(int(f * 1000) % 2**31)
    x = np.zeros(n)
    exc = rng.uniform(-1, 1, N)
    exc = _lp(exc, 1500 + 5000 * brilho) if butter else exc
    x[:N] = exc
    g = 0.996
    if lfilter is not None:
        a = np.zeros(N + 2)
        a[0] = 1.0
        a[N] = -0.5 * g
        a[N + 1] = -0.5 * g
        y = lfilter([1.0], a, x)
    else:
        y = x.copy()
        for i in range(N + 1, n):
            y[i] += 0.5 * g * (y[i - N] + y[i - N - 1])
    y = y / (np.max(np.abs(y)) + 1e-9)
    return y * _env(n, 0.002, dur * 0.8) * vel


def drone(f, dur, vel=0.12):
    n = int(dur * SR)
    t = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * k * t) / k for k in range(1, 7))
    s = _lp(s, 1200)
    e = np.minimum(1, t / 1.5) * np.minimum(1, (dur - t) / 1.5).clip(0, 1)
    return s * e * vel


def tambor(rng, vel=0.5, grave=True):
    n = int(0.35 * SR)
    t = np.arange(n) / SR
    if grave:
        freq = 70 + 40 * np.exp(-t * 25)
        s = np.sin(2 * np.pi * np.cumsum(freq) / SR) * np.exp(-t * 11)
    else:
        s = _bp(rng.standard_normal(n), 1500, 6000) * np.exp(-t * 35) * 0.6
    return s * vel


def gerar_medieval(seed: int, duracao: float = 120.0) -> tuple[np.ndarray, dict]:
    rng = random.Random(seed)
    nrng = np.random.default_rng(seed)
    modo_nome = rng.choice(list(MODOS))
    modo = MODOS[modo_nome]
    tom = rng.choice(["D", "E", "A", "G"])
    raiz = 50 + NOTAS[tom] - (12 if NOTAS[tom] > 7 else 0)
    bpm = rng.randint(96, 116)                  # colcheias em 6/8: batida = seminima pontuada
    colcheia = 60 / bpm / 2
    compasso = 6 * colcheia
    prog = rng.choice(PROG_MEDIEVAL)
    n_comp = max(4, int(duracao / compasso))
    total = n_comp * compasso + 3
    n = int(total * SR)
    al, dr, tb, md = (np.zeros(n) for _ in range(4))
    padrao = rng.choice([[0, 2, 4, 2, 4, 2], [0, 4, 2, 4, 2, 4], [0, 2, 4, 6, 4, 2]])
    for k in range(n_comp):
        t0 = k * compasso
        grau = prog[k % len(prog)]
        fund = raiz + modo[(grau - 1) % 7]
        triade = [modo[(grau - 1 + i) % 7] + 12 * ((grau - 1 + i) // 7) for i in (0, 2, 4, 7)]
        for j, idx in enumerate(padrao):
            iv = triade[{0: 0, 2: 1, 4: 2, 6: 3}[idx]]
            nota = raiz + 12 + iv
            _somar(al, alaude(hz(nota), colcheia * 4, 0.3 + (0.08 if j in (0, 3) else 0), 0.45 + rng.uniform(-0.1, 0.1)),
                   t0 + j * colcheia + rng.uniform(0, 0.012))
        if k % 2 == 0:
            _somar(dr, drone(hz(fund - 12), compasso * 2.2), t0)
            _somar(dr, drone(hz(fund - 5), compasso * 2.2, 0.07), t0)
        if 1 <= k < n_comp - 1:
            _somar(tb, tambor(nrng, 0.45), t0)
            _somar(tb, tambor(nrng, 0.3), t0 + 3 * colcheia)
            if rng.random() < 0.6:
                _somar(tb, tambor(nrng, 0.18, False), t0 + 5 * colcheia)
        if k >= 4 and rng.random() < 0.6 and k < n_comp - 2:
            pos = 0
            while pos < 6:
                d = rng.choice([1, 2, 2, 3])
                grau_m = rng.choice(range(7))
                nota = raiz + 24 + modo[grau_m]
                if rng.random() < 0.8:
                    _somar(md, flauta(hz(nota), d * colcheia * 1.3, 0.1), t0 + pos * colcheia)
                pos += d
    esq = 1.2 * al + 1.0 * dr + 0.9 * tb + 1.2 * md
    dir_ = 1.0 * al + 1.0 * dr + 0.9 * tb + 1.4 * md
    out = np.stack([_lp(esq, 6000), _lp(dir_, 6000)], axis=1)
    out = np.tanh(out * 1.2)
    out /= max(1e-6, np.max(np.abs(out))) / 0.85
    fade = int(2.5 * SR)
    out[:fade] *= np.linspace(0, 1, fade)[:, None]
    out[-fade:] *= np.linspace(1, 0, fade)[:, None]
    return out.astype(np.float32), {"seed": seed, "bpm": bpm, "tom": tom, "modo": modo_nome, "clima": "medieval",
                                    "duracao": round(total, 1)}


def ambiente(duracao: float, tipo: str = "chuva+lareira", seed: int = 0) -> np.ndarray:
    """Som ambiente sintetizado: chuva e/ou lareira (estereo)."""
    nrng = np.random.default_rng(seed)
    n = int(duracao * SR)
    out = np.zeros((n, 2))
    if "chuva" in tipo:
        for ch in range(2):
            base = _bp(nrng.standard_normal(n), 400, 7000) * 0.05
            mod = 1 + 0.25 * np.sin(2 * np.pi * np.arange(n) / SR / 7.3 + ch)
            gotas = np.zeros(n)
            idx = nrng.integers(0, n, int(duracao * 40))
            gotas[idx] = nrng.uniform(-0.6, 0.6, len(idx))
            gotas = _bp(gotas, 2500, 9000) * 0.25
            out[:, ch] += base * mod + gotas
    if "lareira" in tipo:
        ronco = _lp(nrng.standard_normal(n), 180) * 0.12
        estalos = np.zeros(n)
        idx = nrng.integers(0, n, int(duracao * 9))
        estalos[idx] = nrng.uniform(-1, 1, len(idx))
        estalos = _bp(estalos, 1200, 6000) * 0.5
        out[:, 0] += ronco + estalos
        out[:, 1] += ronco + np.roll(estalos, 211)
    return out.astype(np.float32)
