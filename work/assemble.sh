set -e
cd /home/user/OpenChat/work
{ echo "file 'scenes/a_title.mp4'"; for i in $(seq -w 0 37); do echo "file 'scenes/s$i.mp4'"; done; } > list.txt
ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy video_only.mp4
ffmpeg -y -loglevel error -i voice.wav -i sfx.wav -filter_complex "[0:a][1:a]amix=inputs=2:normalize=0:duration=first,loudnorm=I=-18:TP=-1.5,aresample=48000" -ac 2 mix.wav
ffmpeg -y -loglevel error -i video_only.mp4 -i mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart -shortest "../Козы на крыше бани.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 "../Козы на крыше бани.mp4"
ffprobe -v error -select_streams v -count_packets -show_entries stream=nb_read_packets,width,height -of csv=p=0 "../Козы на крыше бани.mp4"
ffprobe -v error -show_entries format=duration -of csv=p=0 mix.wav
