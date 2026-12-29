"""Painel de aprovacao local: python -m fabrica painel  ->  http://localhost:8765

Mostra os videos pendentes com player, roteiro e textos de cada rede, com
botoes Aprovar / Recusar (com motivo). Roda so no seu PC (127.0.0.1),
sem internet, so com a biblioteca padrao do Python.
"""
from __future__ import annotations

import html
import json
import mimetypes
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from . import fila
from .config import FILA

CSS = """
body{font-family:system-ui,Segoe UI,sans-serif;background:#16182b;color:#f4f1e8;margin:0}
header{padding:18px 28px;background:#ffcc2e;color:#111;font-weight:900;font-size:22px;border-bottom:5px solid #111}
nav a{color:#111;margin-left:18px;font-size:15px}
main{padding:24px;display:grid;grid-template-columns:repeat(auto-fill,minmax(520px,1fr));gap:24px}
.card{background:#23264a;border:4px solid #111;border-radius:16px;box-shadow:8px 8px 0 #000;padding:16px;display:flex;gap:16px}
video,img.capa{width:220px;border-radius:10px;border:3px solid #111;background:#000}
h2{margin:0 0 6px;font-size:18px}.meta{color:#b9b6c9;font-size:13px}
details{margin-top:8px}summary{cursor:pointer;font-weight:700}
pre{white-space:pre-wrap;background:#15172c;padding:8px;border-radius:8px;font-size:12px;max-height:260px;overflow:auto}
button{font-weight:900;border:3px solid #111;border-radius:10px;padding:8px 14px;cursor:pointer;box-shadow:3px 3px 0 #000}
.ok{background:#6ad15a}.no{background:#ff5a5f}.pub{background:#38d6c4}
input{padding:7px;border-radius:8px;border:2px solid #111;width:220px}
.aviso{background:#ff8a2b;color:#111;padding:4px 8px;border-radius:6px;font-weight:700;font-size:12px}
"""


def _cartao(estado: str, p: Path) -> str:
    r = json.loads((p / "roteiro.json").read_text(encoding="utf-8"))
    nome = html.escape(p.name)
    midia = (f'<video controls preload="metadata" src="/arquivo/{estado}/{nome}/video.mp4"></video>' if (p / "video.mp4").exists()
             else '<div class="aviso">sem vídeo ainda<br>rode: python -m fabrica render ' + nome + '</div>')
    falas = "\n".join(f"{i}. {c.get('fala', '')}" for i, c in enumerate(r.get("cenas", []), 1))
    postar = (p / "POSTAR.md").read_text(encoding="utf-8") if (p / "POSTAR.md").exists() else ""
    prov = '<span class="aviso">PROVISÓRIO: falta foto/link</span> ' if r.get("provisorio") else ""
    botoes = ""
    if estado == "pendentes":
        botoes = f"""<form method=post action="/acao"><input type=hidden name=id value="{nome}">
<button class=ok name=acao value=aprovar>Aprovar</button>
<input name=motivo placeholder="motivo / nota (opcional)">
<button class=no name=acao value=recusar>Recusar</button></form>"""
    elif estado == "aprovados":
        botoes = f"""<form method=post action="/acao"><input type=hidden name=id value="{nome}">
<input name=url placeholder="link do post (opcional)"><input name=plataforma placeholder="tiktok, youtube...">
<button class=pub name=acao value=publicado>Marcar publicado</button></form>"""
    st = fila.ler_status(p)
    motivo = f"<div class=meta>Nota: {html.escape(st.get('motivo') or st.get('nota') or '')}</div>" if (st.get("motivo") or st.get("nota")) else ""
    return f"""<div class=card>{midia}<div style="flex:1"><h2>{prov}{html.escape(r.get('titulo', ''))}</h2>
<div class=meta>{html.escape(r.get('canal', ''))} · {html.escape(r.get('idioma', ''))} · {nome}</div>{motivo}
<details><summary>Roteiro</summary><pre>{html.escape(falas)}</pre></details>
<details><summary>Textos para postar</summary><pre>{html.escape(postar)}</pre></details>
<div style="margin-top:10px">{botoes}</div></div></div>"""


class Handler(BaseHTTPRequestHandler):
    def _enviar(self, corpo: bytes, tipo="text/html; charset=utf-8", cod=200):
        self.send_response(cod)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.end_headers()
        self.wfile.write(corpo)

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path.startswith("/arquivo/"):
            partes = urllib.parse.unquote(u.path).split("/")[2:]
            if len(partes) != 3 or ".." in partes:
                return self._enviar(b"nao", cod=400)
            f = FILA / partes[0] / partes[1] / partes[2]
            if not f.is_file():
                return self._enviar(b"nao achei", cod=404)
            dados = f.read_bytes()
            tipo = mimetypes.guess_type(f.name)[0] or "application/octet-stream"
            faixa = self.headers.get("Range")
            if faixa and faixa.startswith("bytes="):  # permite avancar/voltar no player
                ini_s, _, fim_s = faixa[6:].partition("-")
                ini = int(ini_s or 0)
                fim = min(int(fim_s) if fim_s else len(dados) - 1, len(dados) - 1)
                parte = dados[ini:fim + 1]
                self.send_response(206)
                self.send_header("Content-Type", tipo)
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Range", f"bytes {ini}-{fim}/{len(dados)}")
                self.send_header("Content-Length", str(len(parte)))
                self.end_headers()
                self.wfile.write(parte)
                return
            return self._enviar(dados, tipo)
        estado = urllib.parse.parse_qs(u.query).get("ver", ["pendentes"])[0]
        if estado not in ("pendentes", "aprovados", "recusados", "publicados"):
            estado = "pendentes"
        itens = [(e, p) for e, p in fila.todos() if e == estado]
        cont = {e: sum(1 for x, _ in fila.todos() if x == e) for e in ("pendentes", "aprovados", "recusados", "publicados")}
        nav = "".join(f'<a href="/?ver={e}">{e} ({n})</a>' for e, n in cont.items())
        corpo = f"""<!doctype html><html lang=pt-br><meta charset=utf-8><title>Fábrica de Shorts</title><style>{CSS}</style>
<header>Fábrica de Shorts · {estado}<nav style="display:inline">{nav}</nav></header>
<main>{''.join(_cartao(e, p) for e, p in itens) or '<p>Nada aqui.</p>'}</main></html>"""
        self._enviar(corpo.encode("utf-8"))

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        dados = {k: v[0] for k, v in urllib.parse.parse_qs(self.rfile.read(n).decode("utf-8")).items()}
        acao, ident = dados.get("acao"), dados.get("id", "")
        try:
            if acao == "aprovar":
                fila.mover(ident, "aprovados", nota=dados.get("motivo", ""))
            elif acao == "recusar":
                fila.mover(ident, "recusados", motivo=dados.get("motivo", ""))
            elif acao == "publicado":
                fila.mover(ident, "publicados", plataforma=dados.get("plataforma", ""), url=dados.get("url", ""))
        except Exception as e:
            return self._enviar(f"Erro: {html.escape(str(e))}".encode(), cod=400)
        self.send_response(303)
        self.send_header("Location", "/")
        self.end_headers()

    def log_message(self, *a):
        pass


def rodar(porta=8765):
    srv = ThreadingHTTPServer(("127.0.0.1", porta), Handler)
    print(f"Painel em http://localhost:{porta}  (Ctrl+C para sair)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
