# Refazer o Tico e a Casa Achada com a voz Chatterbox

A fábrica que gerou os 60 vídeos de `canais/historinhas-do-tico/` e `canais/casa-achada/`. Os dois canais já estão configurados
com `tts_motor = "chatterbox"` em `config/canais.toml` (Tico com `chatterbox_exagero = 0.6`, Casa Achada com 0.45, voz padrão do
Chatterbox; para imitar outra voz, ponha um wav de 5 a 15 s de quem autorizou em `assets/vozes/` e o caminho em `voz_referencia`).

Na raiz do repositório:

```
cd fabrica-de-shorts
pip install -r requirements.txt
pip install -r requirements-chatterbox.txt      # com NVIDIA, instale antes o torch com CUDA (pytorch.org)
python -m fabrica baixar-modelos                # Kokoro, só usado se o Chatterbox falhar ao importar
python -m fabrica render --canal historinhas-br --refazer
python -m fabrica render --canal achados-br --refazer
python -m fabrica regras todos                  # tem que dar 0 quebras
python -m fabrica.exportar_canais               # copia para ../canais/<canal>/prontos/
```

- O Chatterbox baixa o modelo do Hugging Face (huggingface.co, uns 3 GB) na primeira vez.
- Se aparecer "Chatterbox nao instalado ... usando o Kokoro", a voz não foi trocada: corrija a instalação e rode de novo.
- Cada fala fica em `cache_voz/` (fora do git), então rodar de novo não refaz o que já saiu.
- Depois de exportar, confira 2 ou 3 vídeos ouvindo, e faça commit só de `canais/historinhas-do-tico/prontos`, `canais/casa-achada/prontos`
  e `fabrica-de-shorts/memoria/sementes_usadas.json`. Os vídeos de `fila/` ficam fora do git (.gitignore).
- Os 30 vídeos da Casa Achada ainda precisam de produto real, foto do anúncio e link de afiliado antes de postar.
