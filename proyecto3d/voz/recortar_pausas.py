import sys, numpy as np, soundfile as sf
a,sr=sf.read(sys.argv[1],dtype="float32"); hop=int(sr*0.01)
rms=np.array([np.sqrt(np.mean(a[i:i+hop]**2)+1e-12) for i in range(0,len(a)-hop,hop)]); db=20*np.log10(rms)
speech=db>-55
# hangover: keep 150 ms margin around speech
k=8
sp2=speech.copy()
for i in np.where(speech)[0]: sp2[max(0,i-k):i+int(k*2.2)+1]=True
speech=sp2
# smooth: fill tiny gaps < 80ms inside speech
idx=np.where(speech)[0]
runs=[]; i=0; n=len(speech)
while i<n:
    j=i
    while j<n and speech[j]==speech[i]: j+=1
    runs.append((speech[i],i,j)); i=j
CAP=0.10; out=[]; fade=int(sr*0.012); removed=0
for k,(sp,i,j) in enumerate(runs):
    s,e=i*hop,j*hop; dur=(j-i)*0.01
    if sp or dur<=CAP: out.append(a[s:e]); continue
    keep = 0.10 if k==0 else (0.35 if k==len(runs)-1 else CAP)
    if keep>=dur: out.append(a[s:e]); continue
    h=int(keep*sr/2); seg=np.concatenate([a[s:s+h],a[e-h:e]]) if k not in (0,len(runs)-1) else (a[e-int(keep*sr):e] if k==0 else a[s:s+int(keep*sr)])
    if len(seg)>2*fade and k not in (0,len(runs)-1):
        m=h; x=seg.copy(); r=np.linspace(1,0,fade); x[m-fade:m]*=r; x[m:m+fade]*=r[::-1]; seg=x
    removed+=dur-keep; out.append(seg)
y=np.concatenate(out); sf.write(sys.argv[2],y,sr)
print(f"antes {len(a)/sr:.2f}s  despues {len(y)/sr:.2f}s  silencio quitado {removed:.2f}s")
