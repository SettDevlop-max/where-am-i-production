#!/bin/bash
# FFmpeg 7.1 can omit the requested sRGB transfer and primaries on RGB PNG input.
# Set both the SPS and container metadata without re-encoding. Keep the sources intact.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p tagged
for kind in Effect Control AB;do
    f=WAI_VFX-001_${kind}_v002.mp4
    ffmpeg -n -v error -i "deliver/$f" -map 0:v:0 -c:v copy -bsf:v h264_metadata=colour_primaries=1:transfer_characteristics=13:matrix_coefficients=1:video_full_range_flag=0 -color_primaries bt709 -color_trc iec61966-2-1 -colorspace bt709 -color_range tv -movflags +faststart+write_colr "tagged/$f"
    ffprobe -v error -show_entries stream=codec_name,pix_fmt,color_primaries,color_transfer,color_space,color_range,nb_frames -of json "tagged/$f"
done
