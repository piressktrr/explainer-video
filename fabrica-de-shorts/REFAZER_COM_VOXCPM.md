# Refazer o Tico e a Casa Achada com a voz VoxCPM

A fábrica que gerou os 60 vídeos de `canais/historinhas-do-tico/` e `canais/casa-achada/`. A voz vem do VoxCPM2
(github.com/OpenBMB/VoxCPM, Apache 2.0, uso comercial permitido). Cada canal imita um áudio de `assets/vozes/`, criado no próprio
VoxCPM a partir de uma descrição (não é a voz de uma pessoa real):

| Canal | Voz | Arquivo |
|---|---|---|
| Historinhas do Tico | 12, mulher contando história | `assets/vozes/tico.wav` |
| Casa Achada | 10, mulher confiável | `assets/vozes/casa-achada.wav` |
| (guardada) | 9, homem calmo | `assets/vozes/homem-calmo.wav` |

Para trocar, mude `voz_referencia` do canal em `config/canais.toml`.

```
cd fabrica-de-shorts
pip install -r requirements-voxcpm.txt          # com NVIDIA, instale antes o torch com CUDA (pytorch.org)
pip install pillow requests soundfile scipy
python -m fabrica render --canal historinhas-br --refazer
python -m fabrica render --canal achados-br --refazer
python -m fabrica regras todos                  # tem que dar 0 quebras
python -m fabrica.exportar_canais               # copia para ../canais/<canal>/prontos/
```

- O modelo (uns 5 GB) é baixado do Hugging Face na primeira vez. Sem placa de vídeo, cada segundo de fala leva uns 4 segundos.
- Cada fala fica em `cache_voz/` (fora do git), então rodar de novo não refaz o que já saiu. Fala ruim: apague o arquivo dela e rode de novo.
- Faça commit só de `canais/historinhas-do-tico/prontos`, `canais/casa-achada/prontos` e `fabrica-de-shorts/memoria/sementes_usadas.json`.
- Os 30 vídeos da Casa Achada ainda precisam de produto real, foto do anúncio e link de afiliado antes de postar.
