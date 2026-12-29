# Ferramentas grátis por etapa (pesquisado em 24/12/2026)

✅ = já está no projeto e funciona · 🔧 = opcional, você liga quando quiser · ⚠️ = cuidado

| Etapa | Ferramenta | Custo e limite | Status |
|---|---|---|---|
| Ideia e roteiro | Agente (Claude Code até ~07/01; depois Gemini CLI/Antigravity, Codex, OpenCode) | Plano do agente | ✅ via `AGENTS.md` |
| Ideia e roteiro | API compatível com OpenAI: Gemini, Groq, OpenRouter, Ollama | Gemini e Groq têm cota grátis; Ollama é local | ✅ `config.toml` |
| Ideia e roteiro | Qualquer chat (modo manual) | Grátis | ✅ `provedor = "manual"` |
| Voz | **Kokoro 82M** (local, Apache 2.0, uso comercial ok) | Grátis, offline, roda na CPU; pt-BR, espanhol, inglês, francês, italiano, hindi, japonês | ✅ padrão |
| Voz | edge-tts (vozes neurais da Microsoft) | Grátis, online, **não oficial** (pode parar) | 🔧 `tts_motor = "edge"` |
| Voz | espeak-ng | Grátis, robótico | só teste |
| Animação | Motor **Traço Forte** (`fabrica/visual.py`) | Grátis, original, sem direitos de terceiros | ✅ |
| Imagens extras | Fotos do anúncio (achados) | Grátis | ✅ `estilo_imagem: moldura` |
| Imagens extras | Gemini, Google Flow, Bing Image Creator → filtro `tinta` | Grátis com limites diários | 🔧 |
| Vídeo de IA | Google Flow (≈50 créditos/dia, clipes curtos) | Grátis com limite; Kling/Hailuo grátis põem marca d'água e o Kling grátis não permite uso comercial | 🔧 ⚠️ |
| Legenda | ASS queimada pelo FFmpeg/libass, palavra por palavra | Grátis | ✅ |
| Montagem | FFmpeg + Pillow | Grátis | ✅ |
| Música | Biblioteca de áudio do YouTube, Pixabay Music | Grátis (confira a licença de cada faixa) | 🔧 `assets/musica/` |
| Miniatura | Gerada junto (vertical e 16:9) | Grátis | ✅ |
| Aprovação | Painel local (`python -m fabrica painel`) | Grátis | ✅ |
| Agendar/postar | Agendador nativo de cada rede | Grátis | ✅ recomendado na fase 1 |
| Agendar/postar | Postiz (open source, auto-hospedado com Docker) + MCP | Grátis self-host; precisa das APIs de cada rede | 🔧 fase 2 |
| Agendar/postar | API do YouTube | 100 uploads/dia num projeto novo | 🔧 `python -m fabrica youtube` |

## Por que postar manualmente na fase 1

Cada rede exige aprovação para postar por API (detalhes em `docs/PLATAFORMAS.md`): o TikTok deixa tudo privado até
uma auditoria, o Pinterest só cria pins de teste até liberar o acesso padrão, o Instagram exige conta profissional, app
na Meta e o vídeo num link público, e o X cobra por post. Com 3 vídeos por dia, postar à mão leva ~2 a 3 min por vídeo
por rede, e o agendador nativo de cada uma é grátis. Automatize a postagem só quando o volume justificar.

## Fontes

- Kokoro: modelo em github.com/thewh1teagle/kokoro-onnx (testado aqui em pt-BR, inglês e espanhol).
- Cotas do Gemini CLI: geminicli.com/docs/resources/quota-and-pricing (1.000 req/dia com conta Google pessoal, 250/dia com chave grátis; o site diz que, para o plano grátis, o Gemini CLI foi substituído pelo Antigravity CLI em 18/06/2026).
- Gemini compatível com OpenAI: ai.google.dev/gemini-api/docs/openai (base_url `https://generativelanguage.googleapis.com/v1beta/openai/`).
- Google Flow, Kling e Hailuo: levantamento da pesquisa de nichos (LzyPrompt, 09/10/2026).
