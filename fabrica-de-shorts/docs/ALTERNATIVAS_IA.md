# Depois do Claude: como continuar com outra IA

A fábrica não depende de nenhuma IA específica. A IA só faz uma coisa: **escrever o roteiro em JSON** (e ideias).
Voz, animação, legenda, fila e painel rodam no seu PC, sem IA nenhuma.

## As opções, da mais parecida com o Claude Code à mais simples

| Opção | Como roda o fluxo | Custo | Bom para |
|---|---|---|---|
| **Gemini CLI / Antigravity CLI** (Google) | Agente no terminal, lê `AGENTS.md`/`GEMINI.md`, roda os comandos sozinho | Grátis com conta Google (cota diária). O site oficial diz que no plano grátis o Gemini CLI virou Antigravity CLI em 18/06/2026 | Substituto direto do Claude Code |
| **OpenAI Codex CLI** | Agente no terminal, lê `AGENTS.md` | Incluído em planos pagos do ChatGPT | Se você tiver ChatGPT pago |
| **OpenCode / Aider** (open source) | Agente no terminal, plugado em qualquer API (Gemini, Groq, OpenRouter, Ollama) | Grátis + custo da API (pode ser zero) | Agente grátis com modelo grátis |
| **API do Gemini (AI Studio)** | `provedor = "gemini"` + `GEMINI_API_KEY` no `.env` → `python -m fabrica roteiro ...` | Cota grátis | Rodar sem agente, por comando ou agendado |
| **Groq / OpenRouter** | `provedor = "groq"` ou `"openrouter"` | Cota grátis / modelos `:free` | Alternativa se o Gemini limitar |
| **Ollama** (modelo local) | `provedor = "ollama"` | Grátis, offline | Sem internet e sem limite; roteiro fica mais fraco em modelos pequenos |
| **Qualquer chat** (Gemini, ChatGPT, DeepSeek, Claude grátis) | `provedor = "manual"`: o prompt vai para `fila/_prompts/`, você cola no chat e importa a resposta | Grátis | Sempre funciona |

## Como trocar

1. Abra `config/config.toml` e mude só `provedor = "..."`.
2. Se a opção pedir chave, crie a chave no site do provedor e coloque no `.env` (ex.: `GEMINI_API_KEY=...`).
3. Confira o nome do modelo atual no site do provedor e ajuste `modelo` (os nomes mudam com frequência).
4. Teste: `python -m fabrica roteiro --canal historinhas-br --tema "Tico tenta cozinhar"`.

## Agentes: o que eles precisam saber

Todos os agentes de terminal procuram um arquivo de instruções. Este projeto tem:
- `AGENTS.md` (padrão aberto, lido por Codex, OpenCode, Cursor, Gemini CLI e outros)
- `CLAUDE.md` e `GEMINI.md` (apontam para o `AGENTS.md`)

A memória do projeto é a pasta `memoria/`, em markdown. Qualquer agente lê e atualiza.
Não há banco de dados nem MCP obrigatório: isso é de propósito, para funcionar com qualquer IA.

## Dica de qualidade

Modelos menores escrevem roteiros mais fracos. Duas coisas ajudam muito:
- Mantenha `memoria/APRENDIZADOS.md` atualizado (todo prompt leva o fim dele) e recuse com motivo no painel.
- Peça 3 roteiros e escolha 1. O validador (`python -m fabrica validar`) pega erros de formato de qualquer IA.
