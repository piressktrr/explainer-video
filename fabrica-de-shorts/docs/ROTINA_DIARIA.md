# Rotina diária (cabe em ~1 hora)

## Toda manhã

| Tempo | O quê | Como |
|---|---|---|
| 15 min | Revisar os vídeos do dia | `painel.bat` → assistir, **Aprovar** ou **Recusar com motivo** |
| 10 min | Preencher os achados do dia | 3 produtos reais: foto em `produtos/`, preço e link no `roteiro.json`, `render ID --refazer` |
| 15 min | Postar / agendar | TikTok, Shorts, Reels com o `video.mp4` e os textos de `POSTAR.md`; pins no Pinterest marcando o produto da Shopee |
| 5 min | Agendar os 2 posts do X | Agendador do X (ou Typefully), de `fila/x/` |
| 10 min | Anotar números de ontem | `memoria/METRICAS.csv` (views, seguidores, cliques, vendas) |
| 5 min | Pedir a fila de amanhã | Abra o agente na pasta: "gere os roteiros de amanhã e renderize" (ou `python -m fabrica roteiro ...`) |

Depois de postar: `python -m fabrica publicado ID --plataforma tiktok --url LINK` (ou o botão no painel).

## Volume sugerido

- 3 vídeos por dia (ex.: 2 historinhas + 1 achado, ou o que você escolher), o mesmo vídeo em TikTok, Shorts e Reels.
- 5 pins por dia no Pinterest (achados) e 2 posts por dia no X.
- Horários para testar: 12h e 19h (Brasília). Mude depois de 1 semana de números.

## Revisão do dia 15 (07/01/2027)

| Métrica | Onde ver | Se der isto | Faça isto |
|---|---|---|---|
| Comissões | Painel da Shopee e do Mercado Livre | 1 ou mais | Dobre os pins para 10 por dia |
| Cliques nos links | Painéis de afiliado | Mais de 100 e nenhuma venda | Troque faixa de preço e categoria |
| Cliques nos links | Painéis de afiliado | Menos de 20 | Concentre na plataforma com mais views |
| Views por vídeo | TikTok, YouTube, Instagram | Algum passou de 10 mil | Faça 5 variações do mesmo gancho |
| Seguidores no TikTok | TikTok | 1.000 ou mais | Peça entrada no TikTok Shop afiliado |

Escreva o resultado em `memoria/APRENDIZADOS.md` e a decisão em `memoria/DECISOES.md`.
(Tabela da pesquisa de nichos de 24/12.)

## Antes da assinatura do Claude acabar (até ~07/01)

- [ ] Deixe uma fila de ~45 roteiros prontos (`python -m fabrica status`).
- [ ] Teste a IA substituta (docs/ALTERNATIVAS_IA.md) gerando 3 roteiros e compare.
- [ ] Suba o projeto num repositório privado no GitHub (memória acessível de qualquer lugar).
