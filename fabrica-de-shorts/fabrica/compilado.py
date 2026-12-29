"""Compilado de musica (lo-fi / jazz chill) para YouTube: faixas geradas por codigo + cena em loop.

python -m fabrica compilado --canal lofi-br --faixas 20 --minutos 3 --clima chuva --nome "lofi para estudar na chuva"

Gera na fila: video.mp4 (1920x1080), audio da mistura, miniatura, lista de faixas com minutagem
(vai pronta na descricao do YouTube) e POSTAR.md.
"""
from __future__ import annotations

import json
import random
import subprocess
import zlib
from datetime import datetime
from pathlib import Path

from PIL import Image

from . import fila, loop_lofi, musica, sementes, visual
from .config import FILA, canal as ler_canal

PALAVRAS = {
    "pt-br": (["chuva", "café", "janela", "madrugada", "neon", "nuvem", "lua", "caderno", "vinil", "rua", "varanda", "sono",
               "garoa", "estrela", "livro", "ônibus", "luz", "tarde", "domingo", "silêncio"],
              ["fria", "lenta", "azul", "de domingo", "das três", "sem pressa", "na cidade", "quente", "distante", "de papel",
               "do quarto", "molhada", "de neon", "tranquila", "de verão"]),
    "en": (["rain", "coffee", "window", "midnight", "neon", "cloud", "moon", "notebook", "vinyl", "street", "balcony", "sleep",
            "drizzle", "stars", "pages", "bus", "lamp", "sunday", "quiet", "tea"],
           ["drops", "glow", "blue", "dreams", "at 3am", "slowly", "in the city", "warmth", "far away", "paper", "room",
            "wet", "lights", "calm", "summer"]),
}


def _nome_faixa(rng: random.Random, idioma: str) -> str:
    a, b = PALAVRAS["pt-br" if idioma.startswith("pt") else "en"]
    return f"{rng.choice(a)} {rng.choice(b)}".capitalize()


def _ts(seg: float) -> str:
    seg = int(seg)
    h, m, s = seg // 3600, seg % 3600 // 60, seg % 60
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def criar(canal_id: str, n_faixas: int, minutos: float, clima: str, nome: str, seed: int | None = None,
          ambiente: str = "") -> Path:
    c = ler_canal(canal_id)
    idioma = c.get("idioma", "pt-br")
    seed = seed if seed is not None else zlib.crc32(nome.encode()) % 100000
    rng = random.Random(seed)
    ident = f"{datetime.now():%Y-%m-%d}_{canal_id}_{fila.slug(nome)}"
    pasta = FILA / "pendentes" / ident
    pasta.mkdir(parents=True, exist_ok=True)

    print(f"[1/4] compondo {n_faixas} faixas ({clima})...")
    faixas, infos, nomes = [], [], set()
    for i in range(n_faixas):
        semente = sementes.reservar(f"compilado:{ident}:{i}", seed * 100 + i)   # R4: nenhuma faixa se repete
        if clima == "medieval":
            a, info = musica.gerar_medieval(semente, minutos * 60)
        else:
            a, info = musica.gerar_faixa(semente, minutos * 60, clima)
        nomet = _nome_faixa(rng, idioma)
        while nomet in nomes:
            nomet = _nome_faixa(rng, idioma)
        nomes.add(nomet)
        info["nome"] = nomet
        faixas.append(a)
        infos.append(info)
    mix, inicios = musica.juntar(faixas, 3.0)
    ambiente = ambiente or ("chuva+lareira" if clima == "medieval" else "")
    if ambiente:
        amb = musica.ambiente(len(mix) / musica.SR, ambiente, seed)
        mix = mix * 0.8 + amb[: len(mix)] * 0.55
        mix = mix / max(1e-6, float(abs(mix).max())) * 0.89
    musica.salvar_wav_estereo(mix, pasta / "audio.wav")
    dur = len(mix) / musica.SR

    print("[2/4] animando a cena em loop...")
    if clima == "medieval":
        loop_lofi.renderizar_loop_taverna(pasta / "loop.mp4", c.get("cor_mascote", "#5b4bff"), c.get("marca", ""), seed % 97)
    else:
        loop_lofi.renderizar_loop(pasta / "loop.mp4", clima if clima in loop_lofi.CENAS else "chuva",
                                  c.get("cor_mascote", "#5b4bff"), c.get("marca", ""), seed % 97)

    print(f"[3/4] montando o video ({dur / 60:.1f} min)...")
    # -t limita a duracao (com copia de video, o -shortest nao para o loop infinito)
    voltas = int(dur // loop_lofi.LOOP_S) + 2
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", str(voltas), "-i", "loop.mp4", "-i", "audio.wav",
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-t", f"{dur:.2f}",
                    "-movflags", "+faststart", "video.mp4"], check=True, cwd=str(pasta))

    print("[4/4] miniatura e textos...")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "1.2", "-i", "loop.mp4", "-frames:v", "1", "quadro.png"],
                   check=True, cwd=str(pasta))
    pal = visual.PALETAS["laranja"] if clima == "medieval" else visual.PALETAS[loop_lofi.CENAS.get(clima, loop_lofi.CENAS["chuva"])["paleta"]]
    mini = Image.open(pasta / "quadro.png").convert("RGB").resize((1280, 720), Image.LANCZOS)
    texto = c.get("texto_miniatura") or nome
    tit = visual.titulo(texto, pal, seed, larg_max=820)
    if tit.width > 760:
        r = 760 / tit.width
        tit = tit.resize((int(tit.width * r), int(tit.height * r)), Image.LANCZOS)
    mini.paste(tit, (1280 - tit.width - 20, 720 - tit.height - 10), tit)
    mini.save(pasta / "miniatura_16x9.png")
    (pasta / "quadro.png").unlink(missing_ok=True)

    lista = "\n".join(f"{_ts(t)} {inf['nome']}" for t, inf in zip(inicios, infos))
    if clima == "medieval":
        if idioma.startswith("pt"):
            titulo_yt = f"{nome} 🍺 música medieval, chuva e lareira ({round(dur / 60)} min)"
            desc = (f"{nome}. Música de taverna medieval original com chuva e lareira, para relaxar, ler, estudar ou jogar RPG.\n\n"
                    f"Faixas:\n{lista}\n\nMúsicas, sons e animação originais deste canal.")
            tags = ["música medieval", "taverna", "música de taverna", "chuva e lareira", "rpg", "ambiente medieval"]
        else:
            titulo_yt = f"{nome} 🍺 medieval tavern music, rain and fireplace ({round(dur / 60)} min)"
            desc = (f"{nome}. Original medieval tavern music with rain and a crackling fireplace, to relax, read, study or play D&D.\n\n"
                    f"Tracklist:\n{lista}\n\nAll music, sounds and animation are original to this channel.")
            tags = ["medieval music", "tavern music", "rain and fireplace", "dnd ambience", "fantasy music", "relaxing"]
    elif idioma.startswith("pt"):
        titulo_yt = f"{nome} 🌧️ lofi para estudar e relaxar ({round(dur / 60)} min)"
        desc = (f"{nome}. Música lo-fi original para estudar, trabalhar e relaxar.\n\nFaixas:\n{lista}\n\n"
                "Todas as músicas e a animação são originais deste canal.")
        tags = ["lofi", "lofi para estudar", "música para estudar", "lofi brasil", "música relaxante", "chill"]
    else:
        titulo_yt = f"{nome} 🌧️ lofi beats to study and relax ({round(dur / 60)} min)"
        desc = (f"{nome}. Original lofi music to study, work and relax.\n\nTracklist:\n{lista}\n\n"
                "All music and animation are original to this channel.")
        tags = ["lofi", "lofi beats", "study music", "chill beats", "relaxing music", "lofi hip hop"]
    roteiro = {
        "id": ident, "canal": canal_id, "idioma": idioma, "tipo": "compilado", "formato": "longo", "titulo": nome,
        "clima": clima, "ambiente": ambiente, "seed": seed, "sementes_unicas": True, "duracao_min": round(dur / 60, 1),
        "faixas": [{**inf, "inicio": _ts(t)} for t, inf in zip(inicios, infos)],
        "metadados": {"youtube": {"titulo": titulo_yt[:100], "descricao": desc, "tags": tags, "categoria": 10}},
    }
    (pasta / "roteiro.json").write_text(json.dumps(roteiro, ensure_ascii=False, indent=2), encoding="utf-8")
    fila.registrar(pasta, "criado")
    fila.registrar(pasta, "renderizado")
    fila.escrever_postar(pasta)
    print(f"pronto: {pasta / 'video.mp4'}")
    return pasta
