"""Motor visual "Traco Forte".

Desenha cenas originais com contorno preto grosso, sombra dura deslocada,
sombreado em meio-tom (halftone), brilho branco e "line boil" (cada
desenho tem 3 variacoes levemente tremidas que se alternam, como animacao
feita a mao). Tudo e gerado por codigo, sem imagens de terceiros.

Coordenadas dos icones: caixa de 1000 x 1000 unidades, centro (500, 500).
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

RAIZ = Path(__file__).resolve().parent.parent
FONTE_TITULO = RAIZ / "assets" / "fonts" / "Inter-Black.otf"
FONTE_TEXTO = RAIZ / "assets" / "fonts" / "Inter-ExtraBold.otf"

W, H = 1080, 1920
ART = 900            # lado da arte do icone na tela (px)
SS = 2               # supersampling
BOIL_VARIANTES = 3

# ---------------------------------------------------------------- paletas
PALETAS: dict[str, dict[str, str]] = {
    # fundo1, fundo2, a, b, c, claro, tinta
    "noite":    {"fundo1": "#1d2147", "fundo2": "#262b5c", "a": "#ffcc2e", "b": "#ff5a5f", "c": "#38d6c4", "claro": "#fff6e0", "tinta": "#111111"},
    "laranja":  {"fundo1": "#ff8a2b", "fundo2": "#ff9d4a", "a": "#fff1b8", "b": "#2b59ff", "c": "#ff3d6e", "claro": "#ffffff", "tinta": "#141414"},
    "menta":    {"fundo1": "#2ec4a6", "fundo2": "#3fd4b5", "a": "#ffe14d", "b": "#ff6b4a", "c": "#5b4bff", "claro": "#ffffff", "tinta": "#121212"},
    "creme":    {"fundo1": "#f6e7c8", "fundo2": "#efdcb4", "a": "#ff5a36", "b": "#2d7dd2", "c": "#f2b705", "claro": "#ffffff", "tinta": "#151515"},
    "roxo":     {"fundo1": "#5a2ca0", "fundo2": "#6a3bb5", "a": "#ffd23f", "b": "#3bceac", "c": "#ee4266", "claro": "#fffaf0", "tinta": "#100d16"},
    "vermelho": {"fundo1": "#e63946", "fundo2": "#ef4f5c", "a": "#ffd166", "b": "#1d3557", "c": "#a8dadc", "claro": "#ffffff", "tinta": "#121212"},
    "terror":   {"fundo1": "#121417", "fundo2": "#1b1f24", "a": "#d7263d", "b": "#c5d86d", "c": "#8f8f8f", "claro": "#e8e3d3", "tinta": "#000000"},
    "dinheiro": {"fundo1": "#0f5132", "fundo2": "#146c43", "a": "#ffd43b", "b": "#ffffff", "c": "#63e6be", "claro": "#ffffff", "tinta": "#0b0b0b"},
}


def hex2rgb(h: str) -> tuple[int, int, int]:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore


def escurecer(cor, f=0.72):
    r, g, b = hex2rgb(cor) if isinstance(cor, str) else cor
    return (int(r * f), int(g * f), int(b * f))


# ------------------------------------------------------------ pincel
@dataclass
class Pincel:
    """Desenha formas no estilo Traco Forte numa camada RGBA."""
    img: Image.Image
    pal: dict
    seed: int
    escala: float                      # unidades -> pixels
    traco: float = 15.0                # espessura do contorno (unidades)
    tremor: float = 3.5                # amplitude do line boil (unidades)
    sombra: tuple = (22, 22)           # deslocamento da sombra dura
    rng: random.Random = field(init=False)

    def __post_init__(self):
        self.rng = random.Random(self.seed)
        self.d = ImageDraw.Draw(self.img)

    # --- utilitarios de coordenada
    def px(self, pts):
        s = self.escala
        return [(x * s, y * s) for x, y in pts]

    def tremer(self, pts, amp=None):
        a = self.tremor if amp is None else amp
        return [(x + self.rng.uniform(-a, a), y + self.rng.uniform(-a, a)) for x, y in pts]

    def cor(self, c):
        if c is None:
            return None
        if isinstance(c, tuple):
            return c
        return hex2rgb(self.pal.get(c, c)) if not c.startswith("#") else hex2rgb(c)

    # --- forma preenchida com contorno, sombra, meio-tom e brilho
    def forma(self, pts, cor="a", sombra=True, meio_tom=True, brilho=False, traco=None, fechar=True):
        pts = self.tremer(pts)
        w = (traco or self.traco) * self.escala
        tinta = self.cor("tinta")
        if sombra and self.sombra:
            sx, sy = self.sombra
            sp = self.px([(x + sx, y + sy) for x, y in pts])
            self.d.polygon(sp, fill=tinta + (150,))
        P = self.px(pts)
        corf = self.cor(cor)
        self.d.polygon(P, fill=corf)
        if meio_tom:
            self._meio_tom(pts, corf)
        if brilho:
            self._brilho(pts)
        if fechar:
            P = P + [P[0], P[1]]
        self.d.line(P, fill=tinta, width=max(1, int(w)), joint="curve")
        r = w / 2
        for x, y in (P[:1] if fechar else [P[0], P[-1]]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=tinta)

    def _bbox(self, pts):
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)

    def _meio_tom(self, pts, corf):
        """Sombreado em pontos no lado inferior direito da forma."""
        x0, y0, x1, y1 = self._bbox(pts)
        larg, alt = x1 - x0, y1 - y0
        if larg < 40 or alt < 40:
            return
        s = self.escala
        bx0, by0 = int(x0 * s) - 2, int(y0 * s) - 2
        bw, bh = int(larg * s) + 6, int(alt * s) + 6
        m_forma = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(m_forma).polygon([(x * s - bx0, y * s - by0) for x, y in pts], fill=255)
        desloc = 0.22
        m_luz = Image.new("L", (bw, bh), 0)
        ImageDraw.Draw(m_luz).polygon(
            [((x - larg * desloc) * s - bx0, (y - alt * desloc) * s - by0) for x, y in pts], fill=255)
        sombra = Image.composite(m_forma, Image.new("L", (bw, bh), 0), ImageOps.invert(m_luz))
        # padrao de pontos
        pontos = Image.new("L", (bw, bh), 0)
        pd = ImageDraw.Draw(pontos)
        passo = 15 * s
        raio = 4.2 * s
        y = 0.0
        linha = 0
        while y < bh:
            x = (passo / 2) if linha % 2 else 0.0
            while x < bw:
                pd.ellipse([x - raio, y - raio, x + raio, y + raio], fill=255)
                x += passo
            y += passo * 0.866
            linha += 1
        mask = Image.composite(pontos, Image.new("L", (bw, bh), 0), sombra)
        escuro = Image.new("RGBA", (bw, bh), escurecer(corf, 0.62) + (255,))
        self.img.paste(escuro, (bx0, by0), mask)

    def _brilho(self, pts):
        x0, y0, x1, y1 = self._bbox(pts)
        larg, alt = x1 - x0, y1 - y0
        cx, cy = x0 + larg * 0.36, y0 + alt * 0.36
        arco = [(cx + math.cos(t) * larg * 0.13, cy + math.sin(t) * alt * 0.13)
                for t in [math.radians(a) for a in range(190, 265, 12)]]
        self.traco_linha(arco, cor="claro", largura=self.traco * 0.9, contorno=False)

    # --- linha (com contorno opcional: tinta grossa por baixo + cor por cima)
    def traco_linha(self, pts, cor="tinta", largura=None, contorno=True):
        pts = self.tremer(pts, self.tremor * 0.7)
        P = self.px(pts)
        lw = (largura or self.traco) * self.escala
        tinta = self.cor("tinta")
        if contorno and cor != "tinta":
            self._linha(P, tinta, lw + self.traco * self.escala * 1.4)
        self._linha(P, self.cor(cor), lw)

    def _linha(self, P, cor, lw):
        self.d.line(P, fill=cor, width=max(1, int(lw)), joint="curve")
        r = lw / 2
        for x, y in (P[0], P[-1]):
            self.d.ellipse([x - r, y - r, x + r, y + r], fill=cor)

    # --- uniao de circulos (nuvem, copa de arvore...): contorno unico
    def bolhas(self, circulos, cor="claro", sombra=True):
        tinta = self.cor("tinta")
        w = self.traco
        circulos = [(x + self.rng.uniform(-3, 3), y + self.rng.uniform(-3, 3), r) for x, y, r in circulos]
        if sombra:
            sx, sy = self.sombra
            for x, y, r in circulos:
                self.d.polygon(self.px(circulo(x + sx, y + sy, r + w / 2)), fill=tinta + (150,))
        for x, y, r in circulos:
            self.d.polygon(self.px(self.tremer(circulo(x, y, r + w / 2))), fill=tinta)
        corf = self.cor(cor)
        for x, y, r in circulos:
            self.d.polygon(self.px(self.tremer(circulo(x, y, r - w / 2), 2)), fill=corf)
        # sombreado por baixo
        for x, y, r in circulos:
            pts = circulo(x, y, r - w / 2)
            self._meio_tom(pts, corf)

    def texto(self, txt, cx, cy, tamanho, cor="claro", fonte=FONTE_TITULO, contorno=None):
        s = self.escala
        f = ImageFont.truetype(str(fonte), int(tamanho * s))
        sw = int((contorno or self.traco) * s)
        dx, dy = self.rng.uniform(-2, 2) * s, self.rng.uniform(-2, 2) * s
        if self.sombra:
            ox, oy = self.sombra
            self.d.text((cx * s + ox * s + dx, cy * s + oy * s + dy), txt, font=f, anchor="mm",
                        fill=self.cor("tinta") + (150,), stroke_width=sw, stroke_fill=self.cor("tinta") + (150,))
        self.d.text((cx * s + dx, cy * s + dy), txt, font=f, anchor="mm", fill=self.cor(cor),
                    stroke_width=sw, stroke_fill=self.cor("tinta"))


# ------------------------------------------------------------ geometria
def circulo(cx, cy, r, n=56, rot=0.0):
    return [(cx + r * math.cos(2 * math.pi * i / n + rot), cy + r * math.sin(2 * math.pi * i / n + rot)) for i in range(n)]


def elipse(cx, cy, rx, ry, n=56, rot=0.0):
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return pts


def retangulo(x0, y0, x1, y1, r=0.0, n=6):
    if r <= 0:
        return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
    pts = []
    for cx, cy, a0 in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def estrela_pts(cx, cy, r1, r2, pontas=5, rot=-math.pi / 2):
    pts = []
    for i in range(pontas * 2):
        r = r1 if i % 2 == 0 else r2
        a = rot + math.pi * i / pontas
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def girar(pts, ang, cx=500, cy=500):
    c, s = math.cos(ang), math.sin(ang)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def arco(cx, cy, r, a0, a1, n=24):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def meia_lua(cx, cy, r, dx, dy, r2):
    """Crescente: circulo (cx,cy,r) menos circulo (cx+dx, cy+dy, r2)."""
    ext = [p for p in circulo(cx, cy, r, 160) if math.dist(p, (cx + dx, cy + dy)) > r2]
    inte = [p for p in circulo(cx + dx, cy + dy, r2, 160) if math.dist(p, (cx, cy)) < r]
    # ordena para formar um poligono continuo
    ang0 = math.atan2(-dy, -dx)
    ext.sort(key=lambda p: (math.atan2(p[1] - cy, p[0] - cx) - ang0 + math.pi) % (2 * math.pi))
    inte.sort(key=lambda p: -((math.atan2(p[1] - cy - dy, p[0] - cx - dx) - ang0 + math.pi) % (2 * math.pi)))
    return ext + inte


# ------------------------------------------------------------ icones
ICONES = {}


def icone(nome, *apelidos):
    def reg(fn):
        ICONES[nome] = fn
        for a in apelidos:
            ICONES[a] = fn
        return fn
    return reg


@icone("coracao", "amor", "heart")
def _coracao(p: Pincel):
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((500 + x * 21, 470 - y * 21))
    p.forma(pts, "b", brilho=True)


@icone("estrela", "star", "favorito")
def _estrela(p):
    p.forma(estrela_pts(500, 520, 380, 165), "a", brilho=True)


@icone("raio", "energia", "eletricidade", "rapido")
def _raio(p):
    p.forma([(560, 90), (260, 560), (470, 560), (400, 910), (740, 400), (530, 400), (640, 90)], "a", brilho=True)


@icone("lampada", "ideia", "dica")
def _lampada(p):
    for a in range(-150, -20, 32):
        r = math.radians(a)
        p.traco_linha([(500 + 300 * math.cos(r), 400 + 300 * math.sin(r)), (500 + 380 * math.cos(r), 400 + 380 * math.sin(r))],
                      cor="a", largura=18)
    p.forma(circulo(500, 400, 230), "a", brilho=True)
    p.forma(retangulo(400, 600, 600, 700, 10), "c")
    p.forma(retangulo(415, 700, 585, 790, 30), "c")
    p.traco_linha([(440, 470), (470, 380), (500, 470), (530, 380), (560, 470)], cor="tinta", largura=12)


@icone("cerebro", "mente", "psicologia", "inteligencia")
def _cerebro(p):
    p.bolhas([(380, 420, 170), (520, 360, 170), (640, 450, 160), (420, 580, 160), (580, 590, 165)], cor="b")
    p.traco_linha([(500, 250), (510, 400), (490, 560), (505, 720)], largura=12)
    for pts in ([(330, 400), (390, 450), (360, 520)], [(600, 380), (660, 430), (640, 500)],
                [(420, 640), (470, 600)], [(560, 650), (610, 610), (680, 640)]):
        p.traco_linha(pts, largura=11)


@icone("globo", "mundo", "terra", "planeta-terra", "paises")
def _globo(p):
    p.forma(circulo(500, 500, 360), "#3a86ff", brilho=True)
    p.forma([(330, 300), (440, 260), (470, 360), (400, 430), (420, 520), (330, 500), (280, 400)], "#6ad15a", sombra=False, traco=11)
    p.forma([(560, 470), (690, 430), (760, 520), (700, 650), (600, 700), (560, 600)], "#6ad15a", sombra=False, traco=11)
    p.forma([(420, 700), (500, 690), (520, 760), (440, 790)], "#6ad15a", sombra=False, traco=11)
    p.traco_linha(arco(500, 500, 360, 180, 360), largura=0.1)


@icone("planeta", "espaco", "universo", "astronomia")
def _planeta(p):
    anel = elipse(500, 520, 450, 120, rot=-0.3)
    p.forma(circulo(500, 500, 270), "c", brilho=True)
    pts = [pt for pt in anel if pt[1] > 470 or pt[0] < 260 or pt[0] > 740]
    p.traco_linha(pts[: len(pts) // 2 + 5], cor="a", largura=34)
    p.traco_linha(pts[len(pts) // 2 - 5:], cor="a", largura=34)
    for x, y, r in ((160, 170, 18), (830, 240, 12), (800, 820, 16), (220, 840, 10)):
        p.forma(estrela_pts(x, y, r * 2.2, r), "claro", sombra=False, meio_tom=False, traco=8)


@icone("lua", "noite", "sono", "dormir")
def _lua(p):
    p.forma(meia_lua(470, 500, 340, 170, -110, 300), "a", brilho=False)
    for x, y, r in ((720, 260, 26), (760, 650, 18), (640, 820, 14)):
        p.forma(estrela_pts(x, y, r * 2.2, r), "claro", sombra=False, meio_tom=False, traco=8)


@icone("sol", "calor", "verao", "dia")
def _sol(p):
    raios = []
    for i in range(12):
        a = 2 * math.pi * i / 12
        b1, b2 = a - 0.16, a + 0.16
        raios.append([(500 + 300 * math.cos(b1), 500 + 300 * math.sin(b1)), (500 + 440 * math.cos(a), 500 + 440 * math.sin(a)),
                      (500 + 300 * math.cos(b2), 500 + 300 * math.sin(b2))])
    for r in raios:
        p.forma(r, "b", meio_tom=False, traco=12)
    p.forma(circulo(500, 500, 270), "a", brilho=True)


@icone("foguete", "lancamento", "crescimento", "subir")
def _foguete(p):
    p.forma([(420, 720), (500, 900), (580, 720)], "b", meio_tom=False)
    p.forma([(430, 720), (500, 820), (570, 720)], "a", sombra=False, meio_tom=False, traco=8)
    p.forma([(390, 560), (270, 720), (400, 700)], "b")
    p.forma([(610, 560), (730, 720), (600, 700)], "b")
    p.forma([(500, 90), (620, 300), (610, 720), (390, 720), (380, 300)], "claro", brilho=True)
    p.forma(circulo(500, 400, 70), "c")


@icone("moeda", "dinheiro", "renda", "lucro", "economia")
def _moeda(p):
    p.forma(elipse(500, 520, 340, 340), "a", brilho=True)
    p.traco_linha(circulo(500, 520, 255) + [circulo(500, 520, 255)[0]], largura=10)
    p.texto("$", 500, 515, 380, cor="a", contorno=12)


@icone("nota", "grana", "salario", "pagamento")
def _nota(p):
    pts = girar(retangulo(150, 300, 850, 700, 30), -0.18)
    p.forma(pts, "#7bd389", brilho=True)
    p.forma(circulo(500, 500, 120), "#4caf6a", sombra=False)
    p.texto("$", 500, 498, 170, cor="claro", contorno=10)


@icone("grafico", "estatistica", "dados", "aumento", "investimento")
def _grafico(p):
    for i, (h, c) in enumerate(((180, "c"), (300, "a"), (430, "b"), (580, "claro"))):
        x = 200 + i * 160
        p.forma(retangulo(x, 840 - h, x + 120, 840, 8), c)
    p.traco_linha([(170, 640), (380, 520), (520, 560), (800, 260)], cor="a", largura=30)
    p.forma([(800, 200), (840, 330), (700, 260)], "a", meio_tom=False)
    p.traco_linha([(140, 860), (880, 860)], largura=18)


@icone("relogio", "tempo", "horas", "prazo")
def _relogio(p):
    p.forma(circulo(500, 500, 360), "b", brilho=False)
    p.forma(circulo(500, 500, 290), "claro", sombra=False)
    for i in range(12):
        a = 2 * math.pi * i / 12
        p.traco_linha([(500 + 240 * math.cos(a), 500 + 240 * math.sin(a)), (500 + 270 * math.cos(a), 500 + 270 * math.sin(a))], largura=12)
    p.traco_linha([(500, 500), (500, 290)], largura=22)
    p.traco_linha([(500, 500), (650, 580)], largura=22)
    p.forma(circulo(500, 500, 30), "a", sombra=False, meio_tom=False, traco=8)


@icone("ampulheta", "espera", "contagem")
def _ampulheta(p):
    p.forma([(330, 220), (670, 220), (520, 500), (670, 780), (330, 780), (480, 500)], "c", brilho=True)
    p.forma([(400, 300), (600, 300), (500, 460)], "a", sombra=False, meio_tom=False, traco=8)
    p.forma([(420, 760), (580, 760), (500, 660)], "a", sombra=False, meio_tom=False, traco=8)
    p.forma(retangulo(260, 160, 740, 230, 14), "b")
    p.forma(retangulo(260, 770, 740, 840, 14), "b")


@icone("interrogacao", "pergunta", "duvida", "misterio")
def _interrogacao(p):
    p.texto("?", 500, 520, 780, cor="a", contorno=20)


@icone("exclamacao", "alerta", "atencao", "importante")
def _exclamacao(p):
    p.forma(estrela_pts(500, 500, 430, 330, pontas=14), "b", meio_tom=False)
    p.texto("!", 500, 520, 600, cor="a", contorno=20)


@icone("olho", "ver", "visao", "segredo")
def _olho(p):
    cima = [(150 + i * 35, 500 - 260 * math.sin(math.pi * i / 20)) for i in range(21)]
    baixo = [(850 - i * 35, 500 + 230 * math.sin(math.pi * i / 20)) for i in range(1, 20)]
    p.forma(cima + baixo, "claro", meio_tom=False)
    p.forma(circulo(500, 500, 170), "c", sombra=False)
    p.forma(circulo(500, 500, 80), "tinta", sombra=False, meio_tom=False, traco=6)
    p.forma(circulo(450, 450, 30), "claro", sombra=False, meio_tom=False, traco=4)


@icone("lupa", "pesquisa", "investigacao", "descobrir")
def _lupa(p):
    p.traco_linha([(610, 610), (840, 840)], cor="b", largura=70)
    p.forma(circulo(420, 420, 270), "tinta", meio_tom=False)
    p.forma(circulo(420, 420, 210), "#bde0fe", sombra=False, brilho=True)


@icone("cadeado", "seguranca", "privacidade", "bloqueado")
def _cadeado(p):
    p.traco_linha(arco(500, 420, 170, 180, 360) + [(670, 470)], cor="c", largura=55)
    p.traco_linha([(330, 420), (330, 470)], cor="c", largura=55)
    p.forma(retangulo(240, 450, 760, 860, 40), "a", brilho=True)
    p.forma(circulo(500, 610, 55), "tinta", sombra=False, meio_tom=False, traco=5)
    p.forma([(470, 630), (530, 630), (550, 760), (450, 760)], "tinta", sombra=False, meio_tom=False, traco=5)


@icone("chave", "solucao", "segredo-revelado")
def _chave(p):
    p.traco_linha([(470, 470), (850, 850)], cor="a", largura=60)
    p.traco_linha([(700, 700), (620, 780)], cor="a", largura=50)
    p.traco_linha([(780, 780), (700, 860)], cor="a", largura=50)
    p.forma(circulo(340, 340, 210), "a", brilho=True)
    p.forma(circulo(340, 340, 80), "fundo1", sombra=False, meio_tom=False)


@icone("coroa", "rei", "realeza", "melhor", "top")
def _coroa(p):
    p.forma([(170, 760), (150, 300), (330, 520), (500, 230), (670, 520), (850, 300), (830, 760)], "a", brilho=True)
    p.forma(retangulo(170, 700, 830, 790, 10), "c")
    for x, c in ((300, "b"), (500, "claro"), (700, "b")):
        p.forma(circulo(x, 745, 34), c, sombra=False, meio_tom=False, traco=9)


@icone("trofeu", "vitoria", "campeao", "premio")
def _trofeu(p):
    p.traco_linha(arco(270, 380, 110, 90, 270), cor="a", largura=40)
    p.traco_linha(arco(730, 380, 110, -90, 90), cor="a", largura=40)
    p.forma([(260, 220), (740, 220), (700, 470), (560, 600), (440, 600), (300, 470)], "a", brilho=True)
    p.forma(retangulo(450, 590, 550, 720, 6), "c")
    p.forma(retangulo(330, 720, 670, 820, 16), "b")
    p.forma(estrela_pts(500, 380, 90, 40), "claro", sombra=False, meio_tom=False, traco=9)


@icone("alvo", "objetivo", "meta", "foco")
def _alvo(p):
    for r, c in ((360, "b"), (270, "claro"), (180, "b"), (90, "claro")):
        p.forma(circulo(480, 520, r), c, sombra=(r == 360), meio_tom=(r == 360))
    p.traco_linha([(480, 520), (840, 160)], cor="a", largura=26)
    p.forma([(840, 160), (900, 110), (880, 220)], "c", meio_tom=False)


@icone("livro", "historia", "leitura", "estudo", "conhecimento")
def _livro(p):
    p.forma([(500, 300), (840, 240), (840, 760), (500, 820)], "claro", brilho=False)
    p.forma([(500, 300), (160, 240), (160, 760), (500, 820)], "claro")
    p.forma([(500, 820), (160, 760), (160, 790), (500, 850), (840, 790), (840, 760)], "b", sombra=False, meio_tom=False)
    for i in range(5):
        y = 360 + i * 80
        p.traco_linha([(230, y - 15), (440, y + 15)], largura=9)
        p.traco_linha([(560, y + 15), (770, y - 15)], largura=9)


@icone("celular", "app", "internet", "redes", "tecnologia")
def _celular(p):
    p.forma(retangulo(300, 140, 700, 860, 60), "tinta", meio_tom=False)
    p.forma(retangulo(330, 200, 670, 780, 20), "c", sombra=False, brilho=True)
    p.forma(retangulo(440, 165, 560, 185, 10), "fundo1", sombra=False, meio_tom=False, traco=4)
    p.forma(circulo(500, 820, 22), "fundo2", sombra=False, meio_tom=False, traco=5)
    p.forma(coracao_mini(500, 470, 7), "b", sombra=False, meio_tom=False, traco=9)


def coracao_mini(cx, cy, k):
    pts = []
    for i in range(40):
        t = 2 * math.pi * i / 40
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((cx + x * k, cy - y * k))
    return pts


@icone("fogo", "chama", "viral", "polemica", "quente")
def _fogo(p):
    def chama(cx, base, alt, larg):
        pts = []
        for i in range(41):
            t = i / 40
            y = base - alt * t
            w = larg * math.sin(math.pi * (1 - t) ** 0.8) * (1 - t * 0.2)
            pts.append((cx + w + 30 * math.sin(t * 7) * t, y))
        for i in range(40, -1, -1):
            t = i / 40
            y = base - alt * t
            w = larg * math.sin(math.pi * (1 - t) ** 0.8) * (1 - t * 0.2)
            pts.append((cx - w + 30 * math.sin(t * 7) * t, y))
        return pts
    p.forma(chama(500, 880, 760, 300), "b", brilho=True)
    p.forma(chama(510, 860, 480, 170), "a", sombra=False, meio_tom=False)


@icone("gota", "agua", "oceano", "chuva")
def _gota(p):
    pts = [(500, 120)] + [(500 + 270 * math.cos(math.radians(a)), 600 + 270 * math.sin(math.radians(a))) for a in range(-25, 206, 8)]
    p.forma(pts, "#4cc9f0", brilho=True)


@icone("montanha", "natureza", "aventura", "desafio")
def _montanha(p):
    p.forma([(80, 840), (380, 300), (680, 840)], "c")
    p.forma([(330, 840), (640, 200), (940, 840)], "#8d99ae")
    p.forma([(640, 200), (720, 360), (680, 340), (640, 390), (600, 340), (560, 365)], "claro", sombra=False, meio_tom=False, traco=10)
    p.traco_linha([(60, 850), (960, 850)], largura=18)


@icone("arvore", "floresta", "planta", "ecologia")
def _arvore(p):
    p.forma(retangulo(440, 520, 560, 860, 10), "#9c6644")
    p.bolhas([(500, 300, 170), (360, 440, 150), (640, 440, 150), (500, 480, 160)], cor="#6ad15a")


@icone("peixe", "mar", "animal-marinho")
def _peixe(p):
    p.forma([(700, 500), (880, 330), (880, 670)], "b")
    p.forma(elipse(470, 500, 300, 190), "c", brilho=True)
    p.forma(circulo(330, 450, 45), "claro", sombra=False, meio_tom=False, traco=9)
    p.forma(circulo(320, 450, 18), "tinta", sombra=False, meio_tom=False, traco=4)
    p.traco_linha(arco(470, 500, 130, -50, 50), largura=10)


@icone("polvo", "animal", "bicho", "criatura")
def _polvo(p):
    for i in range(6):
        x0 = 300 + i * 80
        pts = [(x0 + 40 * math.sin(t / 3 + i) + (i - 2.5) * t * 6, 560 + t * 32) for t in range(11)]
        p.traco_linha(pts, cor="b", largura=40)
    p.forma(elipse(500, 400, 250, 250), "b", brilho=True)
    for x in (420, 580):
        p.forma(circulo(x, 430, 50), "claro", sombra=False, meio_tom=False, traco=9)
        p.forma(circulo(x + 8, 438, 22), "tinta", sombra=False, meio_tom=False, traco=4)


@icone("dna", "genetica", "ciencia", "biologia")
def _dna(p):
    a = [(400 + 160 * math.sin(t / 10), 120 + t * 19) for t in range(41)]
    b = [(400 - 160 * math.sin(t / 10) + 200, 120 + t * 19) for t in range(41)]
    b = [(600 - 160 * math.sin(t / 10) - 100, y) for (_, y), t in zip(b, range(41))]
    for t in range(2, 40, 4):
        p.traco_linha([a[t], b[t]], cor="a" if t % 8 else "c", largura=20)
    p.traco_linha(a, cor="b", largura=34)
    p.traco_linha(b, cor="c", largura=34)


@icone("atomo", "fisica", "quimica", "energia-nuclear")
def _atomo(p):
    for k, c in ((0, "a"), (1, "b"), (2, "c")):
        pts = elipse(500, 500, 400, 130, rot=k * math.pi / 3)
        p.traco_linha(pts + pts[:2], cor=c, largura=24)
    p.forma(circulo(500, 500, 90), "b", brilho=True)


@icone("nuvem", "clima", "tempo-meteo", "sonho")
def _nuvem(p):
    p.bolhas([(330, 540, 150), (500, 430, 200), (680, 530, 160), (520, 600, 150)], cor="claro")


@icone("casa", "lar", "moradia", "imovel")
def _casa(p):
    p.forma(retangulo(220, 450, 780, 850), "claro")
    p.forma([(150, 480), (500, 160), (850, 480)], "b", brilho=True)
    p.forma(retangulo(430, 620, 570, 850, 8), "c")
    p.forma(retangulo(270, 530, 390, 640, 6), "#bde0fe", sombra=False, meio_tom=False)
    p.forma(retangulo(610, 530, 730, 640, 6), "#bde0fe", sombra=False, meio_tom=False)


@icone("presente", "natal", "surpresa", "sorteio")
def _presente(p):
    p.forma(retangulo(200, 420, 800, 860, 10), "b")
    p.forma(retangulo(170, 330, 830, 450, 10), "b", brilho=True)
    p.forma(retangulo(450, 330, 550, 860), "a", sombra=False, meio_tom=False)
    p.forma([(500, 330), (330, 180), (300, 300)], "a")
    p.forma([(500, 330), (670, 180), (700, 300)], "a")


@icone("calendario", "data", "dia", "agenda")
def _calendario(p):
    p.forma(retangulo(180, 220, 820, 840, 30), "claro")
    p.forma(retangulo(180, 220, 820, 380, 30), "b", sombra=False, meio_tom=False)
    for x in (320, 680):
        p.traco_linha([(x, 160), (x, 280)], cor="c", largura=34)
    p.texto("31", 500, 610, 280, cor="tinta", fonte=FONTE_TITULO, contorno=1)


@icone("pin", "local", "lugar", "mapa", "viagem")
def _pin(p):
    pts = [(500, 900)] + [(500 + 260 * math.cos(math.radians(a)), 400 + 260 * math.sin(math.radians(a))) for a in range(150, 391, 8)]
    p.forma(pts, "b", brilho=True)
    p.forma(circulo(500, 400, 100), "claro", sombra=False, meio_tom=False)


@icone("pessoa", "gente", "humano", "voce")
def _pessoa(p):
    p.forma([(240, 900), (270, 650), (380, 560), (620, 560), (730, 650), (760, 900)], "c")
    p.forma(circulo(500, 360, 170), "a", brilho=True)


@icone("caveira", "perigo", "morte", "mortal", "veneno")
def _caveira(p):
    p.forma(retangulo(380, 560, 620, 760, 30), "claro")
    p.forma(circulo(500, 420, 260), "claro", brilho=True)
    for x in (400, 600):
        p.forma(elipse(x, 450, 70, 80), "tinta", sombra=False, meio_tom=False, traco=5)
    p.forma([(500, 520), (470, 590), (530, 590)], "tinta", sombra=False, meio_tom=False, traco=5)
    for x in (450, 500, 550):
        p.traco_linha([(x, 680), (x, 760)], largura=12)


@icone("seta-cima", "subindo", "alta", "mais")
def _seta_cima(p):
    p.forma([(500, 120), (820, 470), (640, 470), (640, 870), (360, 870), (360, 470), (180, 470)], "#6ad15a", brilho=True)


@icone("seta-baixo", "caindo", "queda", "menos")
def _seta_baixo(p):
    p.forma([(500, 880), (820, 530), (640, 530), (640, 130), (360, 130), (360, 530), (180, 530)], "b", brilho=True)


@icone("dinossauro", "pre-historia", "fossil")
def _dino(p):
    # dinossauro de pescoco longo, silhueta original simplificada
    corpo = [(200, 700), (260, 540), (420, 480), (560, 480), (620, 300), (640, 160), (730, 140), (780, 190),
             (740, 230), (690, 240), (690, 420), (720, 600), (860, 720), (720, 680), (680, 720), (680, 850),
             (600, 850), (590, 720), (420, 720), (410, 850), (330, 850), (330, 720)]
    p.forma(corpo, "c", brilho=True)
    p.forma(circulo(730, 180, 14), "tinta", sombra=False, meio_tom=False, traco=4)


@icone("bomba", "explosao", "impacto", "chocante")
def _bomba(p):
    p.traco_linha([(640, 300), (700, 220), (780, 200)], cor="#9c6644", largura=24)
    p.forma(estrela_pts(800, 180, 80, 35, pontas=8), "a", sombra=False, meio_tom=False, traco=9)
    p.forma(circulo(470, 540, 290), "#2b2d42", brilho=True)
    p.forma(retangulo(570, 260, 690, 340, 8), "#8d99ae")


def icones_principais() -> list[str]:
    vistos, nomes = set(), []
    for k, fn in ICONES.items():
        if fn not in vistos:
            vistos.add(fn)
            nomes.append(k)
    return nomes



@icone("caixa", "organizador", "pacote", "entrega", "achado")
def _caixa(p):
    p.forma([(200, 380), (500, 260), (800, 380), (500, 500)], "#e0a96d", meio_tom=False)
    p.forma([(200, 380), (500, 500), (500, 860), (200, 740)], "#d08c4a")
    p.forma([(500, 500), (800, 380), (800, 740), (500, 860)], "#e0a96d", brilho=True)
    p.traco_linha([(350, 320), (650, 440), (650, 560)], cor="claro", largura=26)


@icone("monitor", "setup", "computador", "pc", "tela")
def _monitor(p):
    p.forma(retangulo(440, 660, 560, 800, 6), "c")
    p.forma(retangulo(320, 790, 680, 850, 20), "c")
    p.forma(retangulo(110, 200, 890, 680, 30), "tinta", meio_tom=False)
    p.forma(retangulo(150, 240, 850, 640, 14), "b", sombra=False, brilho=True)
    p.traco_linha([(220, 330), (520, 330)], cor="claro", largura=22, contorno=False)
    p.traco_linha([(220, 410), (440, 410)], cor="a", largura=22, contorno=False)


@icone("fone", "audio", "musica", "headset")
def _fone(p):
    p.traco_linha(arco(500, 520, 300, 180, 360), cor="c", largura=55)
    p.forma(retangulo(150, 470, 300, 760, 50), "b", brilho=True)
    p.forma(retangulo(700, 470, 850, 760, 50), "b")


@icone("teclado", "digitar", "gamer")
def _teclado(p):
    pts = girar(retangulo(110, 360, 890, 680, 40), -0.08)
    p.forma(pts, "#2b2d42")
    for lin in range(3):
        for col in range(8):
            x = 170 + col * 85
            y = 410 + lin * 85
            cor = ["a", "b", "c", "claro"][(lin + col) % 4]
            p.forma(girar(retangulo(x, y, x + 66, y + 62, 10), -0.08), cor, sombra=False, meio_tom=False, traco=8)


@icone("caneca", "cafe", "bebida", "cozinha")
def _caneca(p):
    p.traco_linha(arco(700, 520, 120, -80, 80), cor="claro", largura=45)
    p.forma(retangulo(220, 300, 700, 820, 60), "claro", brilho=True)
    p.forma(retangulo(220, 300, 700, 380, 30), "#9c6644", sombra=False, meio_tom=False)
    for x in (360, 470, 580):
        p.traco_linha([(x, 250), (x - 25, 190), (x + 10, 130)], cor="claro", largura=14, contorno=False)


@icone("termometro", "temperatura", "febre-planeta", "frio")
def _termometro(p):
    p.forma(retangulo(410, 120, 590, 700, 90), "claro", brilho=True)
    p.forma(circulo(500, 740, 150), "b", brilho=True)
    p.forma(retangulo(465, 300, 535, 700, 30), "b", sombra=False, meio_tom=False, traco=8)
    for y in (220, 300, 380, 460, 540):
        p.traco_linha([(600, y), (660, y)], largura=12)



@icone("pomba", "paz", "espirito", "esperanca")
def _pomba(p):
    p.forma([(470, 520), (300, 330), (240, 180), (420, 300), (560, 470)], "claro", meio_tom=False)
    p.forma(elipse(520, 560, 230, 130, rot=-0.25), "claro", brilho=True)
    p.forma([(720, 560), (860, 470), (840, 640)], "claro", meio_tom=False)
    p.forma(circulo(330, 520, 90), "claro", sombra=False)
    p.forma([(250, 520), (180, 545), (250, 560)], "a", sombra=False, meio_tom=False, traco=8)
    p.forma(circulo(315, 505, 14), "tinta", sombra=False, meio_tom=False, traco=3)
    p.traco_linha([(200, 600), (150, 680), (210, 700)], cor="#6ad15a", largura=16)


@icone("vela", "oracao", "luz", "fe")
def _vela(p):
    p.bolhas([(500, 300, 70)], cor="a", sombra=False)
    p.forma([(500, 140), (560, 280), (500, 330), (440, 280)], "#ff8a2b", sombra=False, meio_tom=False, traco=10)
    p.forma([(500, 210), (530, 290), (500, 315), (470, 290)], "claro", sombra=False, meio_tom=False, traco=6)
    p.traco_linha([(500, 330), (500, 370)], largura=12)
    p.forma(retangulo(400, 370, 600, 820, 20), "claro", brilho=True)
    p.forma(elipse(500, 830, 210, 50), "c")


@icone("cruz", "igreja", "cristianismo")
def _cruz(p):
    p.forma([(440, 120), (560, 120), (560, 330), (740, 330), (740, 450), (560, 450), (560, 880), (440, 880),
             (440, 450), (260, 450), (260, 330), (440, 330)], "#c8915a", brilho=True)


@icone("coluna", "roma", "grecia", "antiguidade", "templo")
def _coluna(p):
    p.forma(retangulo(260, 150, 740, 230, 8), "claro")
    p.forma(retangulo(300, 230, 700, 280, 6), "claro", sombra=False)
    p.forma(retangulo(340, 280, 660, 760), "claro", brilho=True)
    for x in (400, 470, 530, 600):
        p.traco_linha([(x, 300), (x, 740)], largura=9)
    p.forma(retangulo(300, 760, 700, 810, 6), "claro", sombra=False)
    p.forma(retangulo(250, 810, 750, 880, 8), "claro")


@icone("lamparina", "lampiao", "noite-antiga", "luz-de-oleo")
def _lamparina(p):
    p.bolhas([(720, 380, 60)], cor="a", sombra=False)
    p.forma([(720, 250), (770, 370), (720, 410), (670, 370)], "#ff8a2b", sombra=False, meio_tom=False, traco=9)
    p.forma([(180, 560), (300, 470), (640, 470), (760, 430), (800, 470), (700, 560), (640, 640), (300, 640)], "#c8915a", brilho=True)
    p.traco_linha(arco(240, 560, 70, 100, 260), largura=26, cor="#c8915a")
    p.forma(elipse(470, 500, 70, 22), "#7a4a2a", sombra=False, meio_tom=False, traco=8)


@icone("robo", "ia", "inteligencia-artificial", "bot", "automacao")
def _robo(p):
    p.traco_linha([(500, 220), (500, 130)], largura=18)
    p.forma(circulo(500, 120, 40), "b", sombra=False, meio_tom=False)
    p.forma(retangulo(250, 220, 750, 600, 70), "claro", brilho=True)
    p.forma(retangulo(310, 300, 690, 500, 40), "#2b2d42", sombra=False, meio_tom=False)
    for x in (410, 590):
        p.forma(circulo(x, 390, 44), "c", sombra=False, meio_tom=False, traco=6)
    p.traco_linha(arco(500, 440, 60, 30, 150), cor="c", largura=14, contorno=False)
    p.forma(retangulo(330, 620, 670, 880, 40), "a")
    p.forma(retangulo(200, 280, 250, 480, 20), "b", sombra=False)
    p.forma(retangulo(750, 280, 800, 480, 20), "b", sombra=False)

# ---------------------------------------------------------------- personagem original
EXPRESSOES = ["feliz", "triste", "assustado", "pensando", "bravo", "apaixonado", "dormindo", "falando", "surpreso", "rindo"]


def personagem(p: Pincel, expressao: str = "feliz", cor: str = "c", olhar: str = "frente"):
    """'Tico': personagem original do estilo Traco Forte (corpo de feijao, olhos grandes,
    bracos de traco). Expressoes: feliz, triste, assustado, pensando, bravo, apaixonado,
    dormindo, falando, surpreso, rindo. Use em historias: icone 'personagem:assustado:b'."""
    e = expressao if expressao in EXPRESSOES else "feliz"
    # pernas
    for x in (420, 580):
        p.traco_linha([(x, 760), (x + (10 if x > 500 else -10), 880)], cor="tinta", largura=26)
        p.forma(elipse(x + (30 if x > 500 else -30), 892, 55, 24), "tinta", sombra=False, meio_tom=False, traco=6)
    # bracos (variam com a emocao)
    bracos = {
        "feliz": ([(270, 560), (170, 430)], [(730, 560), (830, 430)]),
        "rindo": ([(270, 560), (160, 450)], [(730, 560), (840, 450)]),
        "assustado": ([(270, 540), (150, 380)], [(730, 540), (850, 380)]),
        "surpreso": ([(270, 540), (190, 360)], [(730, 540), (810, 360)]),
        "pensando": ([(270, 600), (200, 700)], [(700, 560), (600, 470), (560, 520)]),
        "bravo": ([(270, 600), (330, 690)], [(730, 600), (670, 690)]),
        "triste": ([(270, 600), (220, 740)], [(730, 600), (780, 740)]),
        "apaixonado": ([(270, 580), (380, 650)], [(730, 580), (620, 650)]),
        "dormindo": ([(270, 600), (230, 720)], [(730, 600), (770, 720)]),
        "falando": ([(270, 580), (180, 520)], [(730, 600), (780, 730)]),
    }[e]
    for b in bracos:
        p.traco_linha(b, cor=cor, largura=36)
    # corpo
    corpo = []
    for i in range(64):
        t = 2 * math.pi * i / 64
        rx = 250 + 18 * math.sin(2 * t)
        ry = 330
        corpo.append((500 + rx * math.cos(t), 470 + ry * math.sin(t) * (0.95 if math.sin(t) < 0 else 1.0)))
    p.forma(corpo, cor, brilho=True)
    # bochechas
    for x in (360, 640):
        p.forma(elipse(x, 560, 40, 24), "#ff8fa3", sombra=False, meio_tom=False, traco=0.01)
    # olhos
    dx = {"frente": 0, "esquerda": -22, "direita": 22}.get(olhar, 0)
    if e == "dormindo":
        for x in (420, 580):
            p.traco_linha(arco(x, 450, 50, 20, 160), largura=16)
        p.texto("z", 760, 230, 120, cor="claro", contorno=10)
        p.texto("z", 840, 140, 80, cor="claro", contorno=8)
    elif e == "apaixonado":
        for x in (410, 590):
            p.forma(coracao_mini(x, 445, 4.6), "b", sombra=False, meio_tom=False, traco=10)
    elif e == "rindo":
        for x in (420, 580):
            p.traco_linha(arco(x, 470, 50, 200, 340), largura=16)
    else:
        tam = {"assustado": 82, "surpreso": 86}.get(e, 70)
        for x in (420, 580):
            p.forma(elipse(x, 440, tam * 0.85, tam), "claro", sombra=False, meio_tom=False, traco=12)
            pup = 26 if e in ("assustado",) else 34
            p.forma(circulo(x + dx, 452, pup), "tinta", sombra=False, meio_tom=False, traco=3)
            p.forma(circulo(x + dx - 10, 440, 9), "claro", sombra=False, meio_tom=False, traco=2)
        if e == "bravo":
            p.traco_linha([(340, 340), (470, 390)], largura=22)
            p.traco_linha([(660, 340), (530, 390)], largura=22)
        if e == "triste":
            p.traco_linha([(350, 380), (470, 350)], largura=16)
            p.traco_linha([(650, 380), (530, 350)], largura=16)
            p.forma([(340, 500), (325, 560), (355, 560)], "#4cc9f0", sombra=False, meio_tom=False, traco=8)
        if e == "pensando":
            for k, (x, y, r) in enumerate(((770, 280, 22), (830, 200, 32), (870, 100, 46))):
                p.forma(circulo(x, y, r), "claro", sombra=False, meio_tom=False, traco=9)
    # boca
    if e in ("feliz", "apaixonado"):
        p.forma(arco(500, 560, 80, 10, 170) + [(500, 590)], "#7a1f2b", sombra=False, meio_tom=False, traco=13)
    elif e == "rindo":
        p.forma(arco(500, 545, 110, 0, 180), "#7a1f2b", sombra=False, meio_tom=False, traco=14)
        p.forma(elipse(500, 625, 40, 18), "b", sombra=False, meio_tom=False, traco=0.01)
    elif e in ("assustado", "surpreso"):
        p.forma(elipse(500, 600, 46 if e == "surpreso" else 60, 60 if e == "surpreso" else 44), "#7a1f2b", sombra=False, meio_tom=False, traco=13)
    elif e == "triste":
        p.traco_linha(arco(500, 650, 70, 200, 340), largura=16)
    elif e == "bravo":
        p.traco_linha([(430, 610), (470, 590), (530, 590), (570, 610)], largura=16)
    elif e == "pensando":
        p.traco_linha([(450, 600), (560, 585)], largura=15)
    elif e == "falando":
        p.forma(elipse(500, 595, 55, 38), "#7a1f2b", sombra=False, meio_tom=False, traco=13)
    elif e == "dormindo":
        p.forma(circulo(500, 600, 22), "#7a1f2b", sombra=False, meio_tom=False, traco=10)
    if e == "assustado":
        p.forma([(760, 300), (740, 380), (780, 380)], "#4cc9f0", sombra=False, meio_tom=False, traco=8)

# ------------------------------------------------------------ camadas
def desenhar_icone(nome: str, pal: dict, seed: int, lado: int = ART) -> Image.Image:
    """Retorna o icone como RGBA (lado x lado). Nome pode ser 'numero:7'."""
    big = lado * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    p = Pincel(img, pal, seed, escala=big / 1000)
    nome = (nome or "interrogacao").strip().lower()
    if nome.startswith("personagem"):
        partes = nome.split(":")
        personagem(p, partes[1] if len(partes) > 1 else "feliz", partes[2] if len(partes) > 2 else "c",
                   partes[3] if len(partes) > 3 else "frente")
    elif nome.startswith("numero:") or nome.startswith("texto:"):
        txt = nome.split(":", 1)[1].upper()[:4]
        p.forma(estrela_pts(500, 500, 440, 360, pontas=18), "b", meio_tom=False)
        p.texto(txt, 500, 520, 520 if len(txt) <= 2 else 300, cor="a", contorno=20)
    else:
        fn = ICONES.get(nome) or ICONES["interrogacao"]
        fn(p)
    return img.resize((lado, lado), Image.LANCZOS)


def estilizar_imagem(caminho: str | Path, lado: int = ART, seed: int = 0, pal: dict | None = None) -> Image.Image:
    """Filtro 'Traco Forte' para qualquer imagem (IA, banco livre, print):
    cores achatadas (posterize) + contornos pretos grossos + moldura com sombra."""
    pal = pal or PALETAS["creme"]
    src = Image.open(caminho).convert("RGB")
    src = ImageOps.fit(src, (lado - 80, lado - 80), Image.LANCZOS)
    suave = src.filter(ImageFilter.MedianFilter(7)).filter(ImageFilter.SMOOTH_MORE)
    plana = ImageOps.posterize(suave, 3)
    cinza = ImageOps.grayscale(suave).filter(ImageFilter.FIND_EDGES)
    borda = cinza.point(lambda v: 255 if v > 28 else 0).filter(ImageFilter.MaxFilter(5))
    plana.paste((15, 15, 15), (0, 0), borda)
    rng = random.Random(seed)
    out = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    j = lambda: rng.uniform(-3, 3)
    d.rectangle([62 + j(), 62 + j(), lado - 8 + j(), lado - 8 + j()], fill=(0, 0, 0, 150))
    d.rectangle([30 + j(), 30 + j(), lado - 30 + j(), lado - 30 + j()], fill=hex2rgb(pal["tinta"]))
    out.paste(plana, (40, 40))
    return out.rotate(rng.uniform(-3, 3), resample=Image.BICUBIC, expand=False)


def fundo(estilo: str, pal: dict, seed: int, w: int = W, h: int = H, centro=None) -> Image.Image:
    """Fundo da cena (W x H), com granulado de papel."""
    W, H = w, h
    rng = random.Random(seed)
    c1, c2 = hex2rgb(pal["fundo1"]), hex2rgb(pal["fundo2"])
    img = Image.new("RGB", (W, H), c1)
    d = ImageDraw.Draw(img)
    cx, cy = centro or (W / 2, 980 if H > W else H / 2)
    if estilo == "raios":
        n = 18
        off = rng.uniform(-0.02, 0.02)
        for i in range(0, n * 2, 2):
            a0 = 2 * math.pi * i / (n * 2) + off
            a1 = 2 * math.pi * (i + 1) / (n * 2) + off
            R = 2400
            d.polygon([(cx, cy), (cx + R * math.cos(a0), cy + R * math.sin(a0)), (cx + R * math.cos(a1), cy + R * math.sin(a1))], fill=c2)
    elif estilo == "pontos":
        passo = 46
        for yy in range(0, H + passo, passo):
            for xx in range(0, W + passo, passo):
                dist = math.dist((xx, yy), (cx, cy)) / (1300 if H > W else 1000)
                r = 4 + 12 * min(1, dist) + rng.uniform(-0.6, 0.6)
                o = (passo / 2) if (yy // passo) % 2 else 0
                d.ellipse([xx + o - r, yy - r, xx + o + r, yy + r], fill=c2)
    elif estilo == "listras":
        larg = 90
        for k in range(-H, W + H, larg * 2):
            j = rng.uniform(-2, 2)
            d.polygon([(k + j, 0), (k + larg + j, 0), (k + larg + H * 0.5, H), (k + H * 0.5, H)], fill=c2)
    # liso: nada a mais
    # granulado
    ruido = Image.effect_noise((W // 2, H // 2), 40).resize((W, H)).convert("L")
    ruido = ruido.point(lambda v: int((v - 128) * 0.35 + 128))
    img = Image.blend(img, Image.merge("RGB", (ruido, ruido, ruido)), 0.06)
    # vinheta
    vin = Image.new("L", (W, H), 0)
    ImageDraw.Draw(vin).ellipse([-300, -200, W + 300, H + 200], fill=255)
    vin = vin.filter(ImageFilter.GaussianBlur(220))
    escuro = Image.new("RGB", (W, H), escurecer(c1, 0.55))
    img = Image.composite(img, escuro, vin)
    return img


def titulo(txt: str, pal: dict, seed: int, larg_max: int = 960) -> Image.Image:
    """Texto grande da cena: caixa alta, contorno grosso, sombra dura, levemente inclinado."""
    txt = (txt or "").upper().strip()
    if not txt:
        return Image.new("RGBA", (10, 10), (0, 0, 0, 0))
    rng = random.Random(seed)
    tam = 150
    palavras = txt.split()
    while True:
        f = ImageFont.truetype(str(FONTE_TITULO), tam)
        linhas, atual = [], ""
        for p_ in palavras:
            t = (atual + " " + p_).strip()
            if f.getlength(t) <= larg_max - 60 or not atual:
                atual = t
            else:
                linhas.append(atual)
                atual = p_
        linhas.append(atual)
        if (len(linhas) <= 2 and max(f.getlength(l) for l in linhas) <= larg_max - 60) or tam <= 70:
            break
        tam -= 8
    alt_l = int(tam * 1.08)
    img = Image.new("RGBA", (larg_max + 80, alt_l * len(linhas) + 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tinta = hex2rgb(pal["tinta"])
    sw = max(10, tam // 9)
    cores = [hex2rgb(pal["a"]), hex2rgb(pal["claro"])]
    for i, l in enumerate(linhas):
        y = 40 + alt_l * i + alt_l / 2
        x = img.width / 2
        d.text((x + 12, y + 14), l, font=f, anchor="mm", fill=tinta, stroke_width=sw, stroke_fill=tinta)
        d.text((x, y), l, font=f, anchor="mm", fill=cores[i % 2], stroke_width=sw, stroke_fill=tinta)
    return img.rotate(rng.uniform(-4, 2), resample=Image.BICUBIC, expand=True)


def marca(txt: str) -> Image.Image:
    f = ImageFont.truetype(str(FONTE_TEXTO), 34)
    larg = int(f.getlength(txt)) + 40
    img = Image.new("RGBA", (larg, 60), (0, 0, 0, 0))
    ImageDraw.Draw(img).text((larg / 2, 30), txt, font=f, anchor="mm", fill=(255, 255, 255, 170),
                             stroke_width=3, stroke_fill=(0, 0, 0, 170))
    return img


def enfeites(pal: dict, seed: int, n: int = 5) -> list[tuple[Image.Image, float, float, float]]:
    """Pequenos enfeites (brilhos, cruzes, bolinhas) que flutuam em volta da arte.
    Retorna lista de (sprite, x, y, fase)."""
    rng = random.Random(seed)
    out = []
    posicoes = [(170, 640), (910, 600), (110, 1110), (970, 1090), (250, 480), (880, 1680), (110, 870), (180, 1690)]
    rng.shuffle(posicoes)
    for i in range(n):
        lado = 160
        img = Image.new("RGBA", (lado * SS, lado * SS), (0, 0, 0, 0))
        p = Pincel(img, pal, seed * 7 + i, escala=lado * SS / 1000, traco=55, tremor=10, sombra=(40, 40))
        tipo = rng.choice(["brilho", "estrela", "bola", "cruz", "brilho"])
        cor = rng.choice(["a", "b", "c", "claro"])
        if tipo == "brilho":
            p.forma(estrela_pts(500, 500, 430, 110, pontas=4), cor, meio_tom=False)
        elif tipo == "estrela":
            p.forma(estrela_pts(500, 520, 420, 190), cor, meio_tom=False)
        elif tipo == "bola":
            p.forma(circulo(500, 500, 300), cor, meio_tom=False)
        else:
            p.forma([(420, 150), (580, 150), (580, 420), (850, 420), (850, 580), (580, 580), (580, 850), (420, 850),
                     (420, 580), (150, 580), (150, 420), (420, 420)], cor, meio_tom=False)
        img = img.resize((lado, lado), Image.LANCZOS)
        x, y = posicoes[i % len(posicoes)]
        out.append((img, x + rng.uniform(-30, 30), y + rng.uniform(-30, 30), rng.uniform(0, 6.28)))
    return out


def moldura_imagem(caminho: str | Path, lado: int = ART, seed: int = 0, pal: dict | None = None) -> Image.Image:
    """Foto REAL (ex.: foto do anuncio do produto) sem alterar o conteudo:
    vira um 'adesivo' com borda branca, contorno preto grosso e sombra dura.
    Use para produtos de afiliado (a Shopee corta comissao de produto gerado por IA)."""
    pal = pal or PALETAS["creme"]
    rng = random.Random(seed)
    src = Image.open(caminho).convert("RGB")
    src = ImageOps.fit(src, (lado - 120, lado - 120), Image.LANCZOS)
    out = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(out)
    j = lambda: rng.uniform(-3, 3)
    tinta = hex2rgb(pal["tinta"])
    d.rounded_rectangle([58 + j(), 64 + j(), lado - 10 + j(), lado - 6 + j()], 40, fill=tinta + (150,))
    d.rounded_rectangle([28 + j(), 28 + j(), lado - 28 + j(), lado - 28 + j()], 44, fill=tinta)
    d.rounded_rectangle([44, 44, lado - 44, lado - 44], 34, fill=(255, 255, 255))
    m = Image.new("L", src.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, src.width - 1, src.height - 1], 22, fill=255)
    out.paste(src, (60, 60), m)
    return out.rotate(rng.uniform(-4, 4), resample=Image.BICUBIC, expand=False)


def selo_preco(txt: str, pal: dict, seed: int = 0, lado: int = 330) -> Image.Image:
    """Selo estourado com o preco (ex.: 'R$ 29'), no estilo Traco Forte."""
    big = lado * SS
    img = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    p = Pincel(img, pal, seed, escala=big / 1000, traco=26)
    p.forma(estrela_pts(500, 500, 470, 390, pontas=16), "b", meio_tom=False)
    t = (txt or "").upper()
    tam = 300 if len(t) <= 5 else 210 if len(t) <= 7 else 165
    p.texto(t, 500, 510, tam, cor="claro", contorno=22)
    return img.resize((lado, lado), Image.LANCZOS).rotate(rng_ang(seed), resample=Image.BICUBIC)


def rng_ang(seed):
    return random.Random(seed).uniform(-14, 8)
