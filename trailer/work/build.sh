#!/bin/bash
# Сборка: куски без потерь -> один файл H.264 + звук
set -e
cd "$(dirname "$0")"
ls scenes/c*.mp4 | grep -v tmp | sed "s|^|file '$PWD/|; s|$|'|" > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -i mix.wav -map 0:v -map 1:a -vf "scale=in_range=tv:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709:flags=lanczos+accurate_rnd+full_chroma_int,format=yuv420p" -r 30 \
 -c:v libx264 -preset slow -crf "${CRF:-18}" -maxrate 24M -bufsize 36M -threads 2 -profile:v high -pix_fmt yuv420p -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
 -c:a aac -b:a 224k -ar 48000 -movflags +faststart -t 24 "../Трейлер канала.tmp.mp4"
mv "../Трейлер канала.tmp.mp4" "../Трейлер канала.mp4"
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,pix_fmt -show_entries format=duration,size,bit_rate -of compact "../Трейлер канала.mp4"
