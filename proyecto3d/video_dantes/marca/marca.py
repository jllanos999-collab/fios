"""Marca de Dante's: logotipo redibujado y piezas. python marca.py -> html y svg; captura.js los convierte en png y pdf"""
LETRAS = [
 "M163 150Q203 88 271 52L349 104L437 52L521 120Q505 128 505 148L505 358Q430 374 366 430Q327 392 285 382Q240 373 202 403Q222 370 265 345L265 128Q219 88 163 150ZM347 128L398 104L424 128L424 361L402 375L347 342Z",
 "M554 241Q590 190 661 165L735 210Q723 216 723 232L723 358Q726 379 751 379L704 428Q670 402 661 376L597 428Q538 392 538 340Q538 288 600 269L661 250L661 222Q610 194 554 241ZM661 266Q601 284 601 336Q601 360 627 373L661 352Z",
 "M767 208L817 165Q842 184 846 208L907 165L950 206L950 358Q952 379 970 380L926 428Q888 402 888 370L888 232Q878 206 846 222L846 358Q846 374 859 381L817 428L772 385Q784 378 784 360L784 228Q784 214 767 208Z",
 "M974 192L1049 108L1057 170L1100 170L1088 194L1058 194L1058 360Q1063 379 1086 379L1040 428L996 392L996 192Z",
 "M1114 210L1209 165Q1262 195 1275 248Q1250 285 1176 321L1176 346Q1206 392 1281 362Q1256 402 1192 428L1110 376Q1114 366 1114 350ZM1176 216L1189 208Q1222 240 1222 272Q1210 290 1176 306Z",
 "M1300 52L1336 90Q1336 146 1282 180Q1301 146 1291 110L1264 90Z",
 "M1341 210L1438 165L1499 215L1452 244L1419 208L1403 220L1403 277L1414 288L1475 262Q1500 279 1511 300L1511 378L1406 433Q1381 400 1325 382L1383 347L1433 385L1449 376L1449 312L1436 302L1372 328L1341 292Z"]
CURSOR = "M1573 394L1697 394L1663 428L1539 428Z"
RO, AZ, FO, BL, GR, LI = "#3F7DFF", "#B4CEFF", "#0A1122", "#EFEBE3", "#98A1B5", "#2A3348"
def logo(w, letras=RO, cur=AZ, x=0, y=0, extra=""):
    k = w/(1697-163); h = (433-52)*k; return f'<svg {extra} width="{w}" height="{h:.1f}" viewBox="163 52 1534 381" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Dante\'s"><path fill="{letras}" fill-rule="evenodd" d="{"".join(LETRAS)}"/><path fill="{cur}" d="{CURSOR}"/></svg>'
CSS = f"""@font-face{{font-family:Archivo;src:url(archivo.woff2);font-weight:100 900;font-stretch:62% 125%}}
*{{margin:0;box-sizing:border-box}}body{{font-family:Archivo;background:{FO};color:{BL};font-kerning:normal;-webkit-font-smoothing:antialiased;position:relative;overflow:hidden}}
svg{{display:block}}.g{{color:{GR}}}.n{{font-variant-numeric:lining-nums tabular-nums}}"""
S = (("Páginas web", "Sitios modernos, rápidos y a tu medida."), ("Chatbots con IA", "Automatiza, atiende y haz crecer tu negocio."), ("Software", "Soluciones a medida para tus ideas."))
def doc(css, cuerpo): return f"<!doctype html><html lang=es><meta charset=utf-8><style>{CSS}{css}</style><body>{cuerpo}</body></html>"
filas = lambda: "".join(f"<li><b>{a}</b><span class=g>{b}</span></li>" for a, b in S)
H = doc(f"""@page{{size:1536px 1024px;margin:0}}body{{width:1536px;height:1024px;padding:84px 96px}}
.f{{position:absolute;left:96px;right:96px;display:grid;grid-template-columns:412px 1fr}}.s{{font-size:36px;font-weight:500;font-stretch:106%;line-height:1.2;padding-top:20px}}ul{{list-style:none;padding:0}}li{{display:grid;grid-template-columns:318px 1fr;align-items:baseline;border-top:2px solid {LI};padding:17px 0 20px}}li b{{font-size:35px;font-weight:650;font-stretch:104%}}li span{{font-size:27px}}
.p{{bottom:80px;align-items:baseline}}.p div{{font-size:36px;font-weight:500;font-stretch:106%}}.p strong{{font-size:100px;line-height:.8;font-weight:700;font-stretch:108%;letter-spacing:-.025em;white-space:nowrap;margin-left:-6px}}""",
 logo(1344)+f'<div class=f style="top:510px"><p class=s>Servicios<br>digitales</p><ul>{filas()}</ul></div><div class="f p"><div>WhatsApp</div><strong class=n>(829) 385-5865</strong></div>')
Q = doc(f"""@page{{size:1080px 1080px;margin:0}}body{{width:1080px;height:1080px;padding:84px 80px}}
.s{{font-size:42px;font-weight:500;font-stretch:108%;margin-top:30px}}ul{{list-style:none;padding:0;position:absolute;left:80px;right:80px;top:440px}}li{{border-top:2px solid {LI};padding:17px 0 20px}}li b{{display:block;font-size:38px;font-weight:650;font-stretch:104%;line-height:1.2}}li span{{font-size:29px;line-height:1.3}}
.p{{position:absolute;left:80px;right:80px;bottom:76px}}.p div{{font-size:29px;margin-bottom:10px}}.p strong{{display:block;font-size:108px;line-height:.9;font-weight:700;font-stretch:104%;letter-spacing:-.025em;white-space:nowrap}}""",
 logo(920)+f'<p class=s>Servicios digitales</p><ul>{filas()}</ul><div class=p><div>Escríbenos por WhatsApp</div><strong class=n>(829) 385-5865</strong></div>')
open("horizontal.html", "w").write(H); open("cuadrado.html", "w").write(Q); open("logo.svg", "w").write(logo(1534)); open("logo_negro.svg", "w").write(logo(1534, "#111", "#111")); open("logo_blanco.svg", "w").write(logo(1534, "#fff", "#fff"))
open("video_letras.svg", "w").write(logo(1534, RO, "none")); open("video_cursor.svg", "w").write(logo(1534, "none", AZ))
