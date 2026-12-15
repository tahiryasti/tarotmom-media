#!/usr/bin/env bash
# Usage: tools/render_pickacard.sh specs/2026-12-02-pick.json videos/2026-12-02-pick.mp4
set -euo pipefail
SPEC="$1"; OUT="$2"; TMP=$(mktemp -d); D=26
python3 "$(dirname "$0")/make_pickacard.py" "$TMP/v.mp4" render "$SPEC"
python3 "$(dirname "$0")/make_music.py" "$TMP/a.wav" $D "$(basename "$OUT")"
ffmpeg -y -loglevel error -i "$TMP/a.wav" -c:a aac -b:a 192k "$TMP/a.m4a"
ffmpeg -y -loglevel error -i "$TMP/v.mp4" -i "$TMP/a.m4a" -map 0:v -map 1:a -c:v copy -shortest -movflags +faststart "$TMP/out.mp4"
mv "$TMP/out.mp4" "$OUT"; rm -rf "$TMP"; echo "wrote $OUT"
