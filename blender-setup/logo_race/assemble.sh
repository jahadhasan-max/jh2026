#!/usr/bin/env bash
# Film frames + brand card + score -> 1080p MP4.
# assemble.sh CONCEPT_ID FRAMES_DIR OUT.mp4
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); id=$1 frames=$(realpath "$2") out=$3
py=${BPY_PYTHON:-$HOME/.cache/blender-agent/venv-5.3.0/bin/python}
last=$(python3 -c "import json,sys;print(sum(s['frames'] for s in json.load(open(sys.argv[1]))['shots']))" "$here/concepts/$id.json")
for i in $(seq -f %04g 1 "$last"); do [ -s "$frames/$i.png" ] || { echo "missing frame $i"; exit 1; }; done
w=$(mktemp -d); trap 'rm -rf "$w"' EXIT
"$py" "$here/score.py" "$here/concepts/$id.json" "$w/a.wav"
node "$here/endcard.js" "$frames" "$last" "$w/card"
ffmpeg -v error -y -framerate 24 -start_number 1 -i "$frames/%04d.png" -framerate 24 -start_number $((last - 9)) -i "$w/card/%04d.png" -i "$w/a.wav" \
  -filter_complex "[0]trim=end_frame=$((last - 10)),scale=1920:1080:flags=lanczos,unsharp=5:5:0.5,format=yuv444p[f];[1]format=yuv444p[c];[f][c]concat=n=2:v=1,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]" \
  -map "[v]" -map 2:a -c:v libx264 -crf 17 -preset slow -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -af loudnorm=I=-14:TP=-1.5:LRA=11 -ar 48000 -c:a aac -b:a 192k -movflags +faststart -shortest "$out"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames -of compact "$out"
