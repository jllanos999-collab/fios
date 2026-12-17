import numpy as np, math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
S='/tmp/claude-0/s/393241852068/scratchpad/'; L=S+'launch/'; OUT='/home/user/fios/lanzamientos/'
BL=S+'fonts/UnifrakturMaguntia-Book.ttf'; CIN=S+'fonts/Cinzel.ttf'; JP='/usr/share/fonts/opentype/ipafont-gothic/ipag.ttf'
RED=(200,26,40); SILV=(200,206,218); STEEL=(110,160,196); BLUE=(70,110,220)
rng=np.random.default_rng(7)
def F(p,s,w=None):
    f=ImageFont.truetype(p,s)
    if w:
        try:f.set_variation_by_axes([w])
        except Exception:pass
    return f
def trim(im):
    b=im.getchannel('A').getbbox(); return im.crop(b) if b else im
def text_img(t,font,color,spacing=0):
    if spacing==0:
        b=font.getbbox(t); im=Image.new('RGBA',(b[2]-b[0]+20,b[3]-b[1]+20),(0,0,0,0))
        ImageDraw.Draw(im).text((10-b[0],10-b[1]),t,font=font,fill=color); return trim(im)
    tw=int(sum(font.getlength(c) for c in t)+spacing*len(t))+40; b=font.getbbox(t)
    im=Image.new('RGBA',(tw,b[3]-b[1]+40),(0,0,0,0)); d=ImageDraw.Draw(im); x=20
    for c in t: d.text((x,20-b[1]),c,font=font,fill=color); x+=font.getlength(c)+spacing
    return trim(im)
def vtext(t,font,color,gap=0.15):
    ps=[text_img(c,font,color) for c in t]; w=max(p.width for p in ps); s=int(font.size*(1+gap))
    im=Image.new('RGBA',(w,s*len(ps)),(0,0,0,0))
    for i,p in enumerate(ps): im.alpha_composite(p,((w-p.width)//2,i*s+(s-p.height)//2))
    return im
def star4(size,color,thin=0.06,diag=0.45):
    im=Image.new('RGBA',(size,size),(0,0,0,0)); d=ImageDraw.Draw(im); c=size/2; t=size*thin
    def arm(ang,ln,w):
        a=math.radians(ang); ex,ey=c+math.cos(a)*ln,c+math.sin(a)*ln
        px,py=-math.sin(a)*w,math.cos(a)*w
        d.polygon([(c+px,c+py),(ex,ey),(c-px,c-py),(c-math.cos(a)*w*.2,c-math.sin(a)*w*.2)],fill=color)
    for ang in (0,90,180,270): arm(ang,c*(1 if ang in (90,270) else .72),t)
    for ang in (45,135,225,315): arm(ang,c*diag,t*.55)
    return im
def crown(w,color,lw=None):
    h=int(w*.62); lw=lw or max(3,int(w*.045)); im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    m=lw*2; base=h-m; band=base-int(h*.2); r=int(w*.05)
    pts=[(m,band),(m+int(w*.05),int(h*.32)),(int(w*.3),band-int(h*.22)),(w//2,int(h*.12)),(int(w*.7),band-int(h*.22)),(w-m-int(w*.05),int(h*.32)),(w-m,band)]
    d.line(pts,fill=color,width=lw,joint='curve'); d.rectangle([m,band,w-m,base],outline=color,width=lw)
    for x,y in [pts[1],pts[3],pts[5]]: d.ellipse([x-r,y-2*r-lw,x+r,y-lw],outline=color,width=lw)
    for x in (w//2-int(w*.18),w//2,w//2+int(w*.18)): d.ellipse([x-r*.6,(band+base)/2-r*.6,x+r*.6,(band+base)/2+r*.6],fill=color)
    return im
def rule_text(t,width,font,color,spacing,lw,star=False):
    ti=text_img(t,font,color,spacing); h=ti.height; im=Image.new('RGBA',(width,h),(0,0,0,0)); d=ImageDraw.Draw(im)
    x0=(width-ti.width)//2; im.alpha_composite(ti,(x0,0)); g=int(font.size*.8); y=h//2
    d.line([(0,y),(x0-g,y)],fill=color,width=lw); d.line([(x0+ti.width+g,y),(width,y)],fill=color,width=lw)
    if star:
        s=star4(int(h*1.8),color); im2=Image.new('RGBA',(width+2*s.width,max(h,s.height)),(0,0,0,0))
        im2.alpha_composite(im,(s.width,(im2.height-h)//2)); im2.alpha_composite(s,(0,(im2.height-s.height)//2)); im2.alpha_composite(s,(width+s.width,(im2.height-s.height)//2)); return im2
    return im
def logo(width,col=RED,sub=SILV,jp=True,crn=True,stars=False):
    wm=text_img("Dante's",F(BL,1000),col); wm=wm.resize((width,int(wm.height*width/wm.width)),Image.LANCZOS)
    parts=[]
    if crn: parts.append((crown(int(width*.17),sub),int(width*.02)))
    parts.append((wm,int(width*.035)))
    if jp: parts.append((text_img('ダンテ',F(JP,int(width*.14)),(235,235,240) if sub==SILV else sub,int(width*.02)),int(width*.04)))
    parts.append((rule_text('REQUIEM SERIES',width,F(CIN,int(width*.072),700),sub,int(width*.022),max(3,int(width*.004)),stars),0))
    H=sum(p.height+g for p,g in parts); im=Image.new('RGBA',(max(p.width for p,_ in parts),H),(0,0,0,0)); y=0
    for p,g in parts: im.alpha_composite(p,((im.width-p.width)//2,y)); y+=p.height+g
    return trim(im)
def emblem(size,col=RED):
    im=Image.new('RGBA',(size,size),(0,0,0,0)); d=ImageDraw.Draw(im); c=size/2; R=size*.34; lw=max(4,int(size*.018))
    d.ellipse([c-R,c-R,c+R,c+R],outline=col,width=lw); r2=R*.86; d.ellipse([c-r2,c-r2,c+r2,c+r2],outline=col,width=max(2,lw//2))
    for i in range(48):
        a=math.radians(i*7.5); l=R*(1.06 if i%6 else 1.12)
        d.line([(c+math.cos(a)*R,c+math.sin(a)*R),(c+math.cos(a)*l,c+math.sin(a)*l)],fill=col,width=max(2,lw//2))
    st=star4(size,col,thin=.03,diag=.62); im.alpha_composite(st)
    hole=Image.new('L',(size,size),0); ImageDraw.Draw(hole).ellipse([c-r2+lw,c-r2+lw,c+r2-lw,c+r2-lw],fill=255)
    a=np.array(im); a[...,3]=np.where(np.array(hole)>0,0,a[...,3]); im=Image.fromarray(a)
    D=text_img('D',F(BL,int(size*.62)),col); im.alpha_composite(D,(int(c-D.width/2),int(c-D.height/2)))
    return im
def barcode(w,h,col):
    im=Image.new('RGBA',(w,h),(0,0,0,0)); d=ImageDraw.Draw(im); x=0; u=max(2,w//160)
    while x<w:
        bw=u*int(rng.integers(1,4)); d.rectangle([x,0,min(w,x+bw-1),h],fill=col); x+=bw+u*int(rng.integers(1,4))
    return im
def key_dark(im,lo=28,hi=90):
    a=np.asarray(im.convert('RGB')).astype(np.float32); L=a.max(2)
    al=np.clip((L-lo)/(hi-lo),0,1)
    boost=np.clip(a*1.15+6,0,255)
    return Image.fromarray(np.dstack([boost,al*255]).astype(np.uint8),'RGBA')
def edge_fade(im,frac=.08):
    w,h=im.size; m=Image.new('L',(w,h),0); p=int(min(w,h)*frac); ImageDraw.Draw(m).rectangle([p,p,w-p,h-p],fill=255)
    m=m.filter(ImageFilter.GaussianBlur(p*.6)); n=(rng.random((h,w))*255).astype(np.uint8)
    mm=np.asarray(m).astype(np.float32)/255; keep=(mm*1.25-0.12)>np.asarray(n)/255*.9
    a=np.array(im); a[...,3]=(a[...,3]*np.clip(mm*1.6,0,1)*keep).astype(np.uint8); return Image.fromarray(a)
def grit(im,amount=.18,blob=3):
    w,h=im.size; n=rng.random((h//blob+1,w//blob+1)).astype(np.float32)
    n=np.asarray(Image.fromarray((n*255).astype(np.uint8)).resize((w,h),Image.BILINEAR)).astype(np.float32)/255
    a=np.array(im); al=a[...,3].astype(np.float32)/255
    al=np.where(n<amount,0,al)                       # screen-print speckles
    al=np.where(al>rng.random((h,w))*.85+.08,255,0)  # dither -> solid ink, no semi-transparency (DTG-friendly)
    a[...,3]=al.astype(np.uint8); return Image.fromarray(a)
def fit_w(im,w): return im.resize((w,int(im.height*w/im.width)),Image.LANCZOS)
def save(im,name,dpi=300):
    im.save(OUT+name,dpi=(dpi,dpi),optimize=True); print(name,im.size)
def preview(im,name,bg=(14,14,16)):
    p=Image.new('RGBA',im.size,bg+(255,)); p.alpha_composite(im); p.convert('RGB').resize((im.width//5,im.height//5),Image.LANCZOS).save(L+'prev_'+name.replace('.png','.jpg'),quality=88)
W,H=4500,5400
os.makedirs(OUT,exist_ok=True)
# ---------- shared brand files ----------
lg=logo(1100); c=Image.new('RGBA',(1200,1200),(0,0,0,0)); c.alpha_composite(lg,((1200-lg.width)//2,120))
s=star4(170,SILV); c.alpha_composite(s,((1200-170)//2,120+lg.height+40)); save(trim(c) if False else c,'pecho_logo_dantes_rojo.png'); preview(c,'pecho.png')
em=emblem(1050); save(em,'manga_emblema_D_rojo.png'); preview(em,'emblema.png')
st=star4(1050,SILV,thin=.035,diag=.5); save(st,'manga_estrella.png')
# ---------- DRAGON back ----------
dr=Image.open(L+'up/dragon4.png').convert('RGB'); dr=dr.resize((3500,3500),Image.LANCZOS).filter(ImageFilter.UnsharpMask(3,60,2))
dr=edge_fade(key_dark(dr,22,80),.07)
B=Image.new('RGBA',(W,H),(0,0,0,0)); B.alpha_composite(grit(dr,.10),(620,80))
jv=vtext('ダンテ',F(JP,260),SILV); B.alpha_composite(jv,(300,900)); d=ImageDraw.Draw(B)
d.line([(300+jv.width//2,900+jv.height+80),(300+jv.width//2,3300)],fill=SILV,width=8)
for y in (750,3420): B.alpha_composite(star4(220,SILV),(300+jv.width//2-110,y-110))
lgd=logo(2200,jp=False,crn=True,stars=True); B.alpha_composite(lgd,((W-lgd.width)//2,3640))
bc=barcode(1100,150,SILV); B.alpha_composite(bc,((W-1100)//2,3640+lgd.height+90))
save(B,'dragon_del_abismo_espalda_4500x5400.png'); preview(B,'dragon.png')
# ---------- GIRL back ----------
g=Image.open(L+'up/girl_src.png').convert('RGB'); g=g.resize((2900,int(g.height*2900/g.width)),Image.LANCZOS).filter(ImageFilter.UnsharpMask(3,70,2))
g=grit(edge_fade(key_dark(g,18,60),.025),.06)
B=Image.new('RGBA',(W,H),(0,0,0,0)); lgg=logo(2000); B.alpha_composite(lgg,((W-lgg.width)//2,80))
y0=80+lgg.height+170; x0=620; B.alpha_composite(g,(x0,y0)); d=ImageDraw.Draw(B)
d.rectangle([x0-60,y0-60,x0+g.width+60,y0+g.height+60],outline=SILV,width=9)
jx=x0+g.width+150; jv=vtext('永遠のレクイエム',F(JP,190),SILV); B.alpha_composite(jv,(jx,y0+80))
d.line([(jx+jv.width//2,y0+jv.height+160),(jx+jv.width//2,y0+g.height-200)],fill=SILV,width=7)
B.alpha_composite(star4(240,SILV),(jx+jv.width//2-120,y0+g.height-170))
rt=rule_text('REQUIEM SERIES',3000,F(CIN,190,700),SILV,46,7,True); B.alpha_composite(rt,((W-rt.width)//2,y0+g.height+260))
save(B,'requiem_eterno_espalda_4500x5400.png'); preview(B,'girl.png')
# ---------- CAT back (Dante's can) ----------
ct=Image.open(L+'up/cat8.png').convert('RGB'); a=np.array(ct)
mask=Image.new('L',ct.size,0); ImageDraw.Draw(mask).polygon([(345,1280),(800,1280),(790,1920),(325,1920)],fill=255)
mask=mask.filter(ImageFilter.GaussianBlur(14)); m=np.asarray(mask)[...,None]/255
yy=np.linspace(0,1,a.shape[1])[None,:,None]; can=np.ones_like(a,dtype=np.float32)*np.array([10,15,22])
a=(a*(1-m)+can*m).astype(np.uint8); ct=Image.fromarray(a).convert('RGBA')
ce=emblem(470,STEEL); ct.alpha_composite(ce,(560-235,1420-235))
wm=text_img("Dante's",F(BL,90),STEEL); ct.alpha_composite(wm,(560-wm.width//2,1690))
ct=ct.convert('RGB').resize((3300,int(ct.height*3300/ct.width)),Image.LANCZOS).filter(ImageFilter.UnsharpMask(3,60,2))
ct=grit(edge_fade(key_dark(ct,24,80),.04),.08)
B=Image.new('RGBA',(W,H),(0,0,0,0)); lgc=logo(2300,col=STEEL,sub=SILV,crn=False); B.alpha_composite(lgc,((W-lgc.width)//2,80))
y0=80+lgc.height+40; B.alpha_composite(ct,(W-ct.width-380,y0)); d=ImageDraw.Draw(B)
jv=vtext('使い魔',F(JP,300),STEEL); B.alpha_composite(jv,(250,y0+700))
d.line([(250+jv.width//2,y0+700+jv.height+100),(250+jv.width//2,H-700)],fill=SILV,width=8)
for (x,y,s) in [(260,y0+350,260),(4050,y0+900,200),(3900,y0+2300,160),(250+jv.width//2-110,H-640,220)]: B.alpha_composite(star4(s,SILV),(x,y))
save(B,'gato_brujo_espalda_4500x5400.png'); preview(B,'cat.png')
# ---------- sleeves (dragon / cat) ----------
sl=Image.open(L+'up/dragon4.png').convert('RGB').crop((1500,300,2700,2900)).resize((1500,3250),Image.LANCZOS)
save(grit(edge_fade(key_dark(sl,22,80),.1),.12),'dragon_manga_1500x3250.png')
