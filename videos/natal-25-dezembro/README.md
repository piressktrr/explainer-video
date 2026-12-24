# Quem inventou o 25 de dezembro?

Vídeo vertical de 73s. As cenas seguem os tempos de `narracao.json`, então voz e JSON devem ser gerados juntos:

```bash
python3 core/audio/tts_align.py --lang pt --rate +18% --script-file videos/natal-25-dezembro/roteiro.txt \
  --out-wav out/voz.wav --out-json videos/natal-25-dezembro/narracao.json
node core/build-film.mjs videos/natal-25-dezembro/index.html --aspect 9:16 --voice-file out/voz.wav --out out/natal-25-dezembro.mp4
```

`voz.mp3` é a narração usada na versão atual.

Fontes históricas:
- https://www.nationalgeographic.com/history/article/christmas-jesus-birthday-ancient-rome-saturnalia-sol-invictus
- https://www.biblicalarchaeology.org/daily/people-cultures-in-the-bible/jesus-historical-jesus/how-december-25-became-christmas/
- https://penelope.uchicago.edu/encyclopaedia_romana/calendar/invictus.html
