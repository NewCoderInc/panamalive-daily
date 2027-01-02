#!/bin/bash
# Carousel as video: hold each slide, swipe to the next. No scrolling.
#
# The client's call, 26 November 2026: the daily reel should read like the
# carousel it accompanies rather than a tall page scrolling past. Feed it the
# day's slides in reading order and it holds each one, slides to the next, and
# lays the bed under the whole thing.
#
#   bash scripts/make_carousel_video.sh slide1.jpg slide2.jpg ... \
#        --audio assets/reel-bed.mp3 --out docs/<date>/<stem>_REEL.mp4
#
# $1.. = slide jpgs, then --audio FILE --out FILE
set -e
HOLD=5; XF=0.6; AUDIO=""; OUT=""; SLIDES=()
while [ $# -gt 0 ]; do
  case "$1" in
    --audio) AUDIO="$2"; shift 2;;
    --out) OUT="$2"; shift 2;;
    --hold) HOLD="$2"; shift 2;;
    *) SLIDES+=("$1"); shift;;
  esac
done
N=${#SLIDES[@]}
if [ "$N" -eq 0 ]; then echo "no slides given" >&2; exit 2; fi
IN=(); for s in "${SLIDES[@]}"; do IN+=(-loop 1 -t "$HOLD" -i "$s"); done
FC=""; PREV="[0:v]"; T=$HOLD
for ((i=1;i<N;i++)); do
  OFF=$(python3 -c "print(round($T-$XF,3))")
  FC+="${PREV}[${i}:v]xfade=transition=slideleft:duration=$XF:offset=$OFF[v$i];"
  PREV="[v$i]"; T=$(python3 -c "print(round($T+$HOLD-$XF,3))")
done
FC+="${PREV}format=yuv420p,fps=30[vout]"
echo "  $N slides, ${HOLD}s each, ${XF}s swipe -> ${T}s"
if [ -n "$AUDIO" ]; then
  ffmpeg -y -v error "${IN[@]}" -ss 24 -t "$T" -i "$AUDIO" \
    -filter_complex "$FC;[${N}:a]afade=t=in:st=0:d=0.6,afade=t=out:st=$(python3 -c "print(round($T-1.6,3))"):d=1.6,loudnorm=I=-14:TP=-1.5:LRA=11[aout]" \
    -map "[vout]" -map "[aout]" -c:v libx264 -preset medium -crf 20 -c:a aac -b:a 160k -ar 48000 -ac 2 -movflags +faststart -t "$T" "$OUT"
else
  ffmpeg -y -v error "${IN[@]}" -filter_complex "$FC" -map "[vout]" \
    -c:v libx264 -preset medium -crf 20 -movflags +faststart -t "$T" "$OUT"
fi
ls -la "$OUT"
