#!/usr/bin/env bash
# frames/%05d.png + assets/vo.mp3 + captions.ass  ->  out/final.mp4
set -euo pipefail
cd "$(dirname "$0")"
python3 src/captions.py
FPS=$(python3 -c "import json;print(json.load(open('config.json'))['fps'])")
FADE=$(python3 -c "import json;print(json.load(open('config.json'))['fade_out_seconds'])")
N=$(ls frames/*.png | wc -l)
DUR=$(python3 -c "print($N/$FPS)")
mkdir -p out
ffmpeg -y -framerate "$FPS" -i frames/%05d.png -i assets/vo.mp3 \
  -vf "eq=saturation=1.08:contrast=1.04,vignette=PI/5,ass=captions.ass:fontsdir=fonts,fade=t=out:st=$(python3 -c "print($DUR-$FADE)"):d=$FADE,format=yuv420p" \
  -af "apad,afade=t=out:st=$(python3 -c "print($DUR-$FADE)"):d=$FADE" -t "$DUR" \
  -c:v libx264 -preset slow -crf 14 -c:a aac -b:a 192k -movflags +faststart out/final.mp4
echo "done: out/final.mp4 ($N frames, ${DUR}s)"
