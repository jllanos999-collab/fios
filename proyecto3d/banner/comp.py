import sys
from PIL import Image
base=Image.open(sys.argv[1]).convert("RGBA")
g=Image.new("L",(1800,600)); px=g.load()
for x in range(1800):
    a=int(max(0,min(1,(1000-x)/700))*150)
    for y in range(600): px[x,y]=a
veil=Image.new("RGBA",(1800,600),(244,236,224,0)); veil.putalpha(g); base.alpha_composite(veil)
for n in ["L1","L2","P0","P1","P2","P3","L3"]: base.alpha_composite(Image.open(n+".png"))
base.convert("RGB").save(sys.argv[2])
