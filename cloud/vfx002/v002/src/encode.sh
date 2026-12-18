#!/bin/bash
set -eu
# From package root. PNG input directory parameter. No frame interpolation or retiming.
mkdir -p deliver
ffmpeg -v warning -nostdin -y -framerate 24 -start_number 1 -i "$1/frame_%04d.png" -i base/WAI_VFX-002_Foley_v001.wav -map 0:v -map 1:a -vf 'scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p' -c:v libx264 -crf 13 -preset medium -threads 7 -color_primaries bt709 -colorspace bt709 -color_trc iec61966-2-1 -c:a aac -b:a 192k -ar 48000 -movflags +faststart -metadata title="WHERE AM I?   /   VFX-002     •     Probe v002 review" deliver/WAI_VFX-002_Probe_v002.mp4
ffmpeg -v warning -nostdin -y -framerate 24 -start_number 1 -i "$1/frame_%04d.png" -c:v libx264rgb -pix_fmt rgb24 -preset medium -crf 0 -threads 7 -an deliver/WAI_VFX-002_LosslessRGB_v002.mkv
