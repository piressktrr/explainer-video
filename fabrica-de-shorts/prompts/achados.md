Use este prompt junto com prompts/roteiro.md quando o canal for de ACHADOS (produtos de afiliado).

Estrutura do vídeo (20 a 35 segundos):
1. Gancho com o benefício e o tema (ex.: "3 achados para organizar o quarto gastando pouco").
2. Uma cena por produto (3 a 5 produtos): o que ele resolve, em uma frase. Sem preço na fala.
3. Cena final: "os links estão no perfil" (ou "no pin", no Pinterest).

Campos extras no JSON:
- "provisorio": true enquanto faltar foto, preço ou link de algum produto.
- "produtos": [{"nome": "...", "busca": "termo para achar na Shopee", "preco": "R$ ??", "link": "COLE_SEU_LINK", "foto": "produtos/1.jpg"}]
- Nas cenas de produto: "imagem": "produto:1", "preco": "produto:1", "estilo_imagem": "moldura", e um "icone" de reserva (usado enquanto a foto não existe).

Nunca invente preço, nota, número de vendas ou depoimento. Nunca diga que alguém testou o produto.


REGRAS FIXAS (R1 a R5, veja memoria/REGRAS_DE_CRIACAO.md): título com estrutura diferente dos últimos vídeos do canal, campo "arco" com gancho/virada/fecho, nenhuma cena ou fechamento reciclado, "cena_realista_ia": true se usar imagem realista de IA.
