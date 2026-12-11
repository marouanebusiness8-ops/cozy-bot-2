#!/usr/bin/env bash
# Lanceur unique du projet Cozy Bot.
#   ./run.sh            -> video de 3 h + upload YouTube
#   ./run.sh --test     -> clip de test de 18 s, pas d'upload
#   ./run.sh --render   -> video complete mais pas d'upload
set -euo pipefail
cd "$(dirname "$0")"

TEST=0
UPLOAD=1
for arg in "$@"; do
  case "$arg" in
    --test)   TEST=1; UPLOAD=0 ;;
    --render) UPLOAD=0 ;;
    *) echo "argument inconnu: $arg"; exit 2 ;;
  esac
done

command -v ffmpeg >/dev/null || { echo "ffmpeg manquant: sudo dnf install ffmpeg"; exit 1; }
command -v npx    >/dev/null || { echo "node/npm manquant"; exit 1; }

# node_modules : reinstalle seulement s'il manque (npm ci prend ~4 min)
if [ ! -d remotion-scene/node_modules/remotion ]; then
  echo "== Installation des dependances Remotion (une seule fois) =="
  ( cd remotion-scene && npm ci )
fi

if [ "$TEST" = "1" ]; then
  echo "== Mode TEST : clip de 18 s =="
  TEST_MODE=true ./venv/bin/python generator.py || python3 generator.py
else
  echo "== Mode PRODUCTION : ${VIDEO_DURATION_MINUTES:-180} min =="
  ./venv/bin/python generator.py || python3 generator.py
fi

if [ "$UPLOAD" = "1" ]; then
  echo "== Upload YouTube =="
  ./venv/bin/python youtube_uploader.py || python3 youtube_uploader.py
else
  echo "== Upload ignore. Fichier: cozy_room_ambience.mp4 =="
fi
