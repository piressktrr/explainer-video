# Compilados de música (lo-fi, jazz chill, taverna medieval)

Formato: vídeo longo no YouTube (1 a 3 horas), uma cena animada em loop + música contínua + lista de faixas com minutagem.
Exemplos de amostra na fila (24/12): **"Lofi para estudar na chuva"** (10 min) e **"Rainy Night at Tico's Tavern"** (6 min).

## Comando

```
python -m fabrica compilado --canal lofi-br --faixas 30 --minutos 3 --clima chuva --nome "Lofi para estudar na chuva"
python -m fabrica compilado --canal taverna-en --faixas 45 --minutos 4 --clima medieval --nome "Rainy Night at Tico's Tavern"
```

- `--clima`: `estudo`, `chuva`, `jazz`, `dormir` (lo-fi com o Tico de fone no quarto) ou `medieval` (taverna com lareira).
- `--ambiente`: `chuva`, `lareira` ou `chuva+lareira` (o medieval já vem com os dois).
- 3 horas = `--faixas 45 --minutos 4`. Leva poucos minutos no seu PC: a música é gerada rápido e o vídeo só repete o loop.
- Sai na fila: `video.mp4`, `miniatura_16x9.png`, `POSTAR.md` com título, descrição e **lista de faixas com minutagem**.

## De onde vem cada parte (tudo grátis)

| Parte | Ferramenta | Licença / uso comercial | Status |
|---|---|---|---|
| Música | **Gerador por código do projeto** (`fabrica/musica.py`): piano elétrico, baixo, bateria e flauta (lo-fi); alaúde por síntese de corda, bordão e tambor em modos medievais (taverna) | Você é dono: composição por regras, sem modelo treinado em música alheia e sem samples | ✅ funciona hoje, inclusive na nuvem |
| Música (mais rica) | **ACE-Step 1.5** (open source; a página do projeto fala em menos de 4 GB de placa de vídeo) | Licença aberta (a versão 1 é Apache 2.0; a 1.5 é descrita como MIT): uso comercial permitido. Confira o arquivo LICENSE do repositório | 🔧 roda no seu PC se ele tiver placa de vídeo NVIDIA |
| Música | Suno (plano grátis) | **Não pode usar comercialmente** no plano grátis; o Pro custa a partir de US$ 8 a 10/mês | 🚫 para monetizar |
| Música | Biblioteca de áudio do YouTube | Grátis, mas compilado só de faixas da biblioteca corre risco de "conteúdo reutilizado" | ⚠️ |
| Som ambiente | **Sintetizado pelo projeto** (chuva e lareira) | Seu | ✅ |
| Som ambiente | Freesound.org | Use só sons CC0 (sem atribuição) ou CC-BY (com crédito na descrição); evite CC-BY-NC | 🔧 precisa de conta (é com você) |
| Arte e animação | **Motor Traço Forte** (`fabrica/loop_lofi.py`): quarto lo-fi e taverna, com o Tico | Seu | ✅ |
| Montagem | FFmpeg | Grátis | ✅ |

## Usar o ACE-Step no lugar da música do projeto (opcional)

1. Veja se o PC tem placa NVIDIA (Gerenciador de Tarefas → Desempenho → GPU). Sem placa de vídeo, fique com o gerador do projeto.
2. Instale pelo repositório oficial (github.com/ace-step) ou pelo ComfyUI, que tem modelo pronto para ACE-Step.
3. Gere faixas instrumentais (ex.: "medieval tavern, lute, hurdy-gurdy, frame drum, warm, instrumental" ou "lofi hip hop, rhodes, vinyl, mellow, instrumental").
4. Salve as faixas em `assets/musica/compilado/` e me peça (ou a qualquer agente) para montar o compilado com essas faixas.
   (A ligação automática dessa pasta com o comando `compilado` é um próximo passo simples, ainda não feito.)

## Regras do YouTube que importam aqui

- Música feita **inteiramente por IA** não recebe a parte de assinaturas do YouTube Premium e do YouTube Music (mudança em andamento em dez/2026, Tubefilter, 07/12/2026). Anúncios continuam. A música gerada pelas regras deste projeto é composição sua, não de um modelo de IA, mas declare com honestidade se o YouTube perguntar.
- Loop + música é o formato padrão de canais de lo-fi; o que derruba monetização é **repetir o mesmo vídeo**. Varie: clima, cena, título, seed (cada seed gera faixas novas) e duração.
- Não use personagens ou músicas de terceiros (Tom e Jerry, trilhas de filme, jogos). O Tico e as cenas são originais.

## Ideias de linha (para a pesquisa ranquear e você testar)

- Taverna medieval com chuva e lareira (EN): fantasia, RPG, leitura. 1 vídeo de 3 h por semana.
- Lo-fi para estudar (PT e EN): quarto do Tico em climas diferentes (chuva, noite estrelada, madrugada).
- Jazz de café chuvoso (EN): `--clima jazz --ambiente chuva`.
- Música para dormir (EN): `--clima dormir`, 3 h, cena mais escura.
