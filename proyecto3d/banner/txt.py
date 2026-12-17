from PIL import Image, ImageDraw, ImageFont, ImageFilter
W,H=1800,600
FB="/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FX="/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
def layer(): return Image.new("RGBA",(W,H),(0,0,0,0))
def shadow(im,r=6,o=(0,5),a=90):
    al=im.split()[3].point(lambda v:v*a//255); sh=Image.new("RGBA",(W,H),(40,20,10,0)); sh.putalpha(al)
    sh=sh.filter(ImageFilter.GaussianBlur(r)); out=layer(); out.alpha_composite(sh,o); out.alpha_composite(im); return out
X=90
# title
t=layer(); d=ImageDraw.Draw(t); f=ImageFont.truetype(FB,128)
d.text((X,70),"LUO",font=f,fill="#23262E"); w=d.textlength("LUO ",font=f)
d.text((X+w,70),"FINANZAS",font=f,fill="#E2362B")
shadow(t,8,(0,6),70).save("L1.png")
# tagline
t=layer(); d=ImageDraw.Draw(t); f=ImageFont.truetype(FX,46)
d.text((X+4,225),"Finanzas personales para jóvenes,",font=f,fill="#3A3D45")
d.text((X+4,282),"con situaciones de la vida diaria.",font=f,fill="#3A3D45")
t.save("L2.png")
# pills
P=[("AHORRO","#2E9E5B"),("INVERSIÓN","#2F6FD6"),("DEUDAS","#E2362B"),("MENTALIDAD","#E0A21A")]
f=ImageFont.truetype(FB,34); x=X
for i,(s,c) in enumerate(P):
    t=layer(); d=ImageDraw.Draw(t); tw=d.textlength(s,font=f)
    d.rounded_rectangle((x,368,x+tw+44,424),radius=12,fill=c)
    d.text((x+22,375),s,font=f,fill="white"); shadow(t,5,(0,4),80).save(f"P{i}.png"); x+=tw+44+16
# schedule
t=layer(); d=ImageDraw.Draw(t); f=ImageFont.truetype(FX,32)
s="▶ NUEVO VIDEO  LUN · MIÉ · VIE"; tw=d.textlength(s,font=f)
d.rounded_rectangle((X,452,X+tw+40,506),radius=27,fill=(255,255,255,235))
d.text((X+20,459),s,font=f,fill="#23262E"); shadow(t,5,(0,4),60).save("L3.png")
