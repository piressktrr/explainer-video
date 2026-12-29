# Vídeos do canal

Aqui fica só o código que gera os vídeos do Por Trás da Data. **Para postar, use [`canais/por-tras-da-data/`](../canais/por-tras-da-data/)**: vídeos prontos, logo, banner, guia e fontes.

- `marca/`: código do logo, da capa do YouTube e do mascote (`node videos/marca/gerar.mjs`)
- `comum/`: kit padrão. `desenho.js` (2D), `tresd.js` (3D com o mesmo traço), `mundo.js` (cenários 3D: bonecos, casas, bichos, água, câmera), `video.js` (monta o vídeo)
- `NN-tema/`: um vídeo. `roteiro.txt`, `voz.mp3`, `narracao.json` (tempo de cada palavra) e `cenas.js`

## Vídeos do mundo (16 a 30)

No `cenas.js`, `mundo: true` liga o kit 3D. A música vem de `core/audio/world_audio.py`: `bgm: "mundo_japao"`, `"mundo_mexico"`, `"mundo_irlanda"` e outros 12 temas em `WORLD_BGM`. Os efeitos (sapo, trompete, gongo, sino, fogos...) estão em `WORLD_SFX`. Tudo é gerado por código, sem gravação de terceiros.

## Gerar um vídeo

```bash
node core/build-film.mjs videos/02-sete-ondas/index.html --aspect 9:16 --voice-file videos/02-sete-ondas/voz.mp3 --out out/02-sete-ondas.mp4
```

## Trocar o texto ou a voz

A voz e o `narracao.json` precisam ser gerados juntos. As cenas se ajustam sozinhas, desde que as frases citadas em `frases` (no `cenas.js`) continuem no roteiro.

```bash
python3 core/audio/tts_align.py --lang pt --rate +18% --script-file videos/02-sete-ondas/roteiro.txt --out-wav out/voz.wav --out-json videos/02-sete-ondas/narracao.json
```

Para ElevenLabs, acrescente `--engine elevenlabs --voice ID_DA_VOZ`. Depois converta com `ffmpeg -y -i out/voz.wav -b:a 128k videos/02-sete-ondas/voz.mp3`.

## Conferir

```bash
node core/render/readcheck.mjs videos/02-sete-ondas/index.html --aspect both
```
