#!/bin/bash
# final.sh WORK_DIR PYTHON OUT.mp4 -- composite every frame in parallel, then encode with the score
W=$1; PY=$2; OUT=$3; D=$(dirname "$0")
for i in 0 1 2 3; do $PY "$D/comp.py" "$W" "$W/out" $i 590 4 & done; wait
$PY "$D/score.py" "$W/score.wav"
ffmpeg -hide_banner -loglevel error -y -framerate 24 -i "$W/out/f%04d.png" -i "$W/score.wav" -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" \
  -c:v libx264 -preset slow -crf 15 -tune film -x264-params "aq-mode=3:aq-strength=0.9:deblock=-1,-1" -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv \
  -af "loudnorm=I=-15:TP=-1.2:LRA=9" -ar 48000 -c:a aac -b:a 320k -movflags +faststart -shortest "$OUT"
