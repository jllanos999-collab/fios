"""python parte2.py DIBUJOS SALIDA.mp4 [segundos...]: del 'Sin armadura. Y en chanclas' al final, con letrero PARTE 2"""
import subprocess, sys
from multiprocessing import Pool
import montaje as M
from montaje import FPS, FIN, P, F, Q, G
I0, NF = round(P('k_chan') * FPS), round(FIN * FPS); CH = Q('k5', 'chanclas') - .02
def cuadro(i):
    im = M.cuadro(i); t = i / FPS
    if t < CH: M.placa(im, 'PARTE 2', 262, 170, M.ORO, 1)
    elif t < F('k_chan'): M.placa(im, 'PARTE 2', 385, 84, M.ORO, 1)
    return im
def bruto(i): return cuadro(i).tobytes()
if __name__ == '__main__':
    if sys.argv[3:]: [cuadro(round(float(q) * FPS)).save(f'{G}/v_{q}.png') for q in sys.argv[3:]]; sys.exit()
    d = (NF - I0) / FPS
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{M.W}x{M.H}', '-r', str(FPS), '-i', '-', '-ss', str(I0 / FPS), '-t', str(d), '-f', 'f32le', '-ar', str(M.SR), '-ac', '2', '-i', f'{G}/mezcla.f32',
        '-af', 'afade=t=in:d=0.08,loudnorm=I=-14:TP=-2:LRA=9,aresample=48000', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-vf', 'scale=out_color_matrix=bt709', '-c:a', 'aac', '-b:a', '256k', '-movflags', '+faststart', sys.argv[2]], stdin=subprocess.PIPE)
    with Pool(3) as q: [p.stdin.write(b) for b in q.imap(bruto, range(I0, NF), 6)]
    p.stdin.close(); sys.exit(p.wait())
