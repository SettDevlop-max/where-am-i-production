#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
python -c "import json;d=json.load(open('audit/full.json'));assert d['result']=='PASS' and len(d['rows'])==192"
mkdir -p deliver
flags=(-frames:v 192 -an -vf 'scale=in_range=full:out_range=tv:out_color_matrix=bt709:flags=accurate_rnd+full_chroma_int,format=yuv420p,setsar=1' -c:v libx264 -preset fast -crf 14 -threads 7 -g 48 -keyint_min 24 -sc_threshold 0 -pix_fmt yuv420p -color_range tv -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 -movflags +faststart)
for kind in Effect Control;do
  dest="deliver/WAI_VFX-001_${kind}_v002.mp4"
  if ! test -e "$dest";then
    ffmpeg -v warning -n -threads 3 -framerate 24 -start_number 1 -i "frames/${kind}_%04d.png" "${flags[@]}" "$dest"
  fi
done
if ! test -e deliver/WAI_VFX-001_AB_v002.mp4;then
  python src/review.py video | ffmpeg -v warning -n -f rawvideo -pixel_format rgb24 -video_size 1920x1080 -framerate 24 -i pipe:0 "${flags[@]}" deliver/WAI_VFX-001_AB_v002.mp4
fi
