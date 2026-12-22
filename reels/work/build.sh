#!/bin/bash
# склейка кусков + звук -> готовый MP4
cd "$(dirname "$0")"; python3 render.py join >/dev/null 2>&1
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -i mix.wav -map 0:v -map 1:a -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -preset slow -crf 17 -maxrate 14M -bufsize 20M -profile:v high -level 4.2 -r 30 -g 60 -threads 2 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -color_range tv -c:a aac -b:a 192k -ar 48000 -movflags +faststart -t 26.066667 "../Рилс - Кто ворует носки.mp4"
