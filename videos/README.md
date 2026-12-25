# Vídeos do canal

- `CANAL.md`: nome, bios, calendário de posts e plano de receita
- `FONTES.md`: de onde veio cada informação
- `marca/`: logo, capa do YouTube e mascote (`node videos/marca/gerar.mjs`)
- `comum/`: kit padrão. `desenho.js` (2D), `tresd.js` (3D com o mesmo traço), `video.js` (monta o vídeo)
- `NN-tema/`: um vídeo. `roteiro.txt`, `voz.mp3`, `narracao.json` (tempo de cada palavra) e `cenas.js`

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
