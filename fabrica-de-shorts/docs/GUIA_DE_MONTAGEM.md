# Guia de montagem passo a passo (Windows)

Tempo: uns 30 minutos na primeira vez. Depois, o dia a dia é abrir o painel.

## 1. Copiar o projeto para o seu PC

1. Copie a pasta `fabrica-de-shorts` para `D:\projetos\fabrica-de-shorts` (o HD de 1 TB: vídeos ocupam espaço; o SSD de 128 GB fica livre).
2. A pasta já vem com o modelo de voz em `modelos/` (~350 MB). Se não vier, o instalador baixa.

## 2. Instalar os dois programas base (uma vez)

Abra o **PowerShell** e rode:

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
winget install Git.Git
```

Feche e abra o PowerShell de novo (para o Windows achar os programas). Confira:

```powershell
py -3.12 --version
ffmpeg -version
```

Use o Python 3.12: o Kokoro (voz) depende do onnxruntime, que é mais estável no 3.12 do que em versões mais novas.

## 3. Instalar a fábrica

```powershell
cd D:\projetos\fabrica-de-shorts
powershell -ExecutionPolicy Bypass -File .\instalar.ps1
```

O script cria um ambiente isolado (`.venv`) dentro da pasta, instala as bibliotecas e copia
`config\config.exemplo.toml` → `config\config.toml` e `.env.exemplo` → `.env`.

## 4. Testar

```powershell
.\.venv\Scripts\Activate.ps1
python -m fabrica status
python -m fabrica teste-voz --canal curiosidades-br "Testando a voz da fábrica."
```

Abra `teste_voz.wav`. Se ouvir a voz, está tudo certo.

## 5. Usar no dia a dia

- **Duplo clique em `painel.bat`**: abre `http://localhost:8765` com os vídeos pendentes, player, roteiro e textos de cada rede.
  Aprove ou recuse (escreva o motivo: a IA lê os motivos na próxima vez).
- **Duplo clique em `render.bat`**: gera os vídeos pendentes que ainda não têm vídeo.
- Para postar: abra a pasta do vídeo aprovado, use `video.mp4` e copie os textos de `POSTAR.md`.

## 6. Preencher um achado (canal de afiliado)

1. Abra `fila\pendentes\<id>\roteiro.json`. Na lista `produtos`, cada item tem `busca` (termo para procurar na Shopee).
2. Escolha um produto real. Salve a foto do anúncio como `produtos\1.jpg` (2.jpg, 3.jpg...).
3. Troque `"preco": "R$ ??"` pelo preço do anúncio e `"link"` pelo seu link de afiliado. Mude `"provisorio": true` para `false`.
4. `python -m fabrica render <id> --refazer`.

## 7. Gerar conteúdo novo

Três jeitos, do mais automático ao mais manual:

1. **Com um agente** (Claude Code agora; Gemini CLI/Antigravity, Codex ou OpenCode depois): abra o agente na pasta e peça
   "gere 3 roteiros para o canal historinhas-br e renderize". Ele lê `AGENTS.md` e faz tudo.
2. **Com uma API grátis** (Gemini, Groq, OpenRouter) ou modelo local (Ollama): ponha a chave no `.env`,
   escolha o `provedor` em `config\config.toml` e rode `python -m fabrica roteiro --canal historinhas-br --tema "Tico vira chef"`.
3. **Manual, com qualquer chat**: deixe `provedor = "manual"`. O comando salva o prompt em `fila\_prompts\`.
   Cole num chat de IA, salve a resposta (o JSON) num arquivo e rode `python -m fabrica novo arquivo.json`.

Detalhes de cada IA em `docs/ALTERNATIVAS_IA.md`.

## 8. Guardar no Git e no GitHub (recomendado)

```powershell
git add -A
git commit -m "fila do dia"
```

Os vídeos, o modelo de voz e o `.env` ficam fora do git (`.gitignore`). Se quiser, crie um repositório **privado** no GitHub
e envie (`git remote add origin ...` e `git push`): assim a memória do projeto fica acessível para qualquer agente na nuvem.

## Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| `ffmpeg não é reconhecido` | PowerShell aberto antes da instalação | Feche e abra o PowerShell |
| Erro ao carregar o Kokoro | Python 3.13+ sem onnxruntime compatível | Use Python 3.12 (`py -3.12 -m venv .venv`) |
| Sem voz, mas vídeo gera | Modelo não baixado | `python -m fabrica baixar-modelos` |
| Acentos estranhos no terminal | Página de código do Windows | Rode `chcp 65001` antes |
| Legenda sem a fonte certa | Pasta `assets\fonts` faltando | Copie de novo a pasta do projeto |
| Render lento | CPU | Normal: ~2 a 3 min por vídeo de 40 s; rode à noite com `render.bat` |
