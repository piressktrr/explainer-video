#!/usr/bin/env python3
"""
explainer-video · core/audio/world_audio.py
Themed underscore ("mundo_*" BGM styles) and place/holiday sound effects, synthesized with NumPy/SciPy.
Every melody is original and only uses the scales and instruments people associate with each place.
synth_audio.py falls through to this module for any name listed in WORLD_BGM / WORLD_SFX.
"""

import functools
import math
import re
import numpy as np
from scipy import signal

SR = 48000
TAU = 2 * math.pi
NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(n):
    """'F#4' -> frequency."""
    m = re.fullmatch(r"([A-G])([#b]?)(-?\d)", n)
    midi = NOTE[m[1]] + {"#": 1, "b": -1, "": 0}[m[2]] + 12 * (int(m[3]) + 1)
    return 440.0 * 2 ** ((midi - 69) / 12)


def _t(dur):
    return np.arange(max(1, int(dur * SR))) / SR


def _band(x, lo, hi, order=2):
    return signal.sosfilt(signal.butter(order, [lo, hi], "band", fs=SR, output="sos"), x)


def _low(x, hi, order=2):
    return signal.sosfilt(signal.butter(order, hi, "low", fs=SR, output="sos"), x)


def _high(x, lo, order=2):
    return signal.sosfilt(signal.butter(order, lo, "high", fs=SR, output="sos"), x)


def _edge(x, a=0.006, r=0.03):
    n = len(x); a = min(n // 2, max(1, int(a * SR))); r = min(n // 2, max(1, int(r * SR)))
    x = x.copy(); x[:a] *= np.linspace(0, 1, a); x[n - r:] *= np.linspace(1, 0, r)
    return x


def _noise(n, seed=1):
    return np.random.default_rng(seed).standard_normal(n)


# ---------- instruments: f(freq, seconds) -> mono array around +-1 ----------
def _pluck(f, dur, bright, loss):
    p = SR / f; n = int(p - 0.3); fr = p - n; c = min(0.85, max(0.15, fr if fr <= 1 else 0.85))
    x = np.zeros(max(int(dur * SR), n + 8)); x[:n] = _low(_noise(n + 400, int(f)), bright)[400:]
    a = np.zeros(n + 2); a[0] = 1; a[n] = -loss * (1 - c); a[n + 1] = -loss * c
    y = signal.lfilter([1.0], a, x); y -= y.mean()
    return _edge(y / (np.max(np.abs(y)) + 1e-9), 0.001, 0.06)


def banjo(f, d): return _pluck(f, max(d, 0.5), 9000, 0.985)
def guitar(f, d): return _pluck(f, max(d, 1.2), 3600, 0.995)
def harp(f, d): return _pluck(f, max(d, 1.6), 2600, 0.997)
def koto(f, d):
    y = _pluck(f, max(d, 1.4), 7000, 0.995); return y
def sitar(f, d):
    y = _pluck(f, max(d, 1.5), 9000, 0.997); return _edge(np.tanh(y * 3.2) * 0.6 + _high(np.tanh(y * 9), 2400) * 0.22, 0.001, 0.1)
def cravo(f, d):
    y = _pluck(f, max(d, 0.8), 11000, 0.992); u = _pluck(f * 2, max(d, 0.8), 11000, 0.99)[: len(y)]; return y * 0.7 + np.pad(u, (0, len(y) - len(u))) * 0.35


def _harm(f, d, amps, vib=0.0, vf=5.4, det=0.0):
    t = _t(d); ph = TAU * f * (1 + det) * t + (vib * f / vf) * np.sin(TAU * vf * t) * np.clip(t * 4, 0, 1)
    return sum(a * np.sin((i + 1) * ph) for i, a in enumerate(amps) if (i + 1) * f < 15000)


def violino(f, d): return _edge(_harm(f, d, [1, .62, .5, .32, .28, .16, .12, .08], 0.006) * 0.42, 0.05, 0.07)
def acordeon(f, d): return _edge((_harm(f, d, [1, .5, .6, .3, .3, .18, .12]) + _harm(f, d, [1, .5, .6, .3, .3, .18], det=0.006)) * 0.25, 0.035, 0.06)
def flauta(f, d): return _edge(_harm(f, d, [1, .22, .08, .03], 0.007, 5) * 0.75 + _band(_noise(len(_t(d)), 3), f * 0.9, min(f * 3, 12000)) * 0.09, 0.04, 0.06)
def apito(f, d): return _edge(_harm(f, d, [1, .12, .1], 0.004, 6) * 0.75, 0.012, 0.03)
def pan(f, d): return _edge((_harm(f, d, [1, .1, .24, .05], 0.004, 5) * 0.7 + _band(_noise(len(_t(d)), 5), f * 0.8, min(f * 4, 12000)) * 0.24) * (0.55 + 0.45 * np.exp(-_t(d) * 5)), 0.03, 0.08)
def shaku(f, d): return _edge(_harm(f, d, [1, .3, .1, .04], 0.012, 4.6) * 0.65 + _band(_noise(len(_t(d)), 7), f * 0.8, min(f * 5, 12000)) * 0.13, 0.09, 0.14)
def metal(f, d): return _edge(np.tanh(_low(_harm(f, d, [1, .8, .7, .55, .42, .3, .2, .14], 0.005), 3400) * 0.8) * 0.6, 0.025, 0.05)
def tuba(f, d): return _edge(np.tanh(_low(_harm(f, d, [1, .6, .35, .18, .08]), 900) * 0.9) * 0.8, 0.02, 0.06)
def baixo(f, d): return _edge(_harm(f, max(d, .5), [1, .35, .1]) * np.exp(-_t(max(d, .5)) * 3.5) * 0.8, 0.004, 0.05)
def orgao(f, d): return _edge(_harm(f, d, [1, .7, .15, .5, 0, .2, 0, .25], 0.002, 6) * 0.38, 0.04, 0.1)
def teremim(f, d): return _edge(_harm(f, d, [1, .18, .06], 0.022, 6) * 0.65, 0.09, 0.12)
def marimba(f, d):
    t = _t(max(d, 0.7)); return _edge(np.sin(TAU * f * t) * np.exp(-t * 6.5) + 0.35 * np.sin(TAU * 3.93 * f * t) * np.exp(-t * 20), 0.002, 0.05) * 0.85
def caixinha(f, d):
    t = _t(1.6); return _edge(np.sin(TAU * f * t) * np.exp(-t * 3.4) + 0.4 * np.sin(TAU * 2.76 * f * t) * np.exp(-t * 7), 0.001, 0.1) * 0.7
def sino(f, d=3):
    t = _t(3.2); return _edge(sum(a * np.sin(TAU * f * r * t) * np.exp(-t * k) for r, a, k in [(0.5, .5, .9), (1, 1, 1.3), (1.19, .55, 1.8), (1.5, .4, 2.2), (2, .5, 2.8), (2.74, .25, 4), (3.76, .15, 6)]), 0.002, 0.3) * 0.4
def drone(f, d): return _edge(_harm(f, d, [1, .55, .42, .3, .24, .18, .12], 0) * (0.75 + 0.25 * np.sin(TAU * 1.5 * _t(d))) * 0.3, 0.2, 0.25)
def pad(f, d): return _edge((_harm(f, d, [1, .2, .08]) + _harm(f, d, [1, .2], det=0.004)) * 0.36, 0.25, 0.3)


# ---------- percussion: one letter each ----------
def _drum(f0, f1, k, dec, nz=0.0, lo=300, hi=3000, dur=0.5, seed=2):
    t = _t(dur); y = np.sin(TAU * np.cumsum(f1 + (f0 - f1) * np.exp(-t * k)) / SR) * np.exp(-t * dec)
    return _edge(y + (nz * _band(_noise(len(t), seed), lo, hi) * np.exp(-t * dec * 2.2) if nz else 0), 0.001, 0.03)


def _hit(lo, hi, dec, dur=0.12, seed=4):
    t = _t(dur); y = _band(_noise(len(t), seed), lo, hi) * np.exp(-t * dec); return _edge(y / (np.max(np.abs(y)) + 1e-9), 0.001, 0.02)


@functools.lru_cache(None)
def perc(c):
    if c == "B": return _drum(110, 52, 28, 7.5, dur=0.6)                    # bumbo
    if c == "b": return _drum(150, 88, 26, 12, 0.25)                        # bodhran / bombo leve
    if c == "T": return _drum(120, 62, 20, 4.2, 0.35, 150, 1200, 1.0)       # taiko
    if c == "S": return _hit(900, 7000, 17, 0.24) * 0.8                     # caixa
    if c == "s": return _hit(1500, 8000, 40, 0.09) * 0.45                   # caixa fraca
    if c == "h": return _hit(6000, 14000, 60, 0.07) * 0.35                  # chocalho
    if c == "p": return (_hit(900, 3800, 55, 0.1, 6) + np.roll(_hit(900, 3800, 55, 0.1, 8), 500) * 0.7) * 0.6  # palma
    if c == "k": return _drum(1000, 850, 30, 45, dur=0.12) * 0.55           # madeira / tac
    if c == "D": return _drum(210, 96, 9, 6, dur=0.5) * 0.9                 # tabla grave
    if c == "n": return (_drum(420, 392, 20, 12, dur=0.3) + 0.3 * _drum(800, 784, 20, 18, dur=0.3)) * 0.5  # tabla aguda
    if c == "z": return _edge(sum(np.sin(TAU * f * _t(0.9)) for f in (3150, 4270, 5830)) * np.exp(-_t(0.9) * 5) * 0.13, 0.001, 0.1)  # pratinho de dedo
    if c == "g": return _edge(sum(a * np.sin(TAU * f * _t(2.6)) for f, a in ((98, 1), (147, .5), (213, .4), (331, .25))) * np.exp(-_t(2.6) * 1.5) * 0.5, 0.02, 0.3)  # gongo
    return np.zeros(8)


# ---------- themes ----------
# mel: "NOTE:beats" (R = rest). chords: one per bar, lowest note = bass. acc(beat pattern): 0 = bass, 1.. = chord tones, x = whole chord.
WORLD_BGM = {
    "mundo_caipira": dict(bpm=112, bar=4, lead=banjo, comp=guitar, g=(.42, .22), chords=["G2 B3 D4 G4", "C3 C4 E4 G4", "G2 B3 D4 G4", "D3 A3 D4 F#4"],
        mel="G4:.5 A4:.5 B4:.5 D5:.5 B4:.5 G4:.5 A4:1 C5:.5 E5:.5 G5:.5 E5:.5 D5:.5 C5:.5 A4:1 B4:.5 D5:.5 G5:.5 D5:.5 B4:.5 A4:.5 G4:1 F#4:.5 A4:.5 D5:.5 C5:.5 A4:.5 F#4:.5 D4:1", acc="0 x 2 x", perc="B.k.S.k."),
    "mundo_irlanda": dict(bpm=172, bar=3, lead=apito, comp=harp, g=(.3, .3), chords=["D3 A3 D4 F#4", "G2 B3 D4 G4", "D3 A3 D4 F#4", "A2 C#4 E4 A4", "D3 A3 D4 F#4", "G2 B3 D4 G4", "A2 C#4 E4 A4", "D3 A3 D4 F#4"],
        mel="D5:1 F#5:.5 A5:.5 F#5:1 G5:1 B5:.5 A5:.5 G5:1 F#5:1 D5:.5 E5:.5 F#5:1 E5:1 C#5:1 A4:1 D5:1 F#5:.5 A5:.5 D6:1 B5:1 G5:.5 A5:.5 B5:1 A5:1 G5:.5 F#5:.5 E5:1 D5:2 R:1", acc="0 2 3", perc="B..b.b"),
    "mundo_india": dict(bpm=100, bar=4, lead=sitar, comp=None, g=(.4, .2), drone=["C3", "G3"], chords=["C3"] * 4,
        mel="C5:1 Db5:.5 E5:.5 F5:1 E5:1 G5:.5 F5:.5 E5:.5 Db5:.5 C5:2 G4:.5 Ab4:.5 B4:.5 C5:.5 Db5:1 E5:1 F5:.5 E5:.5 Db5:.5 C5:.5 B4:1 C5:1", perc="D.nnD.n.D.nnDnn."),
    "mundo_franca": dict(bpm=168, bar=3, lead=acordeon, comp=guitar, g=(.32, .22), chords=["A2 A3 C4 E4", "A2 A3 C4 E4", "D3 A3 D4 F4", "D3 A3 D4 F4", "E3 B3 D4 G#4", "E3 B3 D4 G#4", "A2 A3 C4 E4", "E3 B3 D4 G#4"],
        mel="E5:1.5 D#5:.5 E5:1 C5:2 A4:1 F5:1.5 E5:.5 F5:1 D5:2 A4:1 G#5:1 F5:1 D5:1 B4:1 E5:1 D5:1 C5:1.5 B4:.5 C5:1 B4:2 R:1", acc="0 x x", perc="B.h.h."),
    "mundo_suecia": dict(bpm=138, bar=3, lead=violino, comp=guitar, g=(.3, .24), chords=["D3 A3 D4 F#4", "A2 A3 C#4 E4", "D3 A3 D4 F#4", "G2 B3 D4 G4", "D3 A3 D4 F#4", "E3 B3 E4 G4", "A2 A3 C#4 E4", "D3 A3 D4 F#4"],
        mel="A4:.5 D5:.5 F#5:1 E5:.5 D5:.5 C#5:1 E5:1 A4:1 D5:.5 F#5:.5 A5:1 F#5:1 G5:1 F#5:.5 E5:.5 D5:1 F#5:1 A5:.5 G5:.5 F#5:1 G5:.5 F#5:.5 E5:1 B4:1 C#5:.5 E5:.5 D5:.5 C#5:.5 A4:1 D5:3", acc="0 x x", perc="b...b."),
    "mundo_andes": dict(bpm=104, bar=4, lead=pan, comp=guitar, g=(.4, .24), chords=["A2 E3 A3 C4", "C3 G3 C4 E4", "G2 D3 G3 B3", "A2 E3 A3 C4"],
        mel="A4:.5 C5:.5 D5:.5 E5:1 D5:.5 C5:1 G5:1 E5:.5 D5:.5 C5:1 E5:1 D5:.5 E5:.5 D5:.5 C5:.5 A4:1 G4:1 A4:1.5 C5:.5 A4:2", acc="0 x 2 x", perc="B..bB.b."),
    "mundo_marcha": dict(bpm=116, bar=4, lead=apito, comp=tuba, g=(.28, .36), chords=["C3 E4 G4 C5", "F2 C4 F4 A4", "G2 D4 G4 B4", "C3 E4 G4 C5"],
        mel="G5:.75 G5:.25 C6:1 E6:.5 D6:.5 C6:1 A5:.75 B5:.25 C6:1 A5:1 F5:1 G5:.5 B5:.5 D6:1 B5:.5 A5:.5 G5:1 C6:1 G5:.5 E5:.5 C5:2", acc="0 r 2 r", perc="S.ssS.ssS.S.Ssss"),
    "mundo_japao": dict(bpm=76, bar=4, lead=koto, comp=None, g=(.42, .25), second=(shaku, .2, "R:4 A4:2 Bb4:2 R:4 E5:2 D5:1 Bb4:1"), chords=["D3", "A2", "D3", "E3"],
        mel="D5:.5 Eb5:.5 G5:1 A5:1 Bb5:1 A5:.5 G5:.5 Eb5:1 D5:2 A4:.5 Bb4:.5 D5:1 Eb5:1 D5:1 Bb4:.5 A4:.5 G4:1 A4:2", acc="0 . . .", perc="T.......k......."),
    "mundo_espanha": dict(bpm=126, bar=4, lead=guitar, comp=guitar, g=(.5, .24), chords=["A2 A3 C4 E4", "G2 G3 B3 D4", "F2 F3 A3 C4", "E2 G#3 B3 E4"],
        mel="E5:.5 F5:.5 E5:.5 C5:.5 A4:1 C5:1 D5:.5 E5:.5 D5:.5 B4:.5 G4:1 B4:1 C5:.5 D5:.5 C5:.5 A4:.5 F4:1 A4:1 G#4:.5 B4:.5 E5:.5 D5:.5 C5:.5 B4:.5 G#4:1", acc="0 x x x", perc="p.pp.pp."),
    "mundo_baviera": dict(bpm=122, bar=4, lead=acordeon, comp=tuba, g=(.3, .42), chords=["F2 A3 C4 F4", "C3 G3 Bb3 E4", "C3 G3 Bb3 E4", "F2 A3 C4 F4"],
        mel="C5:.5 F5:.5 A5:1 F5:.5 A5:.5 G5:1 E5:.5 G5:.5 Bb5:1 G5:.5 E5:.5 C5:1 D5:.5 E5:.5 G5:1 Bb5:.5 A5:.5 G5:1 F5:1 A5:1 F5:2", acc="0 r 2 r", perc="B.S.B.S."),
    "mundo_assombrado": dict(bpm=92, bar=4, lead=caixinha, comp=orgao, g=(.4, .16), second=(teremim, .11, "R:8 E5:2 F5:2 D#5:4"), chords=["A2 A3 C4 E4", "F2 A3 C4 F4", "D3 A3 D4 F4", "E3 G#3 B3 E4"],
        mel="A5:.5 E5:.5 C5:.5 E5:.5 G#5:.5 E5:.5 A5:1 F5:.5 C5:.5 A4:.5 C5:.5 E5:.5 C5:.5 F5:1 D5:.5 A4:.5 F4:.5 A4:.5 C#5:.5 A4:.5 D5:1 E5:.5 B4:.5 G#4:.5 B4:.5 D#5:.5 B4:.5 E5:1", acc="X . . .", perc="b.......b..k...."),
    "mundo_mexico": dict(bpm=176, bar=3, lead=metal, comp=guitar, g=(.26, .3), thirds=True, chords=["D3 A3 D4 F#4", "D3 A3 D4 F#4", "A2 A3 C#4 G4", "A2 A3 C#4 G4", "A2 A3 C#4 G4", "A2 A3 C#4 G4", "D3 A3 D4 F#4", "D3 A3 D4 F#4"],
        mel="A4:1 D5:1 F#5:1 A5:2 F#5:1 G5:1.5 F#5:.5 E5:1 C#5:2 R:1 E5:1 G5:1 E5:1 C#5:1 A4:1 B4:1 D5:3 R:3", acc="0 x x", perc="B.h.h."),
    "mundo_inglaterra": dict(bpm=104, bar=4, lead=cravo, comp=cravo, g=(.36, .15), chords=["D3 A3 D4 F4", "A2 A3 C#4 E4", "Bb2 Bb3 D4 F4", "A2 A3 C#4 E4"],
        mel="D5:.5 E5:.5 F5:.5 D5:.5 A5:1 F5:1 E5:.5 C#5:.5 A4:.5 C#5:.5 E5:1 G5:1 F5:.5 D5:.5 Bb4:.5 D5:.5 F5:1 E5:.5 D5:.5 C#5:.5 E5:.5 G5:.5 E5:.5 A4:2", acc="0 2 3 2", perc="b..sb.ss"),
    "mundo_tailandia": dict(bpm=92, bar=4, lead=marimba, comp=None, g=(.5, .2), second=(flauta, .16, "G5:3 E5:1 D5:2 C5:2 A4:3 C5:1 D5:4"), chords=["C3 G3", "A2 E3", "F2 C3", "G2 D3"],
        mel="C5:.5 E5:.5 G5:.5 E5:.5 A5:.5 G5:.5 E5:1 A4:.5 C5:.5 E5:.5 C5:.5 D5:.5 E5:.5 C5:1 A4:.5 C5:.5 D5:.5 F5:.5 A5:.5 G5:.5 F5:1 G5:.5 D5:.5 B4:.5 D5:.5 G4:.5 A4:.5 D5:1", acc="0 . 1 .", perc="z...h...z...h.g."),
    "mundo_colheita": dict(bpm=96, bar=4, lead=violino, comp=guitar, g=(.22, .34), chords=["C3 G3 C4 E4", "G2 G3 B3 D4", "A2 A3 C4 E4", "F2 A3 C4 F4"],
        mel="E5:1 G5:.5 E5:.5 C5:2 D5:1 B4:.5 D5:.5 G4:2 C5:1 E5:.5 D5:.5 C5:1 A4:1 A4:1 C5:.5 D5:.5 F5:1 E5:.5 D5:.5", acc="0 2 3 2", perc="b..hs..h"),
}


def _parse(m):
    out, b = [], 0.0
    for tok in m.split():
        n, d = tok.split(":"); d = float(d)
        if n != "R": out.append((b, n, d))
        b += d
    return out, b


def world_bgm(style, duration):
    th = WORLD_BGM[style]; beat = 60.0 / th["bpm"]; bars = th["chords"]; L = len(bars) * th["bar"]; nloop = int(round(L * beat * SR))
    buf = np.zeros((nloop, 2)); cache = {}

    def put(x, b, g, p=0.0):  # wraps around, so the loop has no seam
        i = (int(b * beat * SR) + np.arange(len(x))) % nloop; a = (p + 1) * math.pi / 4
        np.add.at(buf[:, 0], i, x * g * math.cos(a)); np.add.at(buf[:, 1], i, x * g * math.sin(a))

    def note(inst, n, d):
        k = (inst, n, d)
        if k not in cache: cache[k] = inst(hz(n), d * beat)
        return cache[k]

    def line(inst, mel, g, p):
        notes, tot = _parse(mel)
        for rep in range(max(1, round(L / tot))):
            for b, n, d in notes:
                put(note(inst, n, d * 0.96), rep * tot + b, g, p)
                if th.get("thirds") and inst is th["lead"]:
                    put(inst(hz(n) * 2 ** (-(4 if n[0] in "FAC" else 3) / 12), d * 0.96 * beat), rep * tot + b, g * 0.6, -p)

    gl, gc = th["g"]
    line(th["lead"], th["mel"], gl, 0.18)
    if "second" in th: line(th["second"][0], th["second"][2], th["second"][1], -0.3)
    for n in th.get("drone", []):
        for i in range(len(bars)): put(note(drone, n, th["bar"] + 0.4), i * th["bar"], 0.2, 0.0)
    for i, ch in enumerate(bars):
        ns = ch.split()
        for j, a in enumerate(th.get("acc", "").split()):
            b = i * th["bar"] + j; comp = th["comp"]
            if a == ".": continue
            if a == "0": put(note(tuba if comp is tuba else baixo, ns[0], 0.9), b, gc * 1.15, -0.05)
            elif a in "xXr":
                for n in ns[1:]: put(note({"r": acordeon}.get(a, comp), n, 3.8 if a == "X" else 0.45 if a == "r" else 0.9), b, gc * (0.42 if a != "r" else 0.3), -0.3)
            elif comp or a.isdigit(): put(note(comp or baixo, ns[min(int(a), len(ns) - 1)], 0.95), b, gc * 0.8, -0.25)
        st = th["bar"] / len(th["perc"])
        for j, c in enumerate(th["perc"]):
            if c != ".": put(perc(c), i * th["bar"] + j * st, {"g": .3, "z": .25, "T": .5, "B": .42}.get(c, .3), 0.1 if j % 2 else -0.1)
    # small room, then clear a little space around the voice (1-4 kHz)
    n = int(0.5 * SR); ir = _noise(n, 12) * np.exp(-np.arange(n) / SR * 9); ir /= math.sqrt(np.sum(ir ** 2))
    b, a = signal.butter(1, [1100, 4200], "band", fs=SR); out = np.zeros_like(buf)
    for c in (0, 1):
        dry = np.concatenate([buf[-n:, c], buf[:, c]]); wet = dry + 0.16 * signal.fftconvolve(dry, np.roll(ir, 311 * c))[: len(dry)]
        out[:, c] = (wet - 0.35 * signal.lfilter(b, a, wet))[n:]
    out *= 0.115 / (np.sqrt(np.mean(out ** 2)) + 1e-9); out = np.tanh(out * 1.2) / 1.2
    N = max(1, int(duration * SR)); y = np.tile(out, (N // nloop + 1, 1))[:N]
    fi, fo = min(int(0.3 * SR), N // 4), min(int(1.1 * SR), N // 3); y[:fi] *= np.linspace(0, 1, fi)[:, None]; y[N - fo:] *= np.linspace(1, 0, fo)[:, None]
    return y


# ---------- place and holiday effects ----------
def _seq(dur, items):
    y = np.zeros(int(dur * SR))
    for t0, x in items:
        i = int(t0 * SR); m = min(len(x), len(y) - i)
        if m > 0: y[i:i + m] += x[:m]
    return y


def _voices(dur, seed, n=26, base=(180, 420), rise=0.0):
    """Crowd: many vowel-like voices with their own pitch and swell."""
    r = np.random.default_rng(seed); t = _t(dur); y = np.zeros(len(t))
    for _ in range(n):
        f = r.uniform(*base) * (1 + rise * np.clip(t / dur, 0, 1)) * (1 + 0.02 * np.sin(TAU * r.uniform(3, 7) * t + r.uniform(0, 6)))
        y += signal.sawtooth(TAU * np.cumsum(f) / SR + r.uniform(0, 6)) * np.clip(np.sin(math.pi * np.clip(t / dur * r.uniform(.9, 1.4) - r.uniform(0, .2), 0, 1)), 0, 1)
    return _band(y, 500, 1500) + 0.7 * _band(y, 2200, 3200) + 0.25 * _band(_noise(len(t), seed), 800, 5000) * n ** 0.5 * np.sin(math.pi * t / dur)


def _claps(dur, seed, rate=60):
    r = np.random.default_rng(seed); c = perc("p"); return _seq(dur, [(r.uniform(0, dur - 0.1), c * r.uniform(.2, 1)) for _ in range(int(dur * rate))]) * np.sin(math.pi * np.linspace(0, 1, int(dur * SR))) ** 0.5


def _chirp(f0, f1, d, p=1.0):
    t = _t(d); return _edge(np.sin(TAU * np.cumsum(f0 + (f1 - f0) * (t / d) ** p) / SR), 0.008, 0.02)


def _boom(seed, far=0.0):
    t = _t(2.2); r = _noise(len(t), seed); b = _drum(95, 38, 14, 3.6, dur=2.2) + _low(r, 260) * np.exp(-t * 4) * 3
    g = np.random.default_rng(seed); crk = _seq(2.2, [(0.25 + g.uniform(0, 1.2), _hit(1800, 9000, 90, 0.04, int(g.integers(99))) * g.uniform(.05, .3)) for _ in range(46)])[: len(t)]
    return b + crk * (1 - far)


def _murmur(dur, s): return _voices(dur, s, 18, (110, 240)) * (0.7 + 0.3 * np.sin(TAU * 0.7 * _t(dur)))


WORLD_SFX = {
    "aplauso": lambda s: _claps(2.2, s) + 0.02 * _voices(2.2, s),
    "torcida": lambda s: _voices(1.9, s, 30, (220, 480), 0.35) + 6 * _claps(1.9, s, 40),
    "multidao": lambda s: _murmur(5.0, s),
    "marmota": lambda s: _seq(0.8, [(i * 0.19, _chirp(1500, 2500, 0.11, 0.6) + 0.3 * _chirp(3000, 5000, 0.11, 0.6)) for i in range(4)]),
    "vento": lambda s: _band(_noise(int(3.5 * SR), s), 250, 900) * (0.55 + 0.45 * np.sin(TAU * 0.45 * _t(3.5) + 1)) * np.sin(math.pi * _t(3.5) / 3.5),
    "passaros": lambda s: _seq(3.0, [(t0 + k * 0.13, _chirp(f, f * 1.35, 0.08) * 0.6) for t0, f, n in ((0, 2900, 4), (.8, 3700, 3), (1.4, 2600, 5), (2.3, 3400, 4)) for k in range(n)]),
    "despertador": lambda s: _seq(1.2, [(i * 0.045, sino(1900)[:2400] * np.linspace(1, 0, 2400)) for i in range(24)]),
    "harpa": lambda s: _seq(2.4, [(i * 0.065, harp(hz(n), 1.4) * 0.7) for i, n in enumerate("D4 F#4 A4 B4 D5 F#5 A5 B5 D6 F#6".split())]),
    "splash": lambda s: _seq(1.1, [(0, _band(_noise(int(.9 * SR), s), 400, 5200) * np.exp(-_t(.9) * 5)), (0, _drum(260, 90, 14, 10) * 1.2)] + [(0.18 + i * 0.09, _chirp(500 + 170 * (i * 3 % 5), 1300, 0.05) * 0.35) for i in range(8)]),
    "agua": lambda s: _band(_noise(int(4 * SR), s), 350, 1900) * (0.6 + 0.4 * np.sin(TAU * 0.6 * _t(4))) + _seq(4, [(i * 0.17 % 3.9, _chirp(420 + (i * 137) % 500, 900 + (i * 91) % 700, 0.06) * 0.35) for i in range(30)])[: 4 * SR],
    "fogo": lambda s: _low(_noise(4 * SR, s), 420) * 0.9 + _seq(4, [(float(x), _hit(1200, 9000, 160, 0.03, i) * (0.3 + (i % 5) * .15)) for i, x in enumerate(np.random.default_rng(s).uniform(0, 3.9, 70))])[: 4 * SR],
    "tabla": lambda s: _seq(1.6, [(i * 0.11, perc(c)) for i, c in enumerate("DnnDnnDnDnnD") if c != "."]),
    "sitar": lambda s: _seq(2.6, [(i * 0.09, sitar(hz(n), 1.6) * 0.8) for i, n in enumerate("C4 E4 F4 G4 B4 C5 E5".split())]),
    "po": lambda s: _band(_noise(int(.8 * SR), s), 300, 3000) * np.exp(-_t(.8) * 6) + 0.8 * np.pad(_drum(180, 70, 20, 12), (0, int(.8 * SR) - int(.5 * SR))),
    "violino_susto": lambda s: _seq(1.5, [(i * 0.24, violino(f, 0.2) + violino(f * 1.06, 0.2)) for i in range(5) for f in (1318, 1396)]),
    "tada": lambda s: _seq(1.6, [(t0, metal(hz(n), d)) for t0, d in ((0, .14), (.17, 1.2)) for n in ("C4", "E4", "G4", "C5")]),
    "sapo": lambda s: _seq(1.2, [(t0, signal.sawtooth(TAU * 95 * _t(.26)) * (0.5 + 0.5 * signal.square(TAU * 38 * _t(.26))) * np.sin(math.pi * _t(.26) / .26)) for t0 in (0, .34, .78)]),
    "flauta_pan": lambda s: _seq(2.2, [(t0, pan(hz(n), d)) for t0, n, d in ((0, "E5", .35), (.36, "G5", .3), (.68, "A5", 1.3))]),
    "concha": lambda s: _edge(_low(_harm(196, 2.0, [1, .7, .5, .3, .15], 0.004), 1500), 0.25, 0.4),
    "sino_grande": lambda s: sino(196),
    "sino_pequeno": lambda s: sino(784),
    "relogio_torre": lambda s: _seq(4.2, [(0, sino(165)), (1.0, sino(165))]),
    "rufar": lambda s: _seq(1.5, [(i * 0.042, perc("s") * (0.5 + i / 34)) for i in range(33)] + [(1.4, perc("S") * 1.8)]),
    "pena": lambda s: _seq(1.3, [(i * 0.2, _band(_noise(int(.15 * SR), s + i), 2400, 8000) * np.sin(math.pi * _t(.15) / .15)) for i in range(6)]),
    "fogos": lambda s: _seq(3.0, [(0, _chirp(500, 1700, 0.55, 1.4) * np.linspace(.05, .3, int(.55 * SR))), (0.6, _boom(s))]),
    "explosao": lambda s: np.tanh(_boom(s, 1) * 1.6),
    "taiko": lambda s: _seq(1.9, [(t0, perc("T") * g) for t0, g in ((0, 1), (.3, .6), (.45, .6), (.75, 1.1))]),
    "koto": lambda s: _seq(2.6, [(i * 0.075, koto(hz(n), 1.5) * 0.75) for i, n in enumerate("D4 Eb4 G4 A4 Bb4 D5 Eb5 G5 A5 D6".split())]),
    "brilho": lambda s: _seq(1.8, [(i * 0.07, caixinha(hz(n), 1) * 0.5) for i, n in enumerate("C6 E6 G6 B6 D7 G6 C7 E7".split())])
    , "grilos": lambda s: _seq(3.6, [(b * 0.6 + k * 0.05, _chirp(4300, 4350, 0.03) * 0.5) for b in range(6) for k in range(5)]),
    "tomate": lambda s: _seq(0.6, [(0, _drum(230, 70, 24, 16)), (0.01, _band(_noise(int(.4 * SR), s), 250, 1800) * np.exp(-_t(.4) * 13) * 1.6), (.07, _chirp(300, 160, .09) * .4)]),
    "palmas": lambda s: _seq(1.5, [(t0, perc("p") * 1.4) for t0 in (0, .24, .36, .6, .84, .96, 1.2)]),
    "ole": lambda s: _voices(1.3, s, 34, (200, 420), 0.18) + 3 * _claps(1.3, s, 14),
    "rasgueado": lambda s: _seq(1.8, [(r * 0.28 + i * 0.012, guitar(hz(n), 1.2) * 0.45) for r in range(3) for i, n in enumerate(["E3 B3 E4 G#4 B4 E5", "F3 C4 F4 A4 C5 F5", "E3 B3 E4 G#4 B4 E5"][r].split())]),
    "canhao": lambda s: np.tanh(_drum(130, 34, 11, 2.6, 2.4, 60, 500, 1.8) * 1.5),
    "brinde": lambda s: _seq(1.2, [(0, sum(np.sin(TAU * f * _t(1)) * np.exp(-_t(1) * k) for f, k in ((2230, 6), (3410, 8), (5120, 11)))), (0.02, _drum(420, 250, 30, 28) * .7), (.09, np.sin(TAU * 2480 * _t(.8)) * np.exp(-_t(.8) * 7) * .7)]),
    "cavalo": lambda s: _seq(1.9, [(b * 0.44 + o, _drum(330, 190, 40, 30, 0.6, 500, 2500, 0.2) * g) for b in range(4) for o, g in ((0, .7), (.11, .8), (.22, 1))]),
    "tuba": lambda s: _seq(1.6, [(i * 0.38, tuba(hz(n), .32)) for i, n in enumerate("F2 C3 F2 C3".split())]),
    "uivo": lambda s: _edge(_harm(1, 2.4, [0]) + sum(a * np.sin(k * TAU * np.cumsum(330 + 260 * np.sin(math.pi * np.clip(_t(2.4) / 2.4, 0, 1)) ** .6 + 5 * np.sin(TAU * 5 * _t(2.4))) / SR) for k, a in ((1, 1), (2, .35), (3, .12))), 0.2, 0.5),
    "coruja": lambda s: _seq(1.7, [(t0, flauta(f, d) * np.sin(math.pi * _t(d) / d)[: int(d * SR)]) for t0, f, d in ((0, 390, .22), (.36, 390, .16), (.6, 370, .7))]),
    "porta": lambda s: _edge(_band(signal.sawtooth(TAU * np.cumsum(70 + 60 * np.sin(TAU * .8 * _t(1.5)) ** 2 + 22 * np.sin(TAU * 7 * _t(1.5))) / SR), 500, 2600), 0.1, 0.2),
    "trovao": lambda s: _low(_noise(int(2.8 * SR), s), 210, 3) * np.exp(-_t(2.8) * 1.3) * (0.6 + 0.4 * np.sin(TAU * 3.1 * _t(2.8))) + _pad_to(_hit(200, 5000, 16, .35, s) * 0.12, 2.8),
    "trompete": lambda s: _seq(1.9, [(t0, metal(hz(a), d) + 0.7 * metal(hz(b), d)) for t0, d, a, b in ((0, .2, "D5", "F#4"), (.22, .2, "D5", "F#4"), (.44, .2, "F#5", "A4"), (.68, 1.0, "A5", "D5"))]),
    "ossos": lambda s: _seq(1.0, [(i * 0.075, marimba(f, .3)[:9000] * np.exp(-_t(9000 / SR + .0001)[:9000] * 14)) for i, f in enumerate((880, 1100, 760, 1240, 980, 1320, 820, 1480, 1100, 1660))]),
    "chave": lambda s: _seq(0.9, [(t0, np.sin(TAU * f * _t(.3)) * np.exp(-_t(.3) * 22)) for t0, f in ((0, 3100), (.05, 4200), (.12, 3500), (.4, 1500), (.44, 900))]),
    "gongo": lambda s: perc("g") * 1.4,
    "ranat": lambda s: _seq(1.5, [(i * 0.07, marimba(hz(n), .6)) for i, n in enumerate("C5 D5 E5 G5 A5 C6 D6 E6 G6".split())]),
    "sinos_vento": lambda s: _seq(2.2, [(i * 0.13, caixinha(f, 1) * 0.45) for i, f in enumerate((1568, 2093, 1760, 2637, 2349, 1976, 3136))]),
    "peru": lambda s: _seq(1.0, [(i * 0.055, signal.sawtooth(TAU * np.cumsum(np.linspace(900 - i * 18, 520, int(.045 * SR))) / SR) * np.sin(math.pi * np.linspace(0, 1, int(.045 * SR)))) for i in range(13)]),
    "navio": lambda s: _seq(2.2, [(0, _band(_noise(int(2.1 * SR), s), 180, 900) * (0.5 + .5 * np.sin(TAU * .5 * _t(2.1)))), (.5, sino(587)[: int(1.4 * SR)] * .8)]),
    "panela": lambda s: _seq(1.3, [(i * 0.09, _chirp(260 + (i * 73) % 190, 520 + (i * 57) % 200, 0.07) * .6) for i in range(12)]),
    "mastiga": lambda s: _seq(0.9, [(i * 0.25, _band(_noise(int(.13 * SR), s + i), 700, 5000) * np.exp(-_t(.13) * 22)) for i in range(3)]),
}


def _pad_to(x, dur): return np.pad(x, (0, max(0, int(dur * SR) - len(x))))[: int(dur * SR)]


def world_sfx(kind, seed=42, pan_=0.0):
    y = WORLD_SFX[kind](seed); y = _edge(y, 0.002, min(0.25, len(y) / SR * 0.2)); y = y / (np.max(np.abs(y)) + 1e-9) * 0.42
    a = (np.clip(pan_, -1, 1) + 1) * math.pi / 4
    return np.stack([y * math.cos(a), y * math.sin(a)], axis=-1)
