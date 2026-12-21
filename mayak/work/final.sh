#!/bin/bash
# склейка кусков + звук -> готовый MP4 (два прохода под размер < 100 МБ)
set -e
cd "$(dirname "$0")"; OUT="../../Маяк и светлячки.mp4"
ls scenes/c???.mp4 | sed "s#scenes/\(.*\)#file '\1'#" > scenes/all.txt
V="-c:v libx264 -preset slow -b:v 1500k -maxrate 5000k -bufsize 10000k -g 90 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -aq-mode 3"
ffmpeg -y -loglevel error -f concat -safe 0 -i scenes/all.txt $V -pass 1 -passlogfile scenes/pl -an -f null /dev/null
ffmpeg -y -loglevel error -f concat -safe 0 -i scenes/all.txt -i mix.wav -map 0:v -map 1:a $V -pass 2 -passlogfile scenes/pl -c:a aac -b:a 160k -movflags +faststart "$OUT.tmp.mp4"
mv "$OUT.tmp.mp4" "$OUT"; echo DONE; ls -la "$OUT"
