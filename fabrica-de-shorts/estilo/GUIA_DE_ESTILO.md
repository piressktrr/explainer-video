# Guia de estilo · Traço Forte

A identidade visual da Fábrica de Shorts. Tudo é desenhado pelo código em `fabrica/visual.py`, sem imagens de terceiros,
então não há risco de direitos autorais nem de parecer "mais um vídeo de IA genérico".

## De onde veio

Os vídeos sem rosto que mais crescem usam: ícones/ilustrações chapadas, texto grande no topo, legenda palavra por palavra
com destaque, cortes a cada 2–4 segundos e um personagem recorrente nas histórias. O Traço Forte pega esses padrões
e exagera o acabamento, como o Pedrao pediu:

| Padrão comum | Como o Traço Forte faz |
|---|---|
| Ícone chapado, contorno fino | **Contorno preto grosso** (15/1000 do desenho) com pontas arredondadas |
| Sombra suave ou nenhuma | **Sombra dura deslocada** (para baixo e à direita), como adesivo |
| Cor lisa | **Meio-tom (halftone)** de pontinhos no lado da sombra, estilo gibi impresso |
| Desenho parado | **Line boil**: 3 versões levemente tremidas que se alternam a 7,5 quadros/s, como animação feita à mão |
| Fundo liso | Raios, pontos, listras ou liso, com **granulado de papel** e vinheta |
| Texto simples | Caixa alta Inter Black, contorno grosso, sombra dura, **levemente inclinado**, entra com "pop" elástico |
| Legenda branca | Grupos de até 3 palavras; a palavra falada fica **amarela e 18% maior** |
| — | Brilho branco curvo no canto de cada forma e **enfeites** (estrelas, brilhos, cruzes) flutuando |

## Regras

1. **Um ícone por cena**, grande, no centro (820 px). Texto de tela no topo; legenda na parte de baixo, acima da área dos botões da rede.
2. **Cada cena dura uma fala** (2 a 6 s). Corte com flash branco curto + som de "whoosh".
3. **Paleta por canal** (campo `paleta` em `config/canais.toml`), trocável por cena para dar ênfase (ex.: `vermelho` no clímax).
   Paletas: noite, laranja, menta, creme, roxo, vermelho, terror, dinheiro.
4. **Movimento** por cena: `pop` (entra crescendo), `desliza` (vem da direita), `zoom` (aproxima devagar), `gira`. Varie.
5. **Fotos reais** (produtos): `estilo_imagem: "moldura"` vira adesivo com borda branca e contorno preto; a foto não é alterada.
   Qualquer outra imagem pode virar traço forte com `estilo_imagem: "tinta"` (cores achatadas + contorno preto).
6. **Preço** sempre no selo estourado (`preco`), nunca na fala, e só o preço real do anúncio.
7. Áreas seguras (1080 × 1920): nada importante acima de y=180 nem abaixo de y=1500, nem nos 140 px da direita (botões do TikTok).

## O mascote: Tico

Personagem original, corpo de feijão, olhos grandes, braços de traço, bochechas rosadas. Use `"icone": "personagem:EXPRESSAO:COR"`.

- Expressões: `feliz`, `triste`, `assustado`, `pensando`, `bravo`, `apaixonado`, `dormindo`, `falando`, `surpreso`, `rindo`.
- Cor: `c` (cor 3 da paleta), `b` (cor 2) ou um hex (`#ff8a2b`). Mantenha a mesma cor do Tico no canal inteiro (identidade): o campo `cor_mascote` do canal em `config/canais.toml` força essa cor em todas as cenas, mesmo quando a paleta da cena muda.
- Olhar opcional: `personagem:pensando:c:esquerda`.
- Tom das histórias: humor leve, absurdo, dia a dia. Nunca humilhar pessoas reais. Pedidos de seguidores entram só com o
  primeiro nome **de um comentário real** (não invente pedidos de seguidores).

## Como criar um ícone novo

Em `fabrica/visual.py`, copie um ícone parecido e use as ferramentas do `Pincel`:
`p.forma(pontos, cor)` (forma com contorno, sombra e meio-tom), `p.traco_linha(pontos, cor, largura)` (linha com contorno),
`p.bolhas([(x, y, raio), ...])` (nuvens e formas arredondadas com contorno único) e `p.texto(...)`.
Coordenadas numa caixa de 1000 × 1000. Registre com `@icone("nome", "apelido1", ...)`.
Teste com `python -m fabrica icones` e um render curto.

## Cenas em loop (compilados de música)

`fabrica/loop_lofi.py` desenha cenas 1920×1080 que se repetem a cada 4 s sem emenda visível (chuva, vapor, fogo e o balanço
do Tico fecham o ciclo). Cenas prontas: quarto lo-fi (climas chuva, estudo, jazz, dormir) e taverna medieval (lareira, vela,
chuva na janela, Tico com alaúde). Para uma cena nova, copie `_taverna_estatica` (parte parada, com fundo e frente separados
para a chuva ficar atrás da moldura) e o laço de `renderizar_loop_taverna` (partes que se mexem).
