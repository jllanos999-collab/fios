"""Dibuja el video toma por toma; cada toma es un archivo, así un arreglo solo repite su toma.
python render.py <sets> <salida> [ids de toma separados por coma]   (lanzar 2 o 3 procesos a la vez: se reparten el trabajo)"""
import sys, os, subprocess, time, math
from direccion import *
import tomas_1, tomas_2, tomas_3
S, D = sys.argv[1:3]; solo = set(map(int, sys.argv[3].split(","))) if len(sys.argv) > 3 else None
os.makedirs(D, exist_ok=True); TOMAS.sort(key=lambda x: x[0]); m = Motor(S, 1920, 1080, 4); abre_elenco(S+"/luo.npz"); abre_letras(S+"/letras.npz"); NF = int(TOTAL*FPS); t0 = time.time(); hechos = 0
lim_ = [math.ceil(x[0]*FPS-1e-6) for x in TOMAS]+[NF]
for k in range(len(TOMAS)):
    f = f"{D}/t{k:03d}.mp4"
    if (solo is not None and k not in solo) or os.path.exists(f): continue
    try: os.close(os.open(f+".toma", os.O_CREAT | os.O_EXCL))
    except FileExistsError: continue
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10", "-pix_fmt", "yuv444p", "-threads", "1", f+".parte.mp4"], stdin=subprocess.PIPE)
    for i in range(lim_[k], lim_[k+1]): p.stdin.write(m.cuadro(dibuja(m, i))); hechos += 1
    p.stdin.close()
    if p.wait(): sys.exit(f"ffmpeg falló en la toma {k}")
    os.replace(f+".parte.mp4", f); print(k, TOMAS[k][1], lim_[k+1]-lim_[k], "cuadros", round((time.time()-t0)/hechos, 3), "s/cuadro", flush=True)
print("FIN", flush=True)
