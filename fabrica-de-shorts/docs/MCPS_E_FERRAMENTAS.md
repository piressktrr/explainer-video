# MCPs e ferramentas: o que vale conectar e o que é hype (24/12/2026)

Resumo honesto: **para começar você não precisa de nenhum MCP.** A fábrica roda com scripts e markdown de propósito,
para funcionar com qualquer IA. MCP é útil para duas coisas: **pesquisa** (achar o que está bombando) e,
mais tarde, **agendamento** (postar em várias redes de um lugar só). Tudo o mais é opcional.

Nota de cada um: ⭐⭐⭐ conecte já · ⭐⭐ vale testar no grátis · ⭐ só depois · 🚫 hype para o seu caso agora

## Pesquisa e tendências

| Ferramenta | O que faz de verdade | Custo | Nota |
|---|---|---|---|
| **vidIQ MCP** | Pesquisa de palavras-chave, vídeos "outliers" (que bombaram acima da média), vídeos em alta, transcrições, títulos. O conector é oficial e funciona no plano grátis, mas cada chamada gasta créditos (a página diz ~5 por chamada de pesquisa) | Grátis com poucos créditos; planos pagos para uso real | ⭐⭐ |
| Apify MCP (raspadores de TikTok, Instagram, Pinterest) | Puxa dados públicos de perfis, hashtags e vídeos em alta, inclusive do TikTok, que o vidIQ não cobre | Plano grátis com US$ 5/mês de crédito; cada "Actor" cobra à parte e o crédito acaba rápido | ⭐⭐ (com limite de gasto) |
| MCP de transcrição do YouTube (vários open source) | Pega a transcrição de vídeos para estudar ganchos e estrutura | Grátis | ⭐⭐ |
| Busca na web (a que o agente já tem) | Tendências gerais, notícias, checagem de fatos | Grátis | ⭐⭐⭐ já incluso |

**Sobre o vidIQ especificamente:** é bom, mas é feito para **YouTube** e brilha quando o canal já tem dados próprios
(outliers do *seu* canal, insights de inscritos). Para um canal novo que começa pelo TikTok, o valor está em
pesquisar canais de referência e palavras-chave. Conecte no plano grátis, use os créditos para estudar 3 ou 4 canais de
referência do nicho e não assine agora. Assine só se o YouTube virar a plataforma principal e você estiver postando todo dia.
(A pesquisa encontrou uma página de terceiros falando em "US$ 1 no primeiro mês"; a página oficial diz que o conector
funciona em todos os planos, inclusive o grátis, gastando créditos. Confira na hora de conectar.)

## Criação

| Ferramenta | O que faz | Custo | Nota |
|---|---|---|---|
| **Canva MCP** (você já tem conectado) | Cria artes no seu Canva e exporta PNG/PDF: capas de pin, carrossel, miniatura, story 9:16. Não faz vídeo | Grátis com limites; algumas funções só no Pro | ⭐⭐⭐ para **pins do Pinterest** dos achados |
| Recraft MCP (aparece entre suas ferramentas) | Gera e vetoriza imagens, remove fundo | Por créditos | ⭐ |
| ElevenLabs MCP | Vozes muito boas | Plano grátis com poucos caracteres e exige atribuição; uso comercial é pago | 🚫 agora (o Kokoro resolve de graça) |
| MCP de FFmpeg | Edita vídeo por comando | Grátis | 🚫 (os scripts já fazem isso melhor e de forma repetível) |
| Geradores de vídeo por IA (Flow, Kling, Hailuo) | Clipes curtos | Grátis com limite diário ou marca d'água | ⭐ (o Traço Forte é mais consistente e não tem cara de "IA genérica") |

## Agendamento e postagem

| Ferramenta | O que faz | Custo | Nota |
|---|---|---|---|
| **Agendadores nativos** (TikTok no computador, YouTube Studio, Meta Business Suite, X) | Agendam de graça | Grátis | ⭐⭐⭐ fase 1 |
| **Typefully** (você já tem conectado) | Agenda posts no X, LinkedIn, Threads, Bluesky. Bom para os 14 posts do X | Plano grátis limitado | ⭐⭐⭐ para o X, se você ligar a conta do X lá |
| **Postiz** + MCP | Agenda em 30+ redes (TikTok, YouTube, Instagram, Pinterest, X) e tem MCP para o agente agendar | Open source: grátis auto-hospedado (Docker), mas aí você precisa das **suas** aprovações de API em cada rede (o TikTok continua privado sem auditoria). A versão na nuvem é paga | ⭐ fase 2, se o volume crescer |
| Ferramentas de "postagem por navegador" (Playwright etc.) | Simulam você clicando no site | Grátis | 🚫 viola os termos das redes e derruba conta |

## Memória e organização

| Ferramenta | O que faz | Nota |
|---|---|---|
| **Pasta `memoria/` + git** (já no projeto) | Memória compartilhada que qualquer agente lê | ⭐⭐⭐ |
| GitHub (repositório privado) | Deixa a memória acessível para agentes na nuvem e guarda histórico | ⭐⭐⭐ |
| **Trello** (você já tem conectado) | Quadro de calendário de conteúdo (ideia → roteiro → aprovado → postado) | ⭐⭐ se você gosta de ver em quadro |
| Obsidian MCP (você usa o Obsidian) | O agente lê e escreve no seu vault | ⭐ (dá para apontar a pasta `memoria/` para dentro do vault, sem MCP) |
| "Memória vetorial" / RAG / bancos de memória para agentes | Busca semântica em muitas notas | 🚫 hype para este tamanho de projeto |

## Recomendação final

1. Agora: nada novo. Use o que já tem (Canva para pins, Typefully para o X, agendadores nativos).
2. Semana 1: conecte o **vidIQ no plano grátis** e gaste os créditos estudando canais de referência. Opcional: Apify com limite de US$ 5.
3. Fase 2 (se houver 3+ vídeos por dia em 4 redes): avalie o Postiz.

Fontes: vidiq.com/claude e vidiq.com/mcp · mindstudio.ai (preço do vidIQ MCP) · postiz.com/mcp e docs.postiz.com/mcp/introduction ·
activepieces.com (Apify MCP: o que faz e quanto custa) · buildtolaunch.substack.com (Canva MCP no plano grátis) ·
developers.tiktok.com (API privada sem auditoria).
