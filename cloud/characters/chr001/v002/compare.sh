#!/bin/sh
set -eu
ffmpeg -v error -nostdin -i "$1" -i "$2" -filter_complex "[0:v]crop=616:646:652:0[l];[1:v]crop=616:646:652:0[r];[l][r]hstack,format=rgb24,pad=1232:716:0:70:color=0x111820,drawbox=x=615:y=0:w=2:h=716:color=0x111820:t=fill,drawtext=font='DejaVu Sans':text='v001    /    F013':fontsize=24:fontcolor=white:x=32:y=22,drawtext=font='DejaVu Sans':text='v002    /    F013':fontsize=24:fontcolor=0xFFC287:x=648:y=22" -frames:v 1 -threads 2 "$3"
