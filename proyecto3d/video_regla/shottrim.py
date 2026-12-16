import numpy as np, soundfile as sf, pyloudnorm as pyln, sys
x, sr = sf.read(sys.argv[1]); m = pyln.Meter(sr, block_size=0.2)
cuts = [0, 1.45, 4.95, 8.6, 15.5, 17.6, 27, 32.2, 39.1, 44.2, 50.2, 53.5, 54.5, 62.1, len(x)/sr]
y = x.copy()
for it in range(3):
    L = [m.integrated_loudness(y[int(a*sr):int(b*sr)]) for a, b in zip(cuts, cuts[1:])]
    print("tomas:", " ".join(f"{l:.1f}" for l in L))
    g = np.clip(-14 - np.array(L), -3, 3)
    pts_t = []; pts_g = []
    for (a, b), gi in zip(zip(cuts, cuts[1:]), g): pts_t += [a + .06, b - .06]; pts_g += [gi, gi]
    y = y * 10**(np.interp(np.arange(len(y))/sr, pts_t, pts_g)/20)
y = np.clip(y, -0.89, 0.89)
sf.write(sys.argv[2], y, sr)
