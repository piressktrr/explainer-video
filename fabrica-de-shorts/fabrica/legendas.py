"""Legendas queimadas no video (formato ASS, desenhadas pelo ffmpeg/libass).

Estilo: fonte bem pesada, contorno preto grosso, palavra falada em destaque
(amarela e um pouco maior), grupos de ate 3 palavras. O tempo de cada
palavra e estimado proporcionalmente ao tamanho dela dentro da fala,
o que fica bem sincronizado porque cada fala e sintetizada separadamente.
"""
from __future__ import annotations

import re


def _t(seg: float) -> str:
    h = int(seg // 3600)
    m = int(seg % 3600 // 60)
    s = seg % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def _cor_ass(hexcor: str) -> str:
    h = hexcor.lstrip("#")
    r, g, b = h[0:2], h[2:4], h[4:6]
    return f"&H00{b}{g}{r}".upper()


def _escapar(txt: str) -> str:
    return txt.replace("\\", "").replace("{", "(").replace("}", ")")


def palavras_com_tempo(fala: str, inicio: float, dur: float):
    pal = [p for p in re.split(r"\s+", fala.strip()) if p]
    if not pal:
        return []
    pesos = [max(2, len(re.sub(r"[^\w]", "", p))) + (3 if re.search(r"[.,!?;:]$", p) else 0) for p in pal]
    total = sum(pesos)
    t, out = inicio, []
    for p, w in zip(pal, pesos):
        d = dur * w / total
        out.append((p, t, t + d))
        t += d
    return out


def gerar_ass(falas: list[tuple[str, float, float]], destino, destaque="#FFD23F", fonte="Inter Black",
              tamanho=96, margem_baixo=520, max_palavras=3, resx=1080, resy=1920):
    """falas: lista de (texto, inicio, duracao)."""
    cab = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {resx}
PlayResY: {resy}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Leg,{fonte},{tamanho},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,1,0,0,0,100,100,1,0,1,9,5,2,80,80,{margem_baixo},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    linhas = []
    cor = _cor_ass(destaque)
    for texto, ini, dur in falas:
        pals = palavras_com_tempo(texto, ini, dur)
        grupos, atual = [], []
        for item in pals:
            atual.append(item)
            if len(atual) >= max_palavras or re.search(r"[.,!?;:]$", item[0]):
                grupos.append(atual)
                atual = []
        if atual:
            grupos.append(atual)
        for g in grupos:
            for j, (p, a, b) in enumerate(g):
                partes = []
                for k, (q, _, _) in enumerate(g):
                    q = _escapar(q.upper())
                    if k == j:
                        partes.append(r"{\c" + cor + r"&\fscx118\fscy118}" + q + r"{\c&H00FFFFFF&\fscx100\fscy100}")
                    else:
                        partes.append(q)
                fim = b - 0.001  # sem sobreposicao: duas legendas ao mesmo tempo ficam empilhadas
                pop = r"{\t(0,80,\fscx104\fscy104)\t(80,160,\fscx100\fscy100)}" if j == 0 else ""
                linhas.append(f"Dialogue: 0,{_t(a)},{_t(fim)},Leg,,0,0,0,,{pop}{' '.join(partes)}")
    with open(destino, "w", encoding="utf-8") as f:
        f.write(cab + "\n".join(linhas) + "\n")


def gerar_srt(falas, destino):
    """SRT simples por fala (para subir como legenda nas plataformas, se quiser)."""
    def ts(x):
        h = int(x // 3600); m = int(x % 3600 // 60); s = int(x % 60); ms = int(round((x - int(x)) * 1000))
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    with open(destino, "w", encoding="utf-8") as f:
        for i, (t, a, d) in enumerate(falas, 1):
            f.write(f"{i}\n{ts(a)} --> {ts(a + d)}\n{t}\n\n")
