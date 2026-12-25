# Os 10 dias que sumiram (Ano Novo e o calendário gregoriano)

Vídeo vertical de 77s. Voz e `narracao.json` devem ser gerados juntos:

```bash
python3 core/audio/tts_align.py --lang pt --rate +18% --script-file videos/ano-novo-calendario/roteiro.txt \
  --out-wav out/voz.wav --out-json videos/ano-novo-calendario/narracao.json
node core/build-film.mjs videos/ano-novo-calendario/index.html --aspect 9:16 --voice-file out/voz.wav --out out/ano-novo-calendario.mp4
```

Fontes:
- https://en.wikipedia.org/wiki/Calendar_(New_Style)_Act_1750
- https://www.nationalgeographic.com/history/article/the-new-year-once-started-in-march-heres-why
- https://penelope.uchicago.edu/encyclopaedia_romana/calendar/consuls.html
- https://blog.oup.com/2011/10/gregorian-calendar/
