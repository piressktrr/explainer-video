# Canais: tudo pronto para postar

Uma pasta por canal. Em cada uma: `prontos/` (vídeo, capa e legenda), `marca/` (logo, banner e mascote), `CANAL.md` (nome, bios e calendário) e `FONTES.md`.

| Canal | Vídeos | Marca | Guia |
|---|---|---|---|
| **Por Trás da Data** | [30 vídeos + 2 extras](por-tras-da-data/prontos/) | [logo, banner, mascote](por-tras-da-data/marca/) | [CANAL.md](por-tras-da-data/CANAL.md) |
| **Exagerópolis** | [6 vídeos](exageropolis/prontos/) | [logo, banner, mascote](exageropolis/marca/) | [CANAL.md](exageropolis/CANAL.md) |
| **A Casa do Troco** | [6 vídeos](casa-do-troco/prontos/) | [logo, banner, mascote](casa-do-troco/marca/) | [CANAL.md](casa-do-troco/CANAL.md) |
| **Historinhas do Tico** | [30 vídeos](historinhas-do-tico/prontos/) | [logo e capas](historinhas-do-tico/marca/) | [CANAL.md](historinhas-do-tico/CANAL.md) |
| **Casa Achada** | [30 vídeos](casa-achada/prontos/), cada um precisa de produto e link antes de postar | [logo e capas](casa-achada/marca/) | [CANAL.md](casa-achada/CANAL.md) |

Historinhas do Tico (12h) e Casa Achada (18h) postam um vídeo por dia a partir de ter 29/12; o calendário de cada um está no CANAL.md.

## Primeiras semanas

| Dia | Por Trás da Data | Exagerópolis | A Casa do Troco |
|---|---|---|---|
| ter 29/12 | 01 (12h) e 02 (19h) | | |
| qua 30/12 | 03 | | |
| qui 31/12 | 04 (12h) e 05 (19h) | | |
| sex 01/01 | 06 | | |
| sáb 02/01 | 07 | | |
| dom 03/01 | 08 | | |
| seg 04/01 | 09 | 01 | |
| ter 05/01 | 10 | | 01 |
| qui 07/01 | | 02 ou 03, o mais votado | |
| sex 08/01 | | | 02 ou 03, o mais votado |
| seg 11/01 | 11 | o outro | |
| ter 12/01 | | | o outro |
| qui 14/01 | | 04 ou 05, o mais votado | |
| sex 15/01 | | | 04 ou 05, o mais votado |
| seg 18/01 | 12 | o outro | |
| ter 19/01 | | | o outro |
| qui 21/01 | | 06 | |
| sex 22/01 | | | 06 |

Sem horário marcado, poste às 19h. Os vídeos 01 a 05 do Por Trás da Data precisam sair até 31/12. Os textos prontos para o YouTube estão em [YOUTUBE-SEMANA-1.md](por-tras-da-data/YOUTUBE-SEMANA-1.md).

## Para refazer

- `node canais/comum/gerar-marca.mjs`: imagens de Exagerópolis e da Casa do Troco
- `node core/build-film.mjs canais/<canal>/<vídeo>/index.html --aspect 9:16 --voice-file canais/<canal>/<vídeo>/voz.mp3 --out out/<vídeo>.mp4`: um vídeo
- As pastas numeradas fora de `prontos/` são o código de cada episódio. O código do Por Trás da Data fica em `videos/`.
