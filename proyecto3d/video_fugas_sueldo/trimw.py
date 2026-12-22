import json,subprocess,numpy as np,soundfile as sf
subprocess.run(["ffmpeg","-y","-loglevel","error","-i","voz.mp3","-ar","48000","-ac","1","voz48.wav"])
a,sr=sf.read("voz48.wav",dtype="float32"); W=json.load(open("words.json"))
MAX=0.30; F=int(0.01*sr); segs=[]; pos=0.0; out=[]; nw=[]; shift=0.0
cuts=[]
for i in range(len(W)-1):
    g=W[i+1][0]-W[i][1]
    if g>MAX: cuts.append((W[i][1]+MAX/2, W[i+1][0]-MAX/2))
t0=0; pieces=[]; removed=[]
for s,e in cuts:
    pieces.append(a[int(t0*sr):int(s*sr)]); t0=e
pieces.append(a[int(t0*sr):])
y=pieces[0]
for p in pieces[1:]:
    r=np.linspace(0,1,F); y=np.concatenate([y[:-F], y[-F:]*(1-r)+p[:F]*r, p[F:]])
def m(t):
    d=0
    for s,e in cuts:
        if t>=e: d+=e-s-F/sr
        elif t>s: return s-d
    return t-d
for s,e,w in W: nw.append([round(m(s),3),round(m(e),3),w])
sf.write("voz_trim.wav",y,sr); json.dump(nw,open("words_trim.json","w"),ensure_ascii=False)
print(len(y)/sr, nw[-1])
