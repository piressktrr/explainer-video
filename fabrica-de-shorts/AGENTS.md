# AGENTS.md · instruções para QUALQUER agente de IA neste projeto

Este arquivo é lido por Claude Code, Gemini CLI / Antigravity, Codex, Cursor, Aider, OpenCode e afins.
`CLAUDE.md` e `GEMINI.md` só apontam para cá. Se você é um agente, leia este arquivo inteiro antes de agir.

## O que é o projeto

**Fábrica de Shorts**: produz vídeos verticais curtos (TikTok, Shorts, Reels, Pinterest, X) sem rosto e sem a voz do dono,
com animação própria no estilo **Traço Forte**, voz sintética local (Kokoro) e uma **fila de aprovação**.
O dono é o **Pedrao** (estudante de ADS, pt-BR, ~1 hora por dia para revisar e postar). Nada é postado sem ele aprovar.

## Comece sempre por aqui (protocolo de memória)

1. Leia `memoria/ESTADO.md` (onde o projeto está agora e o próximo passo).
2. Leia `memoria/PROJETO.md` (objetivo, restrições, canais) e `memoria/APRENDIZADOS.md` (o que funciona e o que não).
3. Se for mexer em estilo visual, leia `estilo/GUIA_DE_ESTILO.md`. Para escolher formato, gancho, legenda e ritmo,
   leia `memoria/REFERENCIAS_DE_ESTILO.md` (os 4 formatos escolhidos pelo Pedrao em 2026-12-24).
4. Ao terminar uma sessão de trabalho, **atualize `memoria/ESTADO.md`** e registre decisões em `memoria/DECISOES.md`
   (uma linha por decisão, com data). Aprendizados com números vão em `memoria/APRENDIZADOS.md`.

A memória é só markdown dentro do repositório: qualquer agente lê e escreve, e o git guarda o histórico.

## Comandos (Windows: rode no PowerShell, dentro da pasta, com o ambiente ativado)

```
python -m fabrica status                # mostra a fila
python -m fabrica canais                # lista canais configurados
python -m fabrica icones                # icones que o motor visual sabe desenhar
python -m fabrica validar               # confere todos os roteiros
python -m fabrica regras todos          # confere as 5 regras de criação (R1 a R5)
python -m fabrica novo ARQUIVO.json     # cria item(ns) na fila a partir de roteiro(s) JSON
python -m fabrica render                # gera os videos pendentes que ainda nao tem video
python -m fabrica render ID --refazer   # refaz um video
python -m fabrica painel                # painel de aprovacao em http://localhost:8765
python -m fabrica aprovar ID / recusar ID --motivo "..." / publicado ID --plataforma tiktok --url ...
python -m fabrica roteiro --canal X --tema "..."   # pede roteiro a IA configurada (config/config.toml)
python -m fabrica ideias --canal X --n 15          # pede ideias a IA configurada
python -m fabrica compilado --canal lofi-br --faixas 30 --minutos 3 --clima chuva --nome "..."  # compilado de musica (docs/MUSICA.md)
python -m fabrica novo-canal ID --idioma pt-br --nicho "..."                                   # nova linha
```

Formatos: `short` (vertical, padrao) e `longo` (horizontal 1920x1080; campo `formato` no canal ou no roteiro).
Ritmo `calmo` no canal: sem whoosh/flash, transicoes lentas e pausas maiores (historias para dormir, fe).
Compilados de musica nao usam roteiro de cenas: o comando `compilado` gera faixas, loop animado e lista de faixas.

## Como um agente gera conteúdo (o jeito principal)

O agente **é** a IA roteirista. Não precisa de API:

1. Leia o canal em `config/canais.toml` (nicho, público, tom, regras) e os recusados em `fila/recusados/*/status.json` (motivo).
2. Escreva o roteiro seguindo `prompts/roteiro.md` (e `prompts/achados.md` para canais de produtos). Salve como JSON.
3. `python -m fabrica novo roteiro.json` → `python -m fabrica validar` → `python -m fabrica render ID`.
4. Confira 2 ou 3 quadros do vídeo (ex.: `ffmpeg -ss 3 -i video.mp4 -frames:v 1 q.png`) antes de dizer que está pronto.
5. Atualize `memoria/ESTADO.md`.

## Formato do roteiro (resumo; o validador explica cada erro)

```json
{"id": "AAAA-MM-DD_canal_slug", "canal": "curiosidades-br", "idioma": "pt-br", "titulo": "...",
 "cenas": [{"fala": "...", "texto_tela": "até 28 caracteres", "icone": "polvo", "fundo": "raios",
            "movimento": "pop", "paleta": "noite", "imagem": "arquivo.png", "estilo_imagem": "moldura|tinta", "preco": "R$ 29"}],
 "miniatura": {"texto": "...", "icone": "..."},
 "metadados": {"youtube": {...}, "tiktok": {...}, "instagram": {...}, "x": {...}, "pinterest": {...}},
 "produtos": [{"nome": "...", "preco": "R$ ??", "link": "...", "foto": "produtos/1.jpg"}],
 "provisorio": true, "fontes": ["..."]}
```

- `icone`: nome da lista (`python -m fabrica icones`), `numero:7`, `texto:TOP` ou `personagem:EXPRESSAO:COR`
  (personagem original "Tico"; expressões: feliz, triste, assustado, pensando, bravo, apaixonado, dormindo, falando, surpreso, rindo).
- `imagem` + `estilo_imagem: "moldura"`: foto real (produto) com moldura de adesivo. `"tinta"`: qualquer imagem vira traço forte.
- `imagem: "produto:2"` e `preco: "produto:2"` puxam da lista `produtos`.

## Várias linhas em paralelo

Cada **linha** (nicho + idioma + plataformas + estilo) é um canal em `config/canais.toml`, com paleta, voz, mascote,
regras e prompt extra próprios. Todas usam a mesma fábrica e a mesma fila; o id do canal vai no nome de cada vídeo.

```
python -m fabrica novo-canal financas-es --idioma es --nicho "..." --paleta dinheiro --plataformas tiktok,youtube
```

Para testar uma linha nova: crie o canal, escreva 3 roteiros, renderize, poste por 7 a 15 dias e compare em
`memoria/METRICAS.csv`. Linhas que não andam vão para `memoria/DECISOES.md` como pausadas (não apague o canal).

## Regras de criação do Pedrao (24/12/2026, palavras dele)

Valem para todo vídeo, de todo canal, feito por qualquer IA. Detalhes e exemplos em `memoria/REGRAS_DE_CRIACAO.md`.
Confira sempre com `python -m fabrica regras <ID>` (ou `todos`). O `render` avisa; o `novo` recusa R2 e R3 sem `--forcar`.

- **R1 · Varie bem as capas e estruturas de título.** A capa sorteia 1 de 5 layouts e não repete os 2 últimos do canal. O título não pode ter a mesma estrutura (número, pergunta, "como", "por que", história, comparação, afirmação) dos 2 vídeos anteriores do canal, nem começar com as mesmas 2 palavras de outro título do canal.
- **R2 · Roteiro próprio com narrativa real.** Todo roteiro tem o campo `arco` (`gancho`, `virada`, `fecho`): um começo, uma virada e um fim de verdade. Lista solta de produtos ou fatos não serve. Nada de traduzir ou parafrasear roteiro de outro canal.
- **R3 · Cenas novas sem reciclar blocos de vídeos antigos.** Nenhuma cena (texto na tela + desenho, ou fala parecida) igual à de outro vídeo. Isso inclui o fechamento ("segue aí", "link no perfil", "comenta aí"): escreva um fechamento novo a cada vídeo. Versão em outro idioma também precisa de cenas e fechamento próprios.
- **R4 · Troque trilhas e use efeitos sonoros.** Cada vídeo ganha trilha de fundo própria (semente única em `memoria/sementes_usadas.json`) e pelo menos 2 tipos de efeito sonoro. Compilado de música nunca reaproveita faixa de outro compilado. O `render` faz isso sozinho e grava `audio_info.json`.
- **R5 · Usou cena realista de IA? Marque no Studio para evitar punição.** Se o vídeo tiver imagem ou vídeo realista feito por IA, coloque `"cena_realista_ia": true` no roteiro. O POSTAR.md lembra de marcar "Conteúdo alterado ou sintético" no YouTube Studio e o rótulo de IA no TikTok. Desenho Traço Forte não precisa marcar.

## Regras que não mudam

- **Nunca publique, poste, agende em rede social, crie conta ou aceite termos.** Prepare tudo e deixe o Pedrao aprovar e postar.
- Nunca coloque chaves de API no git. Elas ficam em `.env` (veja `.env.exemplo`).
- Nunca invente preço, avaliação, depoimento ("comprei e amei") ou fato. Canal de fatos precisa de `fontes`.
- Produto de afiliado usa **foto real do anúncio** (a Shopee corta comissão de produto gerado por IA).
- Nada de copiar personagens, artes, roteiros ou marcas de outros canais. Inspiração em formato, sim; cópia, não.
- Sem saúde, finanças pessoais, política ou conselho jurídico em personas de IA (regra do YouTube).
- Marque "conteúdo feito com IA" onde a plataforma pedir.
- Mantenha tudo portátil para Windows (caminhos com `pathlib`, sem comandos só de Linux nos scripts).

## Mapa do repositório

```
fabrica/            codigo Python (render, voz, legendas, visual, fila, painel, IA trocavel)
config/             canais.toml (canais), config.exemplo.toml (IA, voz) -> copie para config.toml
prompts/            prompts de roteiro, ideias e achados (servem para qualquer IA)
estilo/             guia de estilo Traco Forte
memoria/            memoria compartilhada do projeto (leia ESTADO.md primeiro)
fila/               pendentes / aprovados / recusados / publicados + x/ (posts de texto) + ideias/
docs/               guia de montagem, ferramentas, plataformas, alternativas de IA, MCPs, rotina diaria
assets/             fontes (Inter, OFL) e musica (coloque aqui musicas livres de direitos)
modelos/            modelo de voz Kokoro (baixe com: python -m fabrica baixar-modelos; fora do git)
```
