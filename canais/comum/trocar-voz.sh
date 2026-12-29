#!/usr/bin/env bash
# Troca a narração por uma voz da ElevenLabs e recria o vídeo pronto (mp4 + capa). Gasta créditos: cerca de 1 por letra do roteiro.
# Uso: bash canais/comum/trocar-voz.sh [--so-voz] <pasta do vídeo> [outra pasta...]
#   bash canais/comum/trocar-voz.sh canais/*/0*                     os 12 vídeos dos canais novos (cerca de 17 mil letras)
#   bash canais/comum/trocar-voz.sh videos/[0-3]*                   os 30 do Por Trás da Data
# Voz padrão: Paulo Becker, masculina e brasileira (precisa de plano pago). Outra: ELEVENLABS_VOICE_ID=...
# Para no primeiro erro, para não gastar crédito à toa. O áudio já pago fica guardado e não é cobrado de novo na mesma máquina.
set -euo pipefail
cd "$(dirname "$0")/../.."
SO_VOZ=0; [ "${1:-}" = "--so-voz" ] && { SO_VOZ=1; shift; }
export ELEVENLABS_API_KEY="${ELEVENLABS_API_KEY:-proxy}" ELEVENLABS_SPEED="${ELEVENLABS_SPEED:-1.12}"
VOZ="${ELEVENLABS_VOICE_ID:-liAlPCvGDJ0qsfPupueo}"
for d in "$@"; do
  d="${d%/}"; e="$(basename "$d")"; tmp="$(mktemp -d)"
  python3 core/audio/tts_align.py --engine elevenlabs --voice "$VOZ" --lang pt --script-file "$d/roteiro.txt" --out-wav "$tmp/voz.wav" --out-json "$tmp/narracao.json" > /dev/null
  ffmpeg -v error -y -i "$tmp/voz.wav" -b:a 128k "$tmp/voz.mp3"
  cp "$tmp/narracao.json" "$tmp/voz.mp3" "$d/"; rm -f "$d/voz.wav"
  echo "voz ok: $d"
  if [ $SO_VOZ = 0 ]; then
    p="$(dirname "$d")/prontos/$e"; [[ $d == videos/* ]] && p="canais/por-tras-da-data/prontos/$e"; mkdir -p out "$p"
    node core/build-film.mjs "$d/index.html" --aspect 9:16 --voice-file "$tmp/voz.wav" --out "out/$e.mp4" > "out/$e.log" 2>&1 || { echo "vídeo falhou: veja out/$e.log"; exit 1; }
    ffmpeg -v error -y -i "out/$e.mp4" -c:v libx264 -preset fast -crf 27 -pix_fmt yuv420p -c:a copy -movflags +faststart "$p/$e.mp4"
    ffmpeg -v error -y -ss 1 -i "out/$e.mp4" -frames:v 1 -q:v 3 "$p/capa.jpg"
    echo "vídeo ok: $p"
  fi
  rm -rf "$tmp"
done
