#!/usr/bin/env python3
"""Troca a narração de vídeos do canal pela voz do VoxCPM2 (grátis, Apache 2.0) e recalcula o tempo de cada palavra.

Uso: python canais/comum/voz_voxcpm.py assets/vozes/homem-calmo.wav videos/11-segunda-feira [outra pasta...]
Precisa de: pip install -r fabrica-de-shorts/requirements-voxcpm.txt faster-whisper num2words librosa scipy
Grava voz.mp3 e narracao.json na pasta do vídeo. Cada trecho é transcrito e comparado com o roteiro; se sair errado, é regravado.
"""
import difflib, json, re, subprocess, sys, tempfile, unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "fabrica-de-shorts"))
import numpy as np
from num2words import num2words
from scipy.signal import resample_poly
from fabrica import tts

TAXA = tts.TAXA
PAUSA_FRASE, PAUSA_PARAGRAFO, INICIO = 0.16, 0.38, 0.09


def numeros(s):
    s = re.sub(r"\b1º", "primeiro", s)
    return re.sub(r"\d+", lambda m: num2words(int(m.group()), lang="pt_BR"), s)


def norm(s, falado=False):
    s = numeros(s) if falado else s
    s = "".join(c for c in unicodedata.normalize("NFD", s.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]", "", s)


def trechos(texto):
    """Uma ou duas frases por vez, até uns 170 caracteres: mantém a entonação e deixa o tempo das palavras preciso."""
    for par in [p.strip() for p in texto.split("\n") if p.strip()]:
        frases, atual, saida = re.findall(r"[^.!?]+[.!?]+[\"”]?|[^.!?]+$", par), "", []
        for f in (f.strip() for f in frases):
            if atual and len(atual) + len(f) > 170:
                saida.append(atual); atual = f
            else:
                atual = (atual + " " + f).strip()
        if atual:
            saida.append(atual)
        for i, t in enumerate(saida):
            yield t, PAUSA_PARAGRAFO if i == len(saida) - 1 else PAUSA_FRASE


def dividir(palavras, textos):
    """Separa a lista de palavras do narracao.json atual entre os trechos."""
    grupos, i = [], 0
    for t in textos:
        alvo, acc, g = norm(t), "", []
        while i < len(palavras) and len(acc) < len(alvo):
            acc += norm(palavras[i]); g.append(palavras[i]); i += 1
        if acc != alvo:
            raise ValueError(f"o narracao.json não bate com o roteiro em: {t!r}")
        grupos.append(g)
    if i != len(palavras):
        raise ValueError("sobraram palavras no narracao.json")
    return grupos


def ouvir(modelo, a16):
    segs, _ = modelo.transcribe(a16, language="pt", word_timestamps=True, condition_on_previous_text=False)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def alinhar(palavras, ouvidas, dur):
    """Tempo de cada palavra: alinha letra a letra com o que foi ouvido e completa os buracos por interpolação."""
    alvo, dono = "", []
    for k, p in enumerate(palavras):
        n = norm(p, True); alvo += n; dono += [k] * len(n)
    letras, tempo = "", []
    for p, i, f in ouvidas:
        n = norm(p, True); letras += n
        tempo += [(i + (f - i) * j / len(n), i + (f - i) * (j + 1) / len(n)) for j in range(len(n))]
    xs, ini, fim = [], [], []
    for b in difflib.SequenceMatcher(None, alvo, letras, autojunk=False).get_matching_blocks():
        for j in range(b.size):
            xs.append(b.a + j); ini.append(tempo[b.b + j][0]); fim.append(tempo[b.b + j][1])
    if not xs:
        raise ValueError("nada reconhecido no áudio")
    pos = np.arange(len(alvo))
    ini = np.interp(pos, [-1] + xs + [len(alvo)], [0] + ini + [dur]); fim = np.interp(pos, [-1] + xs + [len(alvo)], [0] + fim + [dur])
    saida, ant = [], 0.0
    for k in range(len(palavras)):
        ids = [i for i, d in enumerate(dono) if d == k]
        a = max(ant, float(ini[ids[0]]) if ids else ant); b = max(a + 0.04, float(fim[ids[-1]]) if ids else a)
        saida.append((a, b)); ant = a + 0.01
    return [(a, min(b, saida[k + 1][0]) if k + 1 < len(saida) and saida[k + 1][0] > a else b) for k, (a, b) in enumerate(saida)]


def gravar(texto, ref, modelo):
    falado, melhor = numeros(texto), None
    ok = tts.cache_voxcpm(falado, ref).with_suffix(".ok")
    for tentativa in range(4):
        if tentativa or not ok.exists():
            tts.cache_voxcpm(falado, ref).unlink(missing_ok=True)
        a = tts.aparar(tts._voxcpm_fala(falado, ref, tentativa * 1000))
        o = ouvir(modelo, resample_poly(a, 2, 3).astype(np.float32))
        nota = difflib.SequenceMatcher(None, norm(texto, True), norm(" ".join(x[0] for x in o), True), autojunk=False).ratio()
        ritmo = len(falado) / (len(a) / TAXA)
        nota -= 0 if 8 <= ritmo <= 25 else 0.2
        if melhor is None or nota > melhor[0]:
            melhor = (nota, a, o)
        if ok.exists() or nota >= 0.94:
            break
    np.save(tts.cache_voxcpm(falado, ref), melhor[1]); ok.write_text(f"{melhor[0]:.2f}")
    return melhor


def fazer(pasta, ref, modelo):
    lista = list(trechos((pasta / "roteiro.txt").read_text(encoding="utf-8")))
    antigo = json.loads((pasta / "narracao.json").read_text(encoding="utf-8"))
    grupos = dividir([w["text"] for w in antigo["words"]], [t for t, _ in lista])
    partes, words, t0, notas = [np.zeros(int(INICIO * TAXA), np.float32)], [], INICIO, []
    for (texto, pausa), g in zip(lista, grupos):
        nota, a, ouvidas = gravar(texto, ref, modelo); notas.append(nota)
        if nota < 0.9:
            print(f"  ATENÇÃO {nota:.2f}: {texto!r} -> {' '.join(x[0] for x in ouvidas)!r}", flush=True)
        a = a * (0.18 / max(1e-4, float(np.sqrt(np.mean(a ** 2))))) * 0.6
        d = len(a) / TAXA
        words += [{"text": p, "start": round(t0 + i, 3), "end": round(t0 + f, 3)} for p, (i, f) in zip(g, alinhar(g, ouvidas, d))]
        partes += [a, np.zeros(int(pausa * TAXA), np.float32)]; t0 += d + int(pausa * TAXA) / TAXA
    sys.path.insert(0, str(RAIZ / "core" / "audio"))
    from tts_align import group_words_to_cues
    with tempfile.TemporaryDirectory() as tmp:
        tts.salvar_wav(np.concatenate(partes), Path(tmp) / "voz.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/voz.wav", "-ar", "48000", "-b:a", "128k", str(pasta / "voz.mp3")], check=True)
    (pasta / "narracao.json").write_text(json.dumps({"engine": "voxcpm2", "voice": Path(ref).stem, "duration": round(t0, 3),
                                                     "cues": group_words_to_cues(words), "words": words}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"voz ok: {pasta.name} {antigo['duration']:.0f}s -> {t0:.0f}s, nota mínima {min(notas):.2f}", flush=True)


if __name__ == "__main__":
    from faster_whisper import WhisperModel
    m = WhisperModel("small", compute_type="int8")
    for p in sys.argv[2:]:
        fazer(Path(p).resolve(), sys.argv[1], m)
