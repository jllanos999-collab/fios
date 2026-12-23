#!/bin/bash
# voz + música/efectos -> mezcla.wav a -14 LUFS
cd "$1"; ffmpeg -hide_banner -y -i voz.wav -i musica.wav -filter_complex "[0:a]pan=stereo|c0=c0|c1=c0,volume=1.36dB[v];[1:a]volume=2.5dB[m];[v][m]amix=inputs=2:normalize=0:duration=longest,volume=-1.4dB,alimiter=limit=0.84:level=false:attack=4:release=80,ebur128=peak=true:framelog=quiet" -ar 48000 -c:a pcm_s16le mezcla.wav 2>&1 | grep -E "I:|LRA:|Peak:"
