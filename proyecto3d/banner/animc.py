import glob, math
from PIL import Image
fr=sorted(glob.glob("interp/i_*.png")); N=len(fr)
g=Image.new("L",(1800,600)); px=g.load()
for x in range(1800):
    a=int(max(0,min(1,(1000-x)/700))*150)
    for y in range(600): px[x,y]=a
veil=Image.new("RGBA",(1800,600),(244,236,224,0)); veil.putalpha(g)
L={n:Image.open(n+".png") for n in ["L1","L2","P0","P1","P2","P3","L3"]}
# (layer, start frame @24fps, dx, dy)
SEQ=[("L1",4,-60,0),("L2",14,0,30),("P0",22,0,25),("P1",26,0,25),("P2",30,0,25),("P3",34,0,25),("L3",42,-40,0)]
D=9
def ease(t): t=max(0,min(1,t)); return 1-(1-t)**3
for i,f in enumerate(fr):
    b=Image.open(f).convert("RGBA"); b.alpha_composite(veil)
    for n,s,dx,dy in SEQ:
        k=ease((i-s)/D)
        if k<=0: continue
        lay=L[n]
        if k<1:
            a=lay.split()[3].point(lambda v,k=k:int(v*k)); lay=lay.copy(); lay.putalpha(a)
        o=Image.new("RGBA",b.size,(0,0,0,0)); o.alpha_composite(lay,(int(dx*(1-k)),int(dy*(1-k))) if dx>=0 and dy>=0 else (0,0)) if False else None
        ox,oy=int(dx*(1-k)),int(dy*(1-k))
        o=Image.new("RGBA",b.size,(0,0,0,0)); o.paste(lay,(ox,oy),lay); b.alpha_composite(o)
    # subtle shine pulse on schedule pill each loop end
    b.convert("RGB").save(f"out/o_{i:04d}.png")
print(N)
