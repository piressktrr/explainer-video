# Regras de criação (fixas)

Pedidas pelo Pedrao em 24/12/2026, com estas palavras:

> - Varie bem as capas e estruturas de título
> - Roteiro próprio com narrativa real
> - Cenas novas sem reciclar blocos de vídeos antigos
> - Troque trilhas e use efeitos sonoros
> - Usou cena realista de IA? Marque no Studio para evitar punição

Motivo: o YouTube trata como "conteúdo repetitivo/inautêntico" canais que repetem o mesmo molde, e pede rótulo para cena realista feita com IA. Estas regras evitam desmonetização e punição.

Checagem automática: `python -m fabrica regras todos` (código em `fabrica/regras.py`).

## R1 · Capas e títulos variados
- Capa: o render escolhe 1 de 5 layouts (`topo`, `base`, `diagonal`, `zoom`, `faixa`), nunca igual aos 2 últimos do canal. Pode fixar um com `"miniatura": {"layout": "faixa"}`, desde que não repita o anterior.
- Título: alterne a estrutura. Exemplos para o mesmo tema:
  - número: "3 achados para um quarto pequeno"
  - pergunta: "Seu quarto parece menor do que é?"
  - como: "Como ganhei espaço sem reformar"
  - por que: "Por que o polvo tem três corações"
  - história: "O dia em que o Tico perdeu o Wi-Fi"
  - comparação: "R$20 contra R$200: qual organiza melhor"
  - afirmação: "Esse truque dobra o espaço da gaveta"
- Nunca 3 vídeos seguidos com a mesma estrutura no mesmo canal; nunca as mesmas 2 primeiras palavras.

## R2 · Narrativa real
- Campo obrigatório no roteiro:
  `"arco": {"gancho": "o que prende", "virada": "o que muda ou surpreende", "fecho": "como termina", "virada_cena": 3}`
- Achadinhos: conte um problema real (gaveta bagunçada, mesa sem espaço) e mostre como cada item resolve um pedaço dele; nada de "item 1, item 2, item 3, link".
- Curiosidades: uma pergunta, uma descoberta no meio, uma conclusão que amarra.
- Historinhas: personagem quer algo, algo dá errado, desfecho com graça.

## R3 · Sem blocos reciclados
- Nenhum par (texto na tela + ícone) igual ao de outro vídeo da fila ou já publicado.
- Fala de cena com mais de 80% de semelhança com a de outro vídeo conta como reciclada.
- Fechamento novo a cada vídeo, ligado ao assunto (ex.: "Agora você sabe por que o polvo nunca fica sem fôlego").
- Tradução para outro idioma: refaça gancho, cenas de transição e fechamento.

## R4 · Trilhas e efeitos
- Cada short tem trilha de fundo gerada por código com semente única (registrada em `memoria/sementes_usadas.json`) e clima sorteado por vídeo (estudo, jazz ou chuva; dormir ou chuva no ritmo calmo). Para fixar, use `trilha_clima` ou `trilha_climas` em `config/canais.toml`; volume em `trilha_db`.
- Efeitos sonoros variados por cena (whoosh, swoosh, pop, impacto, subida na virada, sino no fim, clique, boing). Mínimo 2 tipos por vídeo.
- Compilados: cada faixa com semente nova, nunca repetida entre compilados.

## R5 · Cena realista de IA
- Se usar foto ou vídeo realista gerado por IA (pessoa, lugar ou evento que parece real), coloque `"cena_realista_ia": true` no roteiro.
- Na hora de postar: YouTube Studio → "Conteúdo alterado ou sintético" = Sim. TikTok: ativar o rótulo "Conteúdo gerado por IA". Instagram: rótulo "IA".
- O POSTAR.md de todo vídeo traz esse lembrete no checklist.
