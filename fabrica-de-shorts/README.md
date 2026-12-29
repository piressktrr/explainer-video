# Fábrica de Shorts 🎬

Vídeos verticais curtos **sem rosto e sem a sua voz**, com animação própria no estilo **Traço Forte**,
voz sintética grátis e local, legenda animada palavra por palavra e uma **fila de aprovação**.
Funciona com qualquer IA (Claude, Gemini, Codex, modelos locais ou só copiando e colando num chat).

```
ideia → roteiro (IA) → voz (Kokoro, local) → animação Traço Forte → legenda → video.mp4 + capa + textos
      → fila/pendentes → você aprova no painel → posta (manual ou agendado) → anota números → a IA aprende
```

## Comece por aqui

1. **Montar no PC:** [docs/GUIA_DE_MONTAGEM.md](docs/GUIA_DE_MONTAGEM.md)
2. **Revisar a fila de hoje:** duplo clique em `painel.bat` (ou `python -m fabrica painel`)
3. **Rotina de 1 hora por dia:** [docs/ROTINA_DIARIA.md](docs/ROTINA_DIARIA.md)
4. **Onde o projeto está:** [memoria/ESTADO.md](memoria/ESTADO.md)

## O que tem na fila agora (24/12)

Veja [fila/CALENDARIO.md](fila/CALENDARIO.md) e a prévia [fila/PREVIA.png](fila/PREVIA.png): historinhas do Tico, achados (provisórios),
curiosidades (pt e es), reflexões de fé, tutorial de IA (provisório), amostra de história para dormir em inglês (vídeo longo),
2 compilados de música (lo-fi na chuva e taverna medieval) e 14 posts do X.

## Documentação

| Arquivo | Assunto |
|---|---|
| [AGENTS.md](AGENTS.md) | Instruções para qualquer agente de IA (Claude Code, Gemini CLI, Codex...) |
| [estilo/GUIA_DE_ESTILO.md](estilo/GUIA_DE_ESTILO.md) | Estilo Traço Forte e o mascote Tico |
| [docs/FERRAMENTAS.md](docs/FERRAMENTAS.md) | Ferramentas grátis por etapa, com limites |
| [docs/PLATAFORMAS.md](docs/PLATAFORMAS.md) | O que cada rede exige para postar por API e para pagar |
| [docs/ALTERNATIVAS_IA.md](docs/ALTERNATIVAS_IA.md) | Como continuar depois do Claude |
| [docs/MCPS_E_FERRAMENTAS.md](docs/MCPS_E_FERRAMENTAS.md) | MCPs que valem a pena e o que é hype (vidIQ, Postiz, Canva...) |
| [docs/MUSICA.md](docs/MUSICA.md) | Compilados longos de música (lo-fi, jazz, taverna medieval) com música e arte originais |

## Comandos principais

```
python -m fabrica status            python -m fabrica painel
python -m fabrica render            python -m fabrica render ID --refazer
python -m fabrica novo roteiro.json python -m fabrica validar
python -m fabrica aprovar ID        python -m fabrica recusar ID --motivo "..."
python -m fabrica regras todos      # confere as 5 regras de criação (memoria/REGRAS_DE_CRIACAO.md)
python -m fabrica roteiro --canal historinhas-br --tema "Tico vira chef"
python -m fabrica compilado --canal taverna-en --faixas 45 --minutos 4 --clima medieval --nome "Rainy Night at Tico's Tavern"
python -m fabrica novo-canal ID --idioma es --nicho "..."      # nova linha de conteúdo
```

## Licenças

Código: seu. Fonte Inter: SIL Open Font License (em `assets/fonts`). Modelo de voz Kokoro: Apache 2.0 (uso comercial permitido).
Toda a arte é gerada pelo código deste projeto.
