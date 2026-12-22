import json,subprocess,numpy as np,soundfile as sf
d=json.load(open("align.json")); al,S=d["al"],d["S"]
st,en=al["character_start_times_seconds"],al["character_end_times_seconds"]
SR=48000
subprocess.run("ffmpeg -y -loglevel error -i en_full.mp3 -ar 48000 -ac 1 full.wav",shell=True,check=True)
full,_=sf.read("full.wav")
DUR=72.4; out=np.zeros(int(DUR*SR)+SR); pos=0; maxr=0
for i,(t0,txt) in enumerate(S):
    a=pos; b=pos+len(txt)-1; pos=b+2
    s=max(0,st[a]-0.04); e=en[b]+0.12
    seg=full[int(s*SR):int(e*SR)]
    slot=(S[i+1][0] if i+1<len(S) else DUR)-t0-0.08
    r=max(1.0,(len(seg)/SR)/slot); maxr=max(maxr,r)
    sf.write("seg.wav",seg,SR)
    if r>1.001:
        subprocess.run(f"ffmpeg -y -loglevel error -i seg.wav -af atempo={r:.4f} segt.wav",shell=True,check=True); seg,_=sf.read("segt.wav")
    k=int(.008*SR); seg=seg.copy(); seg[:k]*=np.linspace(0,1,k); seg[-k:]*=np.linspace(1,0,k)
    j=int(t0*SR); out[j:j+len(seg)]+=seg[:len(out)-j]
    print(f"{t0:6.2f} hueco {slot:4.1f} velocidad {r:.2f}")
print("max",maxr)
sf.write("voz_en.wav",out[:int(DUR*SR)],SR)
