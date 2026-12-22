#!/bin/bash
# seq.sh chunkA chunkB каждый_n_кадр колонок ширина out
rm -rf test/seq; mkdir -p test/seq
for i in $(seq -f %02g $1 $2); do [ -f chunks/c$i.mkv ] && ffmpeg -y -loglevel error -i chunks/c$i.mkv -vf "select='not(mod(n,$3))',scale=$5:-2" -vsync 0 test/seq/$i-%03d.jpg; done
python3 sheet.py $6 $4 $5 test/seq/*.jpg
