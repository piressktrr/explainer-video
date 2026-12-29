"""Monta o video vertical (1080x1920, 30 fps) a partir de um roteiro.json.

Etapas: voz por cena -> trilha (voz + efeitos + musica opcional) -> legendas ASS
-> quadros desenhados no estilo Traco Forte -> ffmpeg (H.264 + AAC).
"""
from __future__ import annotations

import json
import math
import os
import random
import re
import zlib
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from . import legendas, musica, sementes, sfx, tts, visual
from .config import RAIZ, config

FPS = 30
PAUSA = 0.14          # silencio entre falas (s)
CAUDA = 0.6           # tempo extra no fim (s)
CENTRO_ARTE = (540, 960)
LADO_ARTE = 820
Y_TITULO = 330

# formato do video: "short" (vertical) ou "longo" (horizontal, YouTube)
LAYOUTS = {
    "short": {"w": 1080, "h": 1920, "arte": (540, 960), "lado": 820, "titulo": (540, 330), "larg_titulo": 960,
              "marca": (540, 92), "leg_tam": 96, "leg_margem": 520, "fps": 30},
    "longo": {"w": 1920, "h": 1080, "arte": (1390, 540), "lado": 760, "titulo": (640, 470), "larg_titulo": 1040,
              "marca": (1780, 46), "leg_tam": 60, "leg_margem": 56, "fps": 24},
}


# ---------------------------------------------------------------- audio
def _whoosh(dur=0.28, seed=0):
    rng = np.random.default_rng(seed)
    n = int(tts.TAXA * dur)
    ruido = rng.standard_normal(n).astype(np.float32)
    # filtro passa-baixa simples variando (efeito de "passada")
    out = np.zeros(n, dtype=np.float32)
    acc = 0.0
    for i in range(n):
        a = 0.02 + 0.25 * math.sin(math.pi * i / n) ** 2
        acc += a * (ruido[i] - acc)
        out[i] = acc
    env = np.sin(np.linspace(0, math.pi, n)) ** 1.5
    return (out * env * 0.5).astype(np.float32)


def _pop(dur=0.09):
    n = int(tts.TAXA * dur)
    t = np.arange(n) / tts.TAXA
    f = 900 * np.exp(-t * 25) + 180
    s = np.sin(2 * math.pi * np.cumsum(f) / tts.TAXA) * np.exp(-t * 40)
    return (s * 0.35).astype(np.float32)


def _musica(caminho: Path, dur: float, volume_db: float) -> np.ndarray:
    bruto = subprocess.run(["ffmpeg", "-v", "error", "-stream_loop", "-1", "-i", str(caminho), "-t", f"{dur:.3f}",
                            "-f", "f32le", "-ac", "1", "-ar", str(tts.TAXA), "-"], check=True, capture_output=True).stdout
    m = np.frombuffer(bruto, dtype=np.float32).copy()
    m *= 10 ** (volume_db / 20)
    fade = int(tts.TAXA * 1.0)
    if len(m) > 2 * fade:
        m[-fade:] *= np.linspace(1, 0, fade)
    return m


def _cenas_de_virada(roteiro: dict) -> set[int]:
    """Indices das cenas com a virada da narrativa (campo arco.virada_cena ou palavras como 'mas', 'so que')."""
    arco = roteiro.get("arco") or {}
    if isinstance(arco.get("virada_cena"), int):
        return {arco["virada_cena"] - 1}
    out = set()
    for i, c in enumerate(roteiro.get("cenas", [])):
        f = c.get("fala", "").lower()
        if i and re.search(r"^(mas|só que|so que|e tem mais|aí|but|pero|y además|now, here)", f.strip()) or "mas tem um detalhe" in f:
            out.add(i)
    return out


def montar_audio(roteiro: dict, canal: dict, pasta: Path):
    motor = canal.get("tts_motor", config().get("voz", {}).get("motor", "kokoro"))
    voz = canal.get("voz_elevenlabs") if motor == "elevenlabs" else canal.get("voz")
    if motor == "chatterbox":   # referencia de voz e quanto a fala sai animada (0.25 calma, 0.5 normal, 0.8 animada)
        voz = f"{canal.get('voz_referencia', '')}|{float(canal.get('chatterbox_exagero', 0.5))}"
    if motor == "voxcpm":
        voz = canal.get("voz_referencia")
    vel = float(canal.get("velocidade", 1.05))
    idioma = roteiro.get("idioma", canal.get("idioma", "pt-br"))
    partes, falas = [], []
    t = 0.0
    pausa_s = float(canal.get("pausa", 0.5 if canal.get("ritmo") == "calmo" else PAUSA))
    pausa = np.zeros(int(pausa_s * tts.TAXA), dtype=np.float32)
    for c in roteiro["cenas"]:
        a = tts.aparar(tts.sintetizar(c["fala"], idioma, motor, voz, vel, pasta, voz_reserva=canal.get("voz")))
        d = len(a) / tts.TAXA
        falas.append((c["fala"], t, d))
        partes += [a, pausa]
        t += d + pausa_s
    voz_total = np.concatenate(partes + [np.zeros(int(CAUDA * tts.TAXA), dtype=np.float32)])
    # normaliza a voz em pico -1 dBFS
    pico = float(np.max(np.abs(voz_total))) or 1.0
    voz_total = voz_total * (0.89 / pico)
    mix = voz_total.copy()
    n_total = len(mix)
    calmo = canal.get("ritmo") == "calmo"
    seed_video = zlib.crc32(roteiro.get("id", "x").encode()) % 100000
    rng = random.Random(seed_video)
    tipos_usados = set()
    # R4: efeitos sonoros variados por cena (o calmo usa so sinos suaves)
    if canal.get("efeitos", True) or calmo:
        viradas = _cenas_de_virada(roteiro)
        for i, (_, ini, _) in enumerate(falas):
            if calmo:
                nome = "swoosh" if i == 0 else ("sino" if i in viradas or i == len(falas) - 1 else None)
            elif i == 0:
                nome = rng.choice(["pop", "impacto"])
            elif i in viradas:
                nome = "subida"
            elif i == len(falas) - 1:
                nome = "sino"
            else:
                nome = rng.choice(["whoosh", "whoosh", "swoosh", "clique", "boing"])
            if not nome:
                continue
            fx = sfx.gerar(nome, seed_video * 10 + i)
            tipos_usados.add(nome)
            k = int(max(0, ini - (0.55 if nome == "subida" else 0.08)) * tts.TAXA)
            mix[k:k + len(fx)] += fx[: n_total - k] * ((0.2 if nome == "swoosh" else 0.35) if calmo else 0.6)
    # R4: trilha de fundo propria (gerada por codigo, semente unica por video), abaixando sob a voz
    trilha_info = None
    mus = canal.get("musica")
    if mus and (RAIZ / "assets" / "musica" / mus).exists():
        m = _musica(RAIZ / "assets" / "musica" / mus, n_total / tts.TAXA, float(canal.get("musica_db", -24)))
        mix[: len(m)] += m[: n_total]
        trilha_info = {"arquivo": mus}
    elif canal.get("trilha", True):
        semente = sementes.reservar(f"trilha:{roteiro.get('id')}", seed_video)
        # R4: o clima da trilha tambem varia de video para video (fixe com trilha_clima no canal)
        opcoes = canal.get("trilha_climas") or (["dormir", "chuva"] if calmo else ["estudo", "jazz", "chuva"])
        clima = canal.get("trilha_clima") or random.Random(semente).choice(opcoes)
        if clima == "medieval":
            m, inf = musica.gerar_medieval(semente, n_total / tts.TAXA + 3)
        else:
            m, inf = musica.gerar_faixa(semente, n_total / tts.TAXA + 3, clima)
        mono = m.mean(axis=1)
        xs = np.linspace(0, len(mono) - 1, int(len(mono) * tts.TAXA / musica.SR))
        mono = np.interp(xs, np.arange(len(mono)), mono).astype(np.float32)[:n_total]
        env = np.convolve(np.abs(voz_total), np.ones(2400) / 2400, mode="same")
        duck = 1 - 0.55 * np.clip(env / (env.max() or 1) * 6, 0, 1)
        nivel = 10 ** (float(canal.get("trilha_db", -21)) / 20)
        mix[: len(mono)] += mono * duck[: len(mono)] * nivel
        trilha_info = {"semente": semente, "clima": clima, "bpm": inf.get("bpm"), "tom": inf.get("tom")}
    pico = float(np.max(np.abs(mix))) or 1.0
    if pico > 0.98:
        mix = mix * (0.95 / pico)
    (pasta / "audio_info.json").write_text(json.dumps({"trilha": trilha_info, "efeitos": len(tipos_usados),
                                                        "tipos_efeito": sorted(tipos_usados)}, ensure_ascii=False), encoding="utf-8")
    tts.salvar_wav(mix, pasta / "audio.wav")
    return falas, len(mix) / tts.TAXA


# ---------------------------------------------------------------- animacao
def _ease_back(x):
    c1 = 1.70158
    c3 = c1 + 1
    x = min(1.0, max(0.0, x))
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


def _cena_assets(cena: dict, i: int, pal: dict, base_seed: int, pasta: Path, lay: dict | None = None):
    lay = lay or LAYOUTS["short"]
    LADO_ARTE = lay["lado"]
    estilo_fundo = cena.get("fundo") or ["raios", "pontos", "listras", "liso"][i % 4]
    fundos = [visual.fundo(estilo_fundo, pal, base_seed + i * 10 + k, lay["w"], lay["h"], lay["arte"])
              for k in range(visual.BOIL_VARIANTES)]
    caminho = _achar_imagem(cena.get("imagem"), pasta)
    if caminho:
        fn = visual.moldura_imagem if cena.get("estilo_imagem", "tinta") == "moldura" else visual.estilizar_imagem
        artes = [fn(caminho, LADO_ARTE, base_seed + i * 10 + k, pal) for k in range(visual.BOIL_VARIANTES)]
    else:
        if cena.get("imagem"):
            print(f"  aviso: imagem '{cena['imagem']}' nao encontrada; usando icone '{cena.get('icone')}' (versao provisoria)")
        artes = [visual.desenhar_icone(cena.get("icone", "interrogacao"), pal, base_seed + i * 10 + k, LADO_ARTE)
                 for k in range(visual.BOIL_VARIANTES)]
    tit = visual.titulo(cena.get("texto_tela", ""), pal, base_seed + i, larg_max=lay["larg_titulo"])
    if lay["w"] > lay["h"]:  # longo: enfeites em volta da arte, a direita
        enf = [(sp, x * 0.55 + 1090, y * 0.5 + 60, fs) for sp, x, y, fs in visual.enfeites(pal, base_seed + i, n=int(cena.get("enfeites", 2)))]
    else:
        enf = visual.enfeites(pal, base_seed + i, n=int(cena.get("enfeites", 4)))
    if cena.get("preco"):
        selo = visual.selo_preco(str(cena["preco"]), pal, base_seed + i)
        for a in artes:
            a.paste(selo, (a.width - selo.width + 10, 10), selo)
    return fundos, artes, tit, enf


def _resolver_produto(c: dict, produtos: list) -> dict:
    """'produto:2' em imagem/preco aponta para roteiro['produtos'][1]."""
    for campo, chave in (("imagem", "foto"), ("preco", "preco")):
        v = str(c.get(campo, ""))
        if v.startswith("produto:"):
            try:
                c[campo] = produtos[int(v.split(":")[1]) - 1].get(chave, "")
            except (ValueError, IndexError):
                c[campo] = ""
    return c


def _achar_imagem(nome, pasta: Path):
    if not nome:
        return None
    for base in (pasta, RAIZ):
        c = Path(nome) if Path(nome).is_absolute() else base / nome
        if c.exists():
            return c
    return None


def _colar_centro(base: Image.Image, img: Image.Image, cx: float, cy: float):
    base.paste(img, (int(cx - img.width / 2), int(cy - img.height / 2)), img)


def renderizar(pasta: Path, verbose=True) -> Path:
    """pasta contem roteiro.json. Gera audio.wav, legendas.ass, legendas.srt, video.mp4, capa.png."""
    from .config import canal as ler_canal
    roteiro = json.loads((pasta / "roteiro.json").read_text(encoding="utf-8"))
    canal = ler_canal(roteiro["canal"])
    pal = visual.PALETAS.get(roteiro.get("paleta") or canal.get("paleta", "noite"), visual.PALETAS["noite"])
    base_seed = zlib.crc32(roteiro.get("id", "x").encode()) % 10_000
    lay = LAYOUTS.get(roteiro.get("formato") or canal.get("formato", "short"), LAYOUTS["short"])
    FPS = lay["fps"]
    calmo = canal.get("ritmo") == "calmo"

    if verbose:
        print(f"[1/4] voz ({len(roteiro['cenas'])} falas)...")
    falas, dur_total = montar_audio(roteiro, canal, pasta)

    if verbose:
        print("[2/4] legendas...")
    legendas.gerar_ass(falas, pasta / "legendas.ass", destaque=pal["a"], tamanho=lay["leg_tam"],
                       margem_baixo=lay["leg_margem"], resx=lay["w"], resy=lay["h"])
    legendas.gerar_srt(falas, pasta / "legendas.srt")

    if verbose:
        print("[3/4] desenhando cenas...")
    assets = []
    produtos = roteiro.get("produtos", [])
    for i, c in enumerate(roteiro["cenas"]):
        c = _resolver_produto(dict(c), produtos)
        ic = str(c.get("icone", ""))
        if ic.startswith("personagem") and canal.get("cor_mascote"):
            partes = (ic.split(":") + ["feliz", "", "frente"])[:4]
            partes[2] = canal["cor_mascote"]  # mascote com a mesma cor em todas as cenas
            c["icone"] = ":".join(partes)
        c_pal = visual.PALETAS.get(c.get("paleta"), pal)
        assets.append(_cena_assets(c, i, c_pal, base_seed, pasta, lay))
    marca = visual.marca(canal.get("marca", "")) if canal.get("marca") else None

    # inicio/fim de cada cena em quadros (a cena dura ate a proxima fala comecar)
    inicios = [int(round(a * FPS)) for _, a, _ in falas]
    n_total = int(math.ceil(dur_total * FPS))
    limites = inicios[1:] + [n_total]

    fontsdir = os.path.relpath(RAIZ / "assets" / "fonts", pasta).replace("\\", "/")
    filtro = ["-vf", f"ass=legendas.ass:fontsdir={fontsdir}"] if canal.get("legendas", True) else []
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{lay['w']}x{lay['h']}",
           "-r", str(FPS), "-i", "-", "-i", "audio.wav", *filtro,
           "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", "video.mp4"]
    if verbose:
        print(f"[4/4] codificando {n_total} quadros...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, cwd=str(pasta))
    rng = random.Random(base_seed)
    movimentos = ["pop", "desliza", "zoom", "pop", "gira"]
    try:
        cena = 0
        for f in range(n_total):
            while cena < len(limites) - 1 and f >= limites[cena]:
                cena += 1
            ini = inicios[cena] if cena < len(inicios) else 0
            local = f - ini
            boil = (f // (8 if calmo else 4)) % visual.BOIL_VARIANTES
            fundos, artes, tit, enf = assets[cena]
            quadro = fundos[boil].copy()

            mov = roteiro["cenas"][cena].get("movimento") or ("calmo" if calmo else movimentos[cena % len(movimentos)])
            k = _ease_back(local / 9)
            bob = math.sin(f / FPS * 2 * math.pi * (0.25 if calmo else 0.7)) * (6 if calmo else 10)
            escala, dx, ang = 1.0, 0.0, math.sin(f / FPS * 2.1) * 1.6
            if mov == "pop":
                escala = 0.55 + 0.45 * k
            elif mov == "desliza":
                dx = (1 - k) * 700
            elif mov == "zoom":
                escala = 0.9 + 0.1 * k + 0.0016 * local
            elif mov == "calmo":
                escala = 0.97 + 0.03 * min(1, local / FPS) + 0.00025 * local
            elif mov == "gira":
                escala = 0.6 + 0.4 * k
                ang += (1 - min(1, local / 9)) * -25
            for spr, ex, ey, fase in enf:
                ke = _ease_back((local - 2) / 10)
                if ke > 0.05:
                    tw = 0.75 + 0.25 * math.sin(f / FPS * 4 + fase)
                    lado_e = max(2, int(spr.width * ke * tw))
                    s2 = spr.resize((lado_e, lado_e), Image.BILINEAR)
                    _colar_centro(quadro, s2, ex + math.sin(f / FPS * 1.3 + fase) * 14, ey + math.cos(f / FPS * 1.1 + fase) * 14)
            arte = artes[boil]
            if abs(escala - 1) > 0.004 or abs(ang) > 0.05:
                lado = max(2, int(arte.width * escala))
                arte = arte.resize((lado, lado), Image.BILINEAR).rotate(ang, resample=Image.BICUBIC)
            _colar_centro(quadro, arte, lay["arte"][0] + dx, lay["arte"][1] + bob)

            kt = min(1.0, max(0.0, (local - 3) / (FPS * 0.8))) if calmo else _ease_back((local - 3) / 8)
            if kt > 0.01 and tit.width > 20:
                lt = tit
                if abs(kt - 1) > 0.004:
                    lt = tit.resize((max(2, int(tit.width * (0.4 + 0.6 * kt))), max(2, int(tit.height * (0.4 + 0.6 * kt)))), Image.BILINEAR)
                _colar_centro(quadro, lt, lay["titulo"][0], lay["titulo"][1] + math.sin(f / FPS * 3) * 4)
            if marca is not None:
                _colar_centro(quadro, marca, *lay["marca"])
            if calmo and local < FPS // 2 and cena > 0:  # transicao suave (fade do preto)
                quadro = Image.blend(quadro, Image.new("RGB", quadro.size, (0, 0, 0)), 0.6 * (1 - local / (FPS // 2)))
            elif not calmo and local < 3 and cena > 0:  # flash de transicao
                quadro = Image.blend(quadro, Image.new("RGB", quadro.size, (255, 255, 255)), 0.55 * (1 - local / 3))
            proc.stdin.write(quadro.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg falhou")
    finally:
        if proc.poll() is None:
            proc.kill()

    gerar_capa(roteiro, canal, pal, pasta, base_seed)
    if verbose:
        print(f"pronto: {pasta / 'video.mp4'} ({dur_total:.1f}s)")
    return pasta / "video.mp4"


LAYOUTS_CAPA = ["topo", "base", "diagonal", "zoom", "faixa"]


def _layout_capa(roteiro: dict, seed: int) -> str:
    """R1: escolhe um layout diferente dos 2 ultimos usados no mesmo canal."""
    escolhido = (roteiro.get("miniatura") or {}).get("layout")
    if escolhido in LAYOUTS_CAPA:
        return escolhido
    from . import fila
    recentes = []
    for _, p in fila.todos():
        try:
            o = json.loads((p / "roteiro.json").read_text(encoding="utf-8"))
        except Exception:
            continue
        if (o.get("canal") == roteiro.get("canal") and o.get("id", "") < roteiro.get("id", "")
                and (o.get("miniatura") or {}).get("layout")):
            recentes.append((o["id"], o["miniatura"]["layout"]))
    evitar = {l for _, l in sorted(recentes)[-2:]}
    opcoes = [l for l in LAYOUTS_CAPA if l not in evitar] or LAYOUTS_CAPA
    return random.Random(seed).choice(opcoes)


def gerar_capa(roteiro: dict, canal: dict, pal: dict, pasta: Path, seed: int = 0):
    """Capa vertical (Shorts/Reels/TikTok) e miniatura 16:9 (YouTube), com layout variado (regra R1)."""
    m = roteiro.get("miniatura", {})
    texto = m.get("texto") or roteiro["cenas"][0].get("texto_tela") or roteiro.get("titulo", "")
    icone = m.get("icone") or roteiro["cenas"][0].get("icone", "interrogacao")
    if str(icone).startswith("personagem") and canal.get("cor_mascote"):
        partes = (str(icone).split(":") + ["feliz", "", "frente"])[:4]
        partes[2] = canal["cor_mascote"]
        icone = ":".join(partes)
    rng = random.Random(seed)
    layout = _layout_capa(roteiro, seed)
    estilo = rng.choice(["raios", "pontos", "listras", "raios"])
    tinta = visual.hex2rgb(pal["tinta"])
    if layout == "topo":
        capa = visual.fundo(estilo, pal, seed)
        arte = visual.desenhar_icone(icone, pal, seed, 900)
        _colar_centro(capa, arte, 540, 1060)
        _colar_centro(capa, visual.titulo(texto, pal, seed, larg_max=1000), 540, 420)
    elif layout == "base":
        capa = visual.fundo(estilo, pal, seed, centro=(540, 760))
        arte = visual.desenhar_icone(icone, pal, seed, 940)
        _colar_centro(capa, arte, 540, 760)
        tit = visual.titulo(texto, pal, seed + 3, larg_max=1040)
        _colar_centro(capa, tit, 540, 1460)
    elif layout == "diagonal":
        capa = visual.fundo("liso", pal, seed)
        d = ImageDraw.Draw(capa)
        d.polygon([(0, 1250), (1080, 650), (1080, 1920), (0, 1920)], fill=visual.hex2rgb(pal["b"]))
        d.line([(0, 1250), (1080, 650)], fill=tinta, width=18)
        arte = visual.desenhar_icone(icone, pal, seed, 820).rotate(8, resample=Image.BICUBIC)
        _colar_centro(capa, arte, 430, 640)
        tit = visual.titulo(texto, pal, seed + 5, larg_max=900).rotate(6, resample=Image.BICUBIC, expand=True)
        _colar_centro(capa, tit, 600, 1450)
    elif layout == "zoom":
        capa = visual.fundo(estilo, pal, seed, centro=(540, 1500))
        arte = visual.desenhar_icone(icone, pal, seed, 1350)
        _colar_centro(capa, arte, 560, 1420)
        tit = visual.titulo(texto, pal, seed + 7, larg_max=1000)
        faixa = Image.new("RGBA", (1080, tit.height + 60), visual.hex2rgb(pal["tinta"]) + (235,))
        capa.paste(faixa, (0, 400 - faixa.height // 2), faixa)
        _colar_centro(capa, tit, 540, 400)
    else:  # faixa
        capa = visual.fundo(estilo, pal, seed, centro=(540, 640))
        arte = visual.desenhar_icone(icone, pal, seed, 860)
        _colar_centro(capa, arte, 540, 640)
        d = ImageDraw.Draw(capa)
        d.polygon([(0, 1180), (1080, 1120), (1080, 1560), (0, 1620)], fill=visual.hex2rgb(pal["a"]), outline=tinta, width=16)
        tit = visual.titulo(texto, {**pal, "a": pal["claro"], "claro": pal["claro"]}, seed + 9, larg_max=980)
        _colar_centro(capa, tit, 540, 1370)
    capa.save(pasta / "capa.png")
    # 16:9: arte de um lado, titulo do outro (lado alterna com o layout)
    lado_arte = 950 if layout in ("topo", "zoom", "faixa") else 330
    lado_tit = 1280 - lado_arte
    mini = Image.new("RGB", (1280, 720))
    fundo = visual.fundo(estilo, pal, seed + 1).resize((1280, 2276)).crop((0, 778, 1280, 1498))
    mini.paste(fundo)
    arte2 = visual.desenhar_icone(icone, pal, seed, 620)
    _colar_centro(mini, arte2, lado_arte, 380)
    tit2 = visual.titulo(texto, pal, seed, larg_max=760)
    if tit2.width > 700:
        r = 700 / tit2.width
        tit2 = tit2.resize((int(tit2.width * r), int(tit2.height * r)), Image.LANCZOS)
    _colar_centro(mini, tit2, lado_tit, 360)
    mini.save(pasta / "miniatura_16x9.png")
    # guarda o layout usado para o proximo video do canal escolher outro
    roteiro.setdefault("miniatura", {})["layout"] = layout
    roteiro_salvo = json.loads((pasta / "roteiro.json").read_text(encoding="utf-8"))
    roteiro_salvo.setdefault("miniatura", {})["layout"] = layout
    (pasta / "roteiro.json").write_text(json.dumps(roteiro_salvo, ensure_ascii=False, indent=2), encoding="utf-8")
