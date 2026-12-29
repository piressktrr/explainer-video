# Casa Achada: guia do canal

Cada vídeo está em `prontos/NN-nome/`: o vídeo, `capa.jpg`, `legenda.txt` (texto do TikTok) e `POSTAR.md` (textos de YouTube, TikTok,
Instagram, Facebook, Pinterest e X). Imagens do perfil em `marca/`. Os vídeos foram feitos na Fábrica de Shorts (pasta do projeto),
com uma voz criada no VoxCPM, que é grátis e permite uso comercial.

Um vídeo por dia a partir de ter 29/12. Mesmo vídeo nas 5 redes (TikTok, YouTube Shorts, Instagram Reels, Facebook Reels e Pinterest), no mesmo dia, às 18h.

- **Nome:** Casa Achada
- **Usuário:** `@casaachada` (não conferi se está livre; já está gravado no canto dos vídeos. Se estiver ocupado, use `@casaachada.br` ou `@acasaachada`, troque `marca` em `config/canais.toml` e rode `python -m fabrica render --canal achados-br --refazer`)
- **Logo:** `marca/logo.png` · **Capa do YouTube:** `marca/banner-youtube.png` · **Capa do Pinterest:** `marca/capa-pinterest.png` · **Capa do Facebook:** `marca/capa-facebook.png`

**Bio do TikTok** (até 80)
```
Casa, quarto e setup arrumados gastando pouco. Links aqui 👇
```
**Bio do Instagram** (até 150)
```
Um problema da casa por vídeo e o achado que resolve
Casa · quarto · setup
Links dos produtos 👇 (posso ganhar comissão)
```
**Descrição do YouTube**
```
Gaveta que não fecha, cabo embolado, banheiro sem espaço: cada vídeo pega um problema real da casa e mostra achados baratos que resolvem um pedaço dele.

Os links ficam no perfil. Como afiliado da Shopee e do Mercado Livre, posso ganhar comissão pelas compras, sem custo extra para você.
```
**Bio da página do Facebook** (até 101)
```
Um problema da casa por vídeo e o achado que resolve. Contém links de afiliado
```
**Sobre do Pinterest** (até 500)
```
Ideias para organizar casa, quarto e setup gastando pouco. Cada pin mostra um problema comum (gaveta lotada, cabo embolado, banheiro pequeno) e os achados que ajudam a resolver. Contém links de afiliado.
```

**Antes de postar cada achado (vale para os 30):** escolha 3 produtos reais (o campo `busca` do `roteiro.json` traz o termo para procurar),
salve a foto do anúncio em `produtos/1.jpg`, `2.jpg` e `3.jpg` dentro da pasta do vídeo na Fábrica de Shorts (`fila/pendentes/`), ponha preço e seu link de afiliado no
`roteiro.json` e rode `python -m fabrica render ID --refazer`. Sem isso o vídeo sai com desenho no lugar da foto, e a Shopee corta comissão de produto gerado por IA.
Nenhum vídeo fala preço, porque nada foi confirmado.

## Calendário

| # | Postar | Título | Pasta |
|---|---|---|---|
| 01 | ter 29/12 | Gaveta que não fecha tem conserto barato (falta produto e link) | [pasta](prontos/01-organizar-quarto/) |
| 02 | qua 30/12 | Como deixar o setup com cara de foto gastando pouco (falta produto e link) | [pasta](prontos/02-setup-mesa/) |
| 03 | qui 31/12 | Luz da rua entrando no quarto à noite? (falta produto e link) | [pasta](prontos/03-dormir-melhor/) |
| 04 | sex 01/01 | O dia em que a cama deixou de ser mesa de estudo (falta produto e link) | [pasta](prontos/04-estudar-em-casa/) |
| 05 | sáb 02/01 | Armário lotado x cozinha pequena: dá para ganhar espaço (falta produto e link) | [pasta](prontos/05-cozinha-pequena/) |
| 06 | dom 03/01 | Sobrou dinheiro de Natal? Um quarto novo gastando pouco (falta produto e link) | [pasta](prontos/06-dinheiro-de-natal/) |
| 07 | seg 04/01 | Banheiro pequeno também tem lugar para tudo (falta produto e link) | [pasta](prontos/07-banheiro-pequeno/) |
| 08 | ter 05/01 | 3 jeitos de sumir com os cabos atrás da mesa (falta produto e link) | [pasta](prontos/08-cabos-atras-da-mesa/) |
| 09 | qua 06/01 | Como caber o dobro de roupa no mesmo guarda-roupa (falta produto e link) | [pasta](prontos/09-guarda-roupa-dobro/) |
| 10 | qui 07/01 | Sapato espalhado pela casa toda? (falta produto e link) | [pasta](prontos/10-sapatos-espalhados/) |
| 11 | sex 08/01 | Luz branca x luz quente: o quarto muda de clima (falta produto e link) | [pasta](prontos/11-luz-do-quarto/) |
| 12 | sáb 09/01 | Mesa pequena não precisa ser mesa bagunçada (falta produto e link) | [pasta](prontos/12-mesa-pequena/) |
| 13 | dom 10/01 | 1 tomada longe da cama e 3 soluções para o celular (falta produto e link) | [pasta](prontos/13-celular-na-cama/) |
| 14 | seg 11/01 | Como a lavanderia apertada ganha espaço na parede (falta produto e link) | [pasta](prontos/14-lavanderia-apertada/) |
| 15 | ter 12/01 | Geladeira que vira bagunça em dois dias? (falta produto e link) | [pasta](prontos/15-geladeira-bagunca/) |
| 16 | qua 13/01 | Cadeira dura x costas cansadas: 3 ajustes no setup (falta produto e link) | [pasta](prontos/16-costas-no-setup/) |
| 17 | qui 14/01 | Mochila de faculdade organizada em 5 minutos (falta produto e link) | [pasta](prontos/17-mochila-faculdade/) |
| 18 | sex 15/01 | 3 ideias para montar o cantinho do café (falta produto e link) | [pasta](prontos/18-cantinho-do-cafe/) |
| 19 | sáb 16/01 | Como usar a porta do quarto como armário extra (falta produto e link) | [pasta](prontos/19-porta-do-quarto/) |
| 20 | dom 17/01 | Parede vazia e aluguel que não deixa furar? (falta produto e link) | [pasta](prontos/20-parede-sem-furo/) |
| 21 | seg 18/01 | Gaveta de talher bagunçada x gaveta que fecha (falta produto e link) | [pasta](prontos/21-gaveta-de-talher/) |
| 22 | ter 19/01 | Fone e controle merecem um lugar só deles (falta produto e link) | [pasta](prontos/22-fone-e-controle/) |
| 23 | qua 20/01 | 1 bandeja e o criado-mudo para de virar depósito (falta produto e link) | [pasta](prontos/23-criado-mudo/) |
| 24 | qui 21/01 | Como fazer a mala caber tudo sem sentar em cima (falta produto e link) | [pasta](prontos/24-mala-de-viagem/) |
| 25 | sex 22/01 | Planta morrendo no apartamento? (falta produto e link) | [pasta](prontos/25-planta-no-ape/) |
| 26 | sáb 23/01 | Canto vazio x home office: o que muda com pouco (falta produto e link) | [pasta](prontos/26-canto-home-office/) |
| 27 | dom 24/01 | Por que limpar a casa parece não ter fim (falta produto e link) | [pasta](prontos/27-limpeza-sem-fim/) |
| 28 | seg 25/01 | A pia do banheiro pode ficar seca o dia todo (falta produto e link) | [pasta](prontos/28-pia-do-banheiro/) |
| 29 | ter 26/01 | 2 irmãos, 1 quarto e mais espaço para os dois (falta produto e link) | [pasta](prontos/29-quarto-dividido/) |
| 30 | qua 27/01 | Como montar o primeiro apartamento só com o básico (falta produto e link) | [pasta](prontos/30-primeiro-apartamento/) |
