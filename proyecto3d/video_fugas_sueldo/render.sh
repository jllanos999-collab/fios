S=/tmp/claude-0/s/947719347072/scratchpad; cd /home/user/fios/proyecto3d/video_fugas_sueldo; export MUESTRAS=2
for m in impar par; do
  printf '%s\n' A B C D E F G H I J K L M | xargs -P 2 -I{} sh -c "$S/bl/bin/python tomas.py {} $S/v5/frames 100 $m > $S/v5/frames/{}_$m.log 2>&1"
  echo "pasada $m: $(ls $S/v5/frames/f_*.png | wc -l) cuadros $(date +%T)"; grep -L LISTO $S/v5/frames/*_$m.log
done
