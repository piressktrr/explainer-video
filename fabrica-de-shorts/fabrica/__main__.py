"""Linha de comando da Fabrica de Shorts.  Ajuda: python -m fabrica -h"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import fila
from .config import FILA, RAIZ, canais, canal, config

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass


def cmd_status(a):
    itens = fila.todos()
    for e in ("pendentes", "aprovados", "recusados", "publicados"):
        lista = [p for x, p in itens if x == e]
        print(f"\n{e.upper()} ({len(lista)})")
        for p in lista:
            r = json.loads((p / "roteiro.json").read_text(encoding="utf-8"))
            video = "video ok" if (p / "video.mp4").exists() else "sem video"
            prov = " · PROVISORIO" if r.get("provisorio") else ""
            print(f"  - {p.name}  [{video}{prov}]  {r.get('titulo', '')}")


def cmd_validar(a):
    alvos = [p for _, p in fila.todos()] if a.id == "todos" else [fila.achar(a.id)[1]]
    ruim = 0
    for p in alvos:
        erros = fila.validar(json.loads((p / "roteiro.json").read_text(encoding="utf-8")))
        print(("OK   " if not erros else "ERRO ") + p.name)
        for e in erros:
            print("     - " + e)
        ruim += bool(erros)
    sys.exit(1 if ruim else 0)


def cmd_render(a):
    from .render import renderizar
    if a.id == "pendentes":
        alvos = [p for e, p in fila.todos() if e == "pendentes" and (a.refazer or not (p / "video.mp4").exists())
                 and json.loads((p / "roteiro.json").read_text(encoding="utf-8")).get("tipo") != "compilado"]
        if getattr(a, "canal", None):
            alvos = [p for p in alvos if json.loads((p / "roteiro.json").read_text(encoding="utf-8")).get("canal") == a.canal]
    else:
        alvos = [fila.achar(a.id)[1]]
    for p in alvos:
        print(f"\n=== {p.name}")
        erros = fila.validar(json.loads((p / "roteiro.json").read_text(encoding="utf-8")))
        if erros:
            print("  roteiro com problemas, pulei:\n   - " + "\n   - ".join(erros))
            continue
        renderizar(p)
        fila.escrever_postar(p)
        fila.registrar(p, "renderizado")
        for cod, txt in _regras_de(p):
            print(f"  aviso {cod}: {txt}")


def cmd_mover(destino):
    def f(a):
        dados = {}
        if getattr(a, "motivo", None):
            dados["motivo"] = a.motivo
        if getattr(a, "nota", None):
            dados["nota"] = a.nota
        if getattr(a, "plataforma", None):
            dados["plataforma"] = a.plataforma
        if getattr(a, "url", None):
            dados["url"] = a.url
        p = fila.mover(a.id, destino, **dados)
        print(f"{p.name} -> {destino}")
    return f


def _regras_de(p_ou_r, todos=None):
    from . import regras
    todos = todos if todos is not None else regras.carregar_todos(FILA)
    r = p_ou_r if isinstance(p_ou_r, dict) else next((o for o in todos if o["_pasta"] == str(p_ou_r)), None)
    outros = [o for o in todos if o.get("id") != r.get("id")]
    return regras.checar(r, outros)


def cmd_regras(a):
    """Confere as regras fixas de criacao (R1 a R5) em um video ou na fila toda."""
    from . import regras
    todos = regras.carregar_todos(FILA)
    alvos = todos if a.id == "todos" else [o for o in todos if a.id in o["_pasta"]]
    ruins = 0
    for r in alvos:
        probs = regras.checar(r, [o for o in todos if o.get("id") != r.get("id")])
        print(("OK    " if not probs else "QUEBRA ") + Path(r["_pasta"]).name)
        vistos = set()
        for cod, txt in probs:
            if (cod, txt) in vistos:
                continue
            vistos.add((cod, txt))
            print(f"       {cod} ({regras.REGRAS[cod]}): {txt}")
        ruins += bool(probs)
    print(f"\n{ruins} de {len(alvos)} quebram alguma regra.")


def cmd_novo(a):
    """Cria um item a partir de um roteiro.json (escrito por voce, por um agente ou colado de um chat)."""
    from .llm import extrair_json
    txt = Path(a.arquivo).read_text(encoding="utf-8")
    dados = extrair_json(txt)
    lista = dados if isinstance(dados, list) else [dados]
    for r in lista:
        erros = fila.validar(r) + [f"{c}: {t}" for c, t in _regras_de(r) if c in ("R2", "R3")]
        if erros and not a.forcar:
            print(f"ERRO em '{r.get('titulo')}':\n - " + "\n - ".join(erros) + "\n(use --forcar para criar mesmo assim)")
            continue
        p = fila.criar_item(r, sobrescrever=a.forcar)
        print(f"criado: {p}")


def cmd_roteiro(a):
    from . import llm
    from .visual import icones_principais
    c = canal(a.canal)
    prompt = llm.carregar_prompt(
        "roteiro", canal_id=c["id"], canal_nome=c.get("nome", c["id"]), idioma=c.get("idioma", "pt-br"),
        nicho=c.get("nicho", ""), publico=c.get("publico", ""), tom=c.get("tom", ""), tema=a.tema,
        icones=", ".join(icones_principais()), regras_canal=c.get("regras", ""),
        memoria=_memoria_curta(), recentes=_recentes(c["id"]))
    extra = c.get("prompt_extra")
    if extra and (RAIZ / "prompts" / f"{extra}.md").exists():
        prompt += "\n\n" + llm.carregar_prompt(extra)
    try:
        resp = llm.gerar(prompt, f"roteiro_{c['id']}")
    except llm.ModoManual as m:
        print(f"Modo manual: cole o conteudo de\n  {m.arquivo}\nem qualquer chat de IA, salve a resposta em um arquivo .json e rode:\n"
              f"  python -m fabrica novo <arquivo.json>")
        return
    r = llm.extrair_json(resp)
    erros = fila.validar(r)
    if erros:
        print("A IA devolveu um roteiro com problemas:\n - " + "\n - ".join(erros))
        bruto = FILA / "_prompts" / f"resposta_{c['id']}.json"
        bruto.parent.mkdir(parents=True, exist_ok=True)
        bruto.write_text(json.dumps(r, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Resposta salva em {bruto}. Corrija e rode: python -m fabrica novo {bruto}")
        return
    print("criado:", fila.criar_item(r))


def cmd_ideias(a):
    from . import llm
    c = canal(a.canal)
    prompt = llm.carregar_prompt("ideias", canal_nome=c.get("nome", c["id"]), idioma=c.get("idioma", "pt-br"),
                                 nicho=c.get("nicho", ""), publico=c.get("publico", ""), n=a.n, memoria=_memoria_curta())
    try:
        resp = llm.gerar(prompt, f"ideias_{c['id']}")
    except llm.ModoManual as m:
        print(f"Modo manual: cole {m.arquivo} num chat de IA e salve as ideias em fila/ideias/{c['id']}.md")
        return
    destino = FILA / "ideias" / f"{c['id']}.md"
    with open(destino, "a", encoding="utf-8") as f:
        f.write("\n" + resp.strip() + "\n")
    print(f"ideias adicionadas em {destino}")


def _recentes(canal_id: str, n: int = 6) -> str:
    """Titulos e fechamentos dos ultimos videos do canal, para a IA nao repetir (regras R1 e R3)."""
    from . import regras
    itens = [r for r in regras.carregar_todos(FILA) if r.get("canal") == canal_id]
    itens.sort(key=lambda r: r.get("id", ""))
    linhas = []
    for r in itens[-n:]:
        yt = (r.get("metadados", {}).get("youtube", {}) or {}).get("titulo") or r.get("titulo", "")
        fim = (r.get("cenas") or [{}])[-1]
        linhas.append(f"- {yt} [estrutura: {regras.estrutura_titulo(yt)}] fechamento: \"{fim.get('fala', '')[:80]}\" "
                      f"({fim.get('texto_tela', '')} + {fim.get('icone', '')})")
    return "\n".join(linhas) or "(nenhum ainda)"


def _memoria_curta() -> str:
    """Trechos da memoria que todo prompt deve levar (aprendizados e recusas)."""
    partes = []
    for nome in ("APRENDIZADOS.md",):
        f = RAIZ / "memoria" / nome
        if f.exists():
            partes.append(f.read_text(encoding="utf-8")[-3000:])
    recusas = []
    for e, p in fila.todos():
        if e == "recusados":
            st = fila.ler_status(p)
            if st.get("motivo"):
                recusas.append(f"- {p.name}: {st['motivo']}")
    if recusas:
        partes.append("Roteiros recusados e motivo (evite repetir):\n" + "\n".join(recusas[-15:]))
    return "\n\n".join(partes) or "(sem aprendizados ainda)"


def cmd_painel(a):
    from .painel import rodar
    rodar(a.porta)


def cmd_icones(a):
    from .visual import ICONES, icones_principais
    print("Icones (nome principal):\n  " + ", ".join(icones_principais()))
    print("\nApelidos aceitos tambem:\n  " + ", ".join(sorted(k for k in ICONES if k not in icones_principais())))
    print("\nEspeciais: numero:7, texto:TOP")


def cmd_canais(a):
    for cid, c in canais().items():
        print(f"- {cid}: {c.get('nome')} · {c.get('idioma')} · {c.get('nicho')} · plataformas: {', '.join(c.get('plataformas', []))}")


def cmd_novo_canal(a):
    """Acrescenta um perfil de linha (canal) em config/canais.toml."""
    import tomllib
    arq = RAIZ / "config" / "canais.toml"
    if a.id in tomllib.loads(arq.read_text(encoding="utf-8")).get("canais", {}):
        print(f"ja existe um canal '{a.id}'")
        return
    from .tts import KOKORO_IDIOMAS
    voz = KOKORO_IDIOMAS.get(a.idioma, KOKORO_IDIOMAS["en-us"])[1][0]
    tq = '"' * 3
    bloco = f"""
[canais.{a.id}]
nome = "{a.nome or a.id}"
idioma = "{a.idioma}"
nicho = "{a.nicho}"
publico = "{a.publico}"
tom = "direto, frases curtas"
regras = {tq}
- (escreva aqui as regras desta linha)
{tq}
paleta = "{a.paleta}"
voz = "{voz}"
velocidade = 1.05
marca = "@{a.id.replace('-', '')}"
efeitos = true
plataformas = [{", ".join(f'"{p}"' for p in a.plataformas.split(","))}]
"""
    with open(arq, "a", encoding="utf-8") as f:
        f.write(bloco)
    print(f"canal '{a.id}' criado em config/canais.toml. Revise nicho, publico, tom e regras.")


def cmd_baixar(a):
    import urllib.request
    base = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
    (RAIZ / "modelos").mkdir(exist_ok=True)
    for nome in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        dest = RAIZ / "modelos" / nome
        if dest.exists() and dest.stat().st_size > 1_000_000:
            print(f"ja existe: {dest}")
            continue
        print(f"baixando {nome} (pode levar alguns minutos)...")
        urllib.request.urlretrieve(base + nome, dest)
    print("ok")


def cmd_compilado(a):
    from .compilado import criar
    criar(a.canal, a.faixas, a.minutos, a.clima, a.nome, a.seed, a.ambiente)


def cmd_youtube(a):
    from .publicar_youtube import enviar
    _, p = fila.achar(a.id)
    url = enviar(p, a.quando)
    fila.registrar(p, "enviado_youtube", url=url)
    print("enviado (privado/agendado):", url)


def cmd_teste_voz(a):
    from . import tts
    c = canal(a.canal)
    au = tts.sintetizar(a.texto, c.get("idioma", "pt-br"), c.get("tts_motor", config().get("voz", {}).get("motor", "kokoro")),
                        c.get("voz"), float(c.get("velocidade", 1.05)))
    tts.salvar_wav(au, Path("teste_voz.wav"))
    print("salvo: teste_voz.wav")


def main():
    ap = argparse.ArgumentParser(prog="python -m fabrica", description="Fabrica de Shorts: roteiro -> voz -> video -> fila de aprovacao")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="mostra a fila").set_defaults(f=cmd_status)
    s = sub.add_parser("validar", help="confere roteiros"); s.add_argument("id", nargs="?", default="todos"); s.set_defaults(f=cmd_validar)
    s = sub.add_parser("render", help="gera video(s)"); s.add_argument("id", nargs="?", default="pendentes")
    s.add_argument("--refazer", action="store_true", help="refaz mesmo se ja houver video"); s.add_argument("--canal", help="so os videos deste canal (com o id pendentes)"); s.set_defaults(f=cmd_render)
    s = sub.add_parser("aprovar"); s.add_argument("id"); s.add_argument("--nota"); s.set_defaults(f=cmd_mover("aprovados"))
    s = sub.add_parser("recusar"); s.add_argument("id"); s.add_argument("--motivo", required=True); s.set_defaults(f=cmd_mover("recusados"))
    s = sub.add_parser("voltar", help="devolve para pendentes"); s.add_argument("id"); s.set_defaults(f=cmd_mover("pendentes"))
    s = sub.add_parser("publicado"); s.add_argument("id"); s.add_argument("--plataforma", required=True); s.add_argument("--url")
    s.set_defaults(f=cmd_mover("publicados"))
    s = sub.add_parser("novo", help="cria item(ns) a partir de um arquivo com roteiro JSON"); s.add_argument("arquivo")
    s.add_argument("--forcar", action="store_true"); s.set_defaults(f=cmd_novo)
    s = sub.add_parser("roteiro", help="pede um roteiro a IA configurada"); s.add_argument("--canal", required=True)
    s.add_argument("--tema", required=True); s.set_defaults(f=cmd_roteiro)
    s = sub.add_parser("ideias", help="pede ideias a IA configurada"); s.add_argument("--canal", required=True)
    s.add_argument("--n", type=int, default=15); s.set_defaults(f=cmd_ideias)
    s = sub.add_parser("painel", help="abre o painel de aprovacao no navegador"); s.add_argument("--porta", type=int, default=8765); s.set_defaults(f=cmd_painel)
    s = sub.add_parser("regras", help="confere as regras fixas de criacao (R1 a R5)"); s.add_argument("id", nargs="?", default="todos")
    s.set_defaults(f=cmd_regras)
    sub.add_parser("icones", help="lista icones do motor visual").set_defaults(f=cmd_icones)
    sub.add_parser("canais", help="lista canais").set_defaults(f=cmd_canais)
    s = sub.add_parser("novo-canal", help="cria um perfil de linha (nicho + idioma + plataformas)"); s.add_argument("id")
    s.add_argument("--idioma", default="pt-br"); s.add_argument("--nicho", required=True); s.add_argument("--nome", default="")
    s.add_argument("--publico", default=""); s.add_argument("--paleta", default="noite")
    s.add_argument("--plataformas", default="tiktok,youtube,instagram"); s.set_defaults(f=cmd_novo_canal)
    sub.add_parser("baixar-modelos", help="baixa o modelo de voz Kokoro").set_defaults(f=cmd_baixar)
    s = sub.add_parser("compilado", help="compilado longo de musica lo-fi (faixas por codigo + cena em loop)")
    s.add_argument("--canal", required=True); s.add_argument("--faixas", type=int, default=20)
    s.add_argument("--minutos", type=float, default=3.0, help="duracao de cada faixa")
    s.add_argument("--clima", default="chuva", help="chuva, estudo, jazz, dormir ou medieval")
    s.add_argument("--ambiente", default="", help="som ambiente: chuva, lareira ou chuva+lareira")
    s.add_argument("--nome", required=True, help="titulo do compilado"); s.add_argument("--seed", type=int)
    s.set_defaults(f=cmd_compilado)
    s = sub.add_parser("youtube", help="(opcional) envia ao YouTube como privado/agendado"); s.add_argument("id")
    s.add_argument("--quando", help="ISO UTC, ex 2026-12-26T14:00:00Z"); s.set_defaults(f=cmd_youtube)
    s = sub.add_parser("teste-voz"); s.add_argument("--canal", required=True); s.add_argument("texto"); s.set_defaults(f=cmd_teste_voz)
    a = ap.parse_args()
    a.f(a)


if __name__ == "__main__":
    main()
