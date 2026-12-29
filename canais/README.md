# Canais novos

| Canal | Ideia | Guia | Vídeos prontos | Marca |
|---|---|---|---|---|
| **Exagerópolis** | Cidade absurda: e se 1 milhão de pessoas fizessem tudo junto? | [CANAL.md](exageropolis/CANAL.md) | [6 vídeos](exageropolis/prontos/) | [logo, banner, mascote](exageropolis/marca/) |
| **A Casa do Troco** | Casa absurda onde nada passa de R$ 20 | [CANAL.md](casa-do-troco/CANAL.md) | [6 vídeos](casa-do-troco/prontos/) | [logo, banner, mascote](casa-do-troco/marca/) |

De onde veio cada fato e preço: [FONTES.md](FONTES.md).

Para refazer: `node canais/comum/gerar-marca.mjs` (imagens) e `node core/build-film.mjs canais/<canal>/<vídeo>/index.html --aspect 9:16 --voice-file canais/<canal>/<vídeo>/voz.mp3 --out out/<vídeo>.mp4` (vídeo).
