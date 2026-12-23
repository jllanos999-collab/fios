#!/bin/bash
# une las tomas, quema los subtítulos y pone el audio: montar.sh <carpeta de trabajo> <salida.mp4>
set -e
D=$1; N=$(ls $D/tomas/t???.mp4 | wc -l); [ "$N" = 107 ] || { echo "faltan tomas: hay $N de 107"; exit 1; }
ls $D/tomas/t???.mp4 | sed "s/.*/file '&'/" > $D/lista.txt
ffmpeg -y -loglevel error -stats -f concat -safe 0 -i $D/lista.txt -i $D/mezcla.wav -map 0:v -map 1:a -vf "ass=$D/subs.ass:fontsdir=/usr/share/fonts/opentype/inter,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -r 24 \
 -c:v libx264 -preset medium -crf 18 -g 48 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 256k -movflags +faststart \
 -metadata title="Todo lo que tienes que saber si quieres ser rico | Verdades que nadie te cuenta" "$2"
ffprobe -v error -show_entries format=duration,size:stream=codec_name,width,height,nb_frames -of default=nw=1 "$2"
