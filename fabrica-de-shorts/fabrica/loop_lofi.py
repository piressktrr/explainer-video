"""Cena animada em loop para compilados de musica (1920x1080), no estilo Traco Forte.

Quarto a noite: janela com chuva e cidade, lua, luminaria, caneca soltando vapor,
plantinha, livros e o Tico de fone balancando a cabeca. Arte 100% original.
O loop dura LOOP_S segundos e emenda perfeito (a chuva, o vapor e o balanco fecham o ciclo),
entao um video de 1 hora so repete esse trecho (rapido de montar).
"""
from __future__ import annotations

import math
import random
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

from . import visual
from .visual import Pincel, arco, circulo, elipse, hex2rgb, retangulo

W, H = 1920, 1080
FPS = 24
LOOP_S = 4
SS = 2

CENAS = {
    # paleta e detalhes por clima
    "chuva":  {"paleta": "noite", "chuva": True, "lua": True, "parede": "#2a2f5e", "ceu": ("#0f1230", "#26306b")},
    "estudo": {"paleta": "roxo", "chuva": False, "lua": True, "parede": "#3b2a63", "ceu": ("#1a1240", "#4a2f8a")},
    "jazz":   {"paleta": "terror", "chuva": True, "lua": False, "parede": "#2b211c", "ceu": ("#120f0d", "#3a2a22")},
    "dormir": {"paleta": "noite", "chuva": False, "lua": True, "parede": "#1f2347", "ceu": ("#080a1c", "#1b2150")},
}


def _camada_estatica(cena: dict, pal: dict, seed: int) -> Image.Image:
    """Parede, janela (moldura), cidade, mesa, luminaria, livros, planta. Com line boil via seed."""
    big = Image.new("RGBA", (W * SS, H * SS), hex2rgb(cena["parede"]) + (255,))
    p = Pincel(big, pal, seed, escala=SS, traco=9, tremor=2.2, sombra=(10, 10))
    d = ImageDraw.Draw(big)
    # ceu da janela (gradiente)
    jx0, jy0, jx1, jy1 = 260, 110, 1060, 700
    c0, c1 = hex2rgb(cena["ceu"][0]), hex2rgb(cena["ceu"][1])
    for y in range(jy0 * SS, jy1 * SS):
        k = (y - jy0 * SS) / ((jy1 - jy0) * SS)
        d.line([(jx0 * SS, y), (jx1 * SS, y)], fill=tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)))
    rng = random.Random(seed // 10)
    if cena.get("lua"):
        p.forma(visual.meia_lua(880, 260, 70, 34, -22, 62), "a", sombra=False, meio_tom=False, traco=7)
    # cidade
    x = jx0
    while x < jx1:
        larg = rng.randint(70, 140)
        alt = rng.randint(120, 330)
        p.forma(retangulo(x, jy1 - alt, min(x + larg, jx1), jy1), "#141833", sombra=False, meio_tom=False, traco=6)
        for wy in range(jy1 - alt + 25, jy1 - 20, 38):
            for wx in range(x + 14, min(x + larg, jx1) - 14, 30):
                if rng.random() < 0.35:
                    d.rectangle([wx * SS, wy * SS, (wx + 12) * SS, (wy + 18) * SS], fill=hex2rgb(pal["a"]))
        x += larg - 6
    tras = big.resize((W, H), Image.LANCZOS)
    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    p = Pincel(big, pal, seed + 1, escala=SS, traco=9, tremor=2.2, sombra=(10, 10))
    d = ImageDraw.Draw(big)
    # moldura da janela
    for ret in (retangulo(jx0 - 30, jy0 - 30, jx1 + 30, jy0), retangulo(jx0 - 30, jy1, jx1 + 30, jy1 + 40),
                retangulo(jx0 - 30, jy0 - 30, jx0, jy1 + 40), retangulo(jx1, jy0 - 30, jx1 + 30, jy1 + 40),
                retangulo((jx0 + jx1) / 2 - 12, jy0, (jx0 + jx1) / 2 + 12, jy1), retangulo(jx0, 390, jx1, 412)):
        p.forma(ret, "#8a5a3c", meio_tom=False)
    # cortina
    p.forma([(1080, 80), (1180, 80), (1150, 420), (1200, 760), (1090, 760)], "b", brilho=True)
    # quadro na parede
    p.forma(retangulo(1500, 150, 1760, 360, 8), "claro")
    p.forma(retangulo(1525, 175, 1735, 335, 4), "c", sombra=False)
    p.forma(visual.estrela_pts(1630, 255, 60, 26), "a", sombra=False, meio_tom=False, traco=6)
    # mesa
    p.forma([(0, 800), (1920, 800), (1920, 1080), (0, 1080)], "#7a4a2a", meio_tom=False, sombra=False)
    p.forma([(0, 780), (1920, 780), (1920, 830), (0, 830)], "#9c6644", sombra=False)
    # luminaria
    p.traco_linha([(1560, 790), (1600, 560), (1500, 470)], cor="#2b2d42", largura=18)
    p.forma([(1420, 520), (1560, 400), (1620, 470), (1480, 590)], "c", brilho=True)
    p.forma(elipse(1560, 790, 90, 22), "#2b2d42", sombra=False)
    # livros
    for i, (cor, alt) in enumerate((("b", 60), ("c", 48), ("a", 55))):
        y = 780 - sum(a for _, a in (("b", 60), ("c", 48), ("a", 55))[:i + 1])
        p.forma(retangulo(1150 + i * 8, y, 1380 - i * 10, y + alt, 6), cor)
    # planta
    p.forma([(250, 790), (270, 690), (390, 690), (410, 790)], "#c8915a")
    for ang, cor in ((-60, "#6ad15a"), (-90, "#4caf6a"), (-120, "#6ad15a"), (-75, "#4caf6a"), (-105, "#6ad15a")):
        a = math.radians(ang)
        p.forma(elipse(330 + math.cos(a) * 70, 690 + math.sin(a) * 70, 70, 26, rot=a), cor, sombra=False, traco=7)
    # veios da madeira da mesa
    for y in (880, 950, 1020):
        p.traco_linha([(0, y), (500, y + 6), (1100, y - 4), (1920, y + 5)], cor="#6a3f24", largura=6, contorno=False)
    return tras, big.resize((W, H), Image.LANCZOS)


def _tico_fone(pal, seed, cor):
    lado = 520
    big = Image.new("RGBA", (lado * SS, lado * SS), (0, 0, 0, 0))
    p = Pincel(big, pal, seed, escala=lado * SS / 1000)
    visual.personagem(p, "dormindo", cor)
    p.traco_linha(arco(500, 470, 290, 190, 350), cor="#2b2d42", largura=40)
    p.forma(retangulo(170, 420, 270, 580, 40), "b")
    p.forma(retangulo(730, 420, 830, 580, 40), "b")
    return big.resize((lado, lado), Image.LANCZOS)


def _caneca(pal, seed):
    lado = 200
    big = Image.new("RGBA", (lado * SS, lado * SS), (0, 0, 0, 0))
    p = Pincel(big, pal, seed, escala=lado * SS / 1000, traco=30, sombra=(40, 40))
    p.traco_linha(arco(720, 560, 120, -80, 80), cor="claro", largura=50)
    p.forma(retangulo(240, 330, 720, 900, 70), "claro", brilho=True)
    p.forma(retangulo(240, 330, 720, 410, 30), "#9c6644", sombra=False, meio_tom=False)
    return big.resize((lado, lado), Image.LANCZOS)


def renderizar_loop(destino: Path, clima: str = "chuva", cor_mascote: str = "#5b4bff", marca: str = "", seed: int = 3) -> Path:
    cena = CENAS.get(clima, CENAS["chuva"])
    pal = visual.PALETAS[cena["paleta"]]
    estat = [_camada_estatica(cena, pal, seed * 10 + k) for k in range(3)]
    ticos = [_tico_fone(pal, seed * 10 + k, cor_mascote) for k in range(3)]
    canecas = [_caneca(pal, seed * 10 + k) for k in range(3)]
    n = FPS * LOOP_S
    rng = random.Random(seed)
    gotas = [(rng.uniform(260, 1060), rng.uniform(0, 1), rng.uniform(0.9, 1.1)) for _ in range(140)]
    estrelas = [(rng.uniform(280, 1040), rng.uniform(130, 360), rng.uniform(0, 6.28)) for _ in range(18)]
    brilho = Image.new("L", (W, H), 0)
    ImageDraw.Draw(brilho).ellipse([1250, 420, 1900, 1000], fill=120)
    brilho = brilho.filter(ImageFilter.GaussianBlur(90))
    luz = Image.new("RGB", (W, H), hex2rgb("#ffd98a"))
    marca_img = visual.marca(marca) if marca else None
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-tune", "animation", "-pix_fmt", "yuv420p", str(destino)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        t = f / n                               # 0..1 no ciclo
        b = (f // 8) % 3
        tras, frente = estat[b]
        q = tras.convert("RGB")
        d = ImageDraw.Draw(q)
        if not cena.get("chuva"):
            for x, y, fase in estrelas:
                r = 2 + 1.5 * (1 + math.sin(2 * math.pi * t * 2 + fase))
                d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 250, 230))
        if cena.get("chuva"):
            for x, y0, v in gotas:
                y = 110 + ((y0 + t * 3 * round(v)) % 1) * 590       # 3 voltas por ciclo: emenda perfeita
                d.line([(x, y), (x - 6, y + 26)], fill=(170, 190, 255), width=3)
        q.paste(frente, (0, 0), frente)
        # luz quente da luminaria pulsando bem de leve
        k = 0.22 + 0.03 * math.sin(2 * math.pi * t)
        q = Image.composite(Image.blend(q, luz, k), q, brilho)
        # Tico balancando a cabeca (4 balancos por ciclo)
        bob = math.sin(2 * math.pi * t * 4) * 7
        ang = math.sin(2 * math.pi * t * 4) * 3
        tico = ticos[b].rotate(ang, resample=Image.BICUBIC)
        q.paste(tico, (int(700 - tico.width / 2), int(560 - tico.height / 2 + bob)), tico)
        # caneca + vapor
        cx, cy = 1000, 735
        q.paste(canecas[b], (cx - 100, cy - 100), canecas[b])
        d = ImageDraw.Draw(q)
        for i in range(3):
            fase = (t * 2 + i / 3) % 1
            pts = [(cx - 30 + i * 28 + 10 * math.sin(2 * math.pi * (fase + yy / 60)), cy - 70 - yy - fase * 30) for yy in range(0, 70, 6)]
            alfa = int(220 * (1 - fase))
            d.line(pts, fill=(255, 255, 255) if alfa > 110 else (210, 210, 220), width=6, joint="curve")
        if marca_img is not None:
            q.paste(marca_img, (W - marca_img.width - 30, 24), marca_img)
        proc.stdin.write(q.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falhou no loop")
    return destino


# ---------------------------------------------------------------- taverna medieval (chuva + lareira)
def _taverna_estatica(pal: dict, seed: int):
    big = Image.new("RGBA", (W * SS, H * SS), hex2rgb("#3a2a22") + (255,))
    p = Pincel(big, pal, seed, escala=SS, traco=8, tremor=2.0, sombra=(9, 9))
    d = ImageDraw.Draw(big)
    rng = random.Random(seed // 10)
    # parede de pedra
    for linha, y in enumerate(range(0, 820, 70)):
        x = -60 if linha % 2 else 0
        while x < W:
            larg = rng.randint(110, 170)
            tom = rng.choice(["#5b4a40", "#4f4038", "#655247", "#574639"])
            p.forma(retangulo(x + 4, y + 4, x + larg - 4, y + 66, 10), tom, sombra=False, meio_tom=False, traco=6)
            x += larg
    # janela com chuva (ceu)
    jx0, jy0, jx1, jy1 = 1300, 150, 1700, 560
    c0, c1 = hex2rgb("#0b0e22"), hex2rgb("#222a55")
    for y in range(jy0 * SS, jy1 * SS):
        k = (y - jy0 * SS) / ((jy1 - jy0) * SS)
        d.line([(jx0 * SS, y), (jx1 * SS, y)], fill=tuple(int(c0[i] + (c1[i] - c0[i]) * k) for i in range(3)))
    tras = big.resize((W, H), Image.LANCZOS)

    big = Image.new("RGBA", (W * SS, H * SS), (0, 0, 0, 0))
    p = Pincel(big, pal, seed + 1, escala=SS, traco=8, tremor=2.0, sombra=(9, 9))
    # moldura da janela em arco
    for ret in (retangulo(jx0 - 26, jy0 - 26, jx1 + 26, jy0), retangulo(jx0 - 26, jy1, jx1 + 26, jy1 + 34),
                retangulo(jx0 - 26, jy0 - 26, jx0, jy1 + 34), retangulo(jx1, jy0 - 26, jx1 + 26, jy1 + 34),
                retangulo((jx0 + jx1) / 2 - 10, jy0, (jx0 + jx1) / 2 + 10, jy1), retangulo(jx0, 345, jx1, 365)):
        p.forma(ret, "#6b4226", meio_tom=False)
    # vigas do teto
    p.forma(retangulo(0, 0, W, 60), "#4a2e1c", sombra=False)
    for x in (300, 960, 1620):
        p.forma(retangulo(x - 30, 0, x + 30, 90, 4), "#5a3820")
    # lareira
    p.forma(retangulo(140, 330, 760, 830, 14), "#7d6a5c")
    p.forma(retangulo(100, 300, 800, 360, 10), "#6b5a4d")
    p.forma([(240, 830), (240, 520), (300, 450), (600, 450), (660, 520), (660, 830)], "#1a1210", sombra=False, meio_tom=False)
    for x in (300, 400, 500, 600):
        p.forma(retangulo(x - 60, 760, x + 40, 800, 16), "#7a4a2a", sombra=False)
    # chao e mesa
    p.forma([(0, 820), (W, 820), (W, H), (0, H)], "#5a3820", sombra=False, meio_tom=False)
    for y in (880, 960, 1040):
        p.traco_linha([(0, y), (W, y + 4)], cor="#4a2e1c", largura=6, contorno=False)
    p.forma([(820, 760), (1560, 760), (1600, 800), (780, 800)], "#8a5a3c")
    p.forma(retangulo(860, 800, 900, 1000, 4), "#6b4226")
    p.forma(retangulo(1480, 800, 1520, 1000, 4), "#6b4226")
    # canecas e vela
    for x in (1360, 1440):
        p.forma(retangulo(x - 30, 680, x + 30, 760, 10), "#c8915a")
        p.traco_linha(arco(x + 34, 718, 22, -80, 80), cor="#c8915a", largura=10)
        p.forma(elipse(x, 682, 30, 10), "claro", sombra=False, meio_tom=False, traco=5)
    p.forma(retangulo(1180, 650, 1220, 760, 6), "claro")
    p.forma(elipse(1200, 760, 50, 12), "#8d99ae", sombra=False)
    # barril
    p.forma(retangulo(1700, 640, 1880, 830, 40), "#8a5a3c", brilho=True)
    for y in (680, 790):
        p.traco_linha([(1700, y), (1880, y)], cor="#2b2d42", largura=10, contorno=False)
    return tras, big.resize((W, H), Image.LANCZOS)


def _tico_bardo(pal, seed, cor):
    lado = 520
    big = Image.new("RGBA", (lado * SS, lado * SS), (0, 0, 0, 0))
    p = Pincel(big, pal, seed, escala=lado * SS / 1000)
    visual.personagem(p, "feliz", cor)
    # alaude
    p.traco_linha([(560, 640), (860, 380)], cor="#6b4226", largura=34)
    p.forma(elipse(470, 700, 150, 120, rot=-0.6), "#c8915a", brilho=True)
    p.forma(circulo(480, 690, 34), "#3a2a22", sombra=False, meio_tom=False, traco=6)
    return big.resize((lado, lado), Image.LANCZOS)


def _chama(d, cx, base, alt, larg, fase, cores):
    for k, cor in enumerate(cores):
        a = alt * (1 - 0.28 * k)
        l = larg * (1 - 0.3 * k)
        pts = []
        for i in range(21):
            t = i / 20
            w = l * math.sin(math.pi * t) ** 0.9
            pts.append((cx - w / 2 + 10 * math.sin(fase * 6.28 + t * 5), base - a * t * (1 + 0.08 * math.sin(fase * 6.28 * 2 + k))))
        pts_dir = [(cx + (cx - x), y) for x, y in reversed(pts)]
        d.polygon(pts + pts_dir, fill=cor, outline=(20, 12, 8), width=4 if k == 0 else 0)


def renderizar_loop_taverna(destino: Path, cor_mascote: str = "#5b4bff", marca: str = "", seed: int = 5) -> Path:
    pal = visual.PALETAS["terror"]
    pal = dict(pal, a="#ffcc2e", b="#d7263d", c="#38d6c4", claro="#fff6e0")
    estat = [_taverna_estatica(pal, seed * 10 + k) for k in range(3)]
    ticos = [_tico_bardo(pal, seed * 10 + k, cor_mascote) for k in range(3)]
    n = FPS * LOOP_S
    rng = random.Random(seed)
    gotas = [(rng.uniform(1300, 1700), rng.uniform(0, 1)) for _ in range(60)]
    brilho = Image.new("L", (W, H), 0)
    ImageDraw.Draw(brilho).ellipse([-100, 200, 1100, 1180], fill=150)
    brilho = brilho.filter(ImageFilter.GaussianBlur(120))
    luz = Image.new("RGB", (W, H), hex2rgb("#ff9a3c"))
    marca_img = visual.marca(marca) if marca else None
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-tune", "animation", "-pix_fmt", "yuv420p", str(destino)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(n):
        t = f / n
        b = (f // 8) % 3
        tras, frente = estat[b]
        q = tras.convert("RGB")
        d = ImageDraw.Draw(q)
        for x, y0 in gotas:
            y = 150 + ((y0 + t * 3) % 1) * 410
            d.line([(x, y), (x - 5, y + 22)], fill=(160, 180, 255), width=3)
        q.paste(frente, (0, 0), frente)
        d = ImageDraw.Draw(q)
        # fogo da lareira (fecha o ciclo: fases inteiras por loop)
        for i, cx in enumerate((340, 450, 560)):
            _chama(d, cx, 770, 230 + 30 * math.sin(2 * math.pi * (t * 4 + i * 0.3)), 150, t * 4 + i * 0.37,
                   [(230, 70, 40), (255, 150, 40), (255, 220, 90)])
        # vela
        _chama(d, 1200, 652, 42 + 6 * math.sin(2 * math.pi * t * 8), 26, t * 8, [(255, 150, 40), (255, 230, 120)])
        k = 0.2 + 0.05 * math.sin(2 * math.pi * t * 4) + 0.03 * math.sin(2 * math.pi * t * 12)
        q = Image.composite(Image.blend(q, luz, k), q, brilho)
        bob = math.sin(2 * math.pi * t * 4) * 6
        tico = ticos[b].rotate(math.sin(2 * math.pi * t * 4) * 2.5, resample=Image.BICUBIC)
        q.paste(tico, (int(1000 - tico.width / 2), int(560 - tico.height / 2 + bob)), tico)
        if marca_img is not None:
            q.paste(marca_img, (W - marca_img.width - 30, 70), marca_img)
        proc.stdin.write(q.tobytes())
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("ffmpeg falhou no loop da taverna")
    return destino
