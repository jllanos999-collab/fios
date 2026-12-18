"""Edita el video vertical (720x1280, 30 fps) estilo shorts:
cortes rápidos, zoom/sacudidas, subtítulos palabra por palabra, etiquetas, tarjetas de chat
anonimizadas, efectos de sonido y música sintetizados.

Entradas: voz_chris.mp3, palabras.json, tomas/*.png   Salida: video_podcast_prueba.mp4
"""
import json
import math
import os
import random
import subprocess
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 720, 1280, 30
SR = 44100
random.seed(3)
P = lambda *a: os.path.join(HERE, *a)  # noqa: E731

WORDS = json.load(open(P("palabras.json")))
DUR = WORDS[-1][2] + 1.6
NF = int(DUR * FPS)


def t(i):
    return WORDS[i][1]


# ---------------------------------------------------------------- plan de edición
# (palabra_inicio, toma, movimiento, sfx, extra)
EDIT = [
    (0, "p_ojos", "pushfast", "boom", "flash"), (7, "p_cara", "in", "whoosh", ""),
    (13, "p_camara", "out", "whoosh", ""), (22, "p_amplio", "in", "whoosh", ""),
    (34, "p_cara2", "in", "whoosh", ""), (38, "p_ojos", "punch", "hit", ""),
    (40, "p_brazos", "out", "whoosh", ""), (47, "p_gesto", "in", "whoosh", ""),
    (56, "p_cara", "in", "whoosh", ""), (60, "p_heroe", "in", "boom", ""),
    (68, "a_rampa", "pan", "whoosh", ""), (72, "a_rampa_cara", "in", "whoosh", ""),
    (78, "a_gate", "in", "whoosh", ""), (85, "a_checkin", "in", "whoosh", ""),
    (90, "p_cara2", "in", "whoosh", ""), (93, "p_lateral", "in", "whoosh", "dark"),
    (100, "p_abajo", "in", "whoosh", "dark"), (109, "p_brazos", "punch", "hit", ""),
    (115, "p_amplio", "in", "whoosh", "warm"), (123, "p_gesto", "in", "whoosh", "warm"),
    (129, "p_cara", "in", "whoosh", "warm"), (143, "p_mic", "in", "whoosh", "warm"),
    (154, "p_cara2", "in", "whoosh", "warm"), (168, "p_abajo", "in", "down", "gray"),
    (175, "p_pecho", "in", "whoosh", "gray"), (179, "p_heroe", "in", "whoosh", ""),
    (183, "p_gesto", "in", "whoosh", ""), (198, "p_cara", "in", "whoosh", ""),
    (207, "p_ojos", "punch", "hit", "dark"), (217, "p_brazos", "in", "whoosh", "dark"),
    (224, "p_abajo", "in", "whoosh", "dark"), (230, "p_lateral", "out", "whoosh", "gray"),
    (244, "p_ojos", "punch", "hit", "gray"), (246, "p_mic", "in", "whoosh", ""),
    (256, "p_cara2", "in", "whoosh", ""), (270, "p_pecho", "in", "whoosh", "warm"),
    (278, "p_cara", "in", "whoosh", ""), (280, "p_cara", "shake", "", "red"),
    (281, "p_abajo", "shake", "", "red"), (287, "p_amplio", "in", "whoosh", "red"),
    (292, "p_gesto", "in", "whoosh", ""), (303, "p_brazos", "punch", "boom", "glitch"),
    (312, "p_heroe", "in", "whoosh", ""), (316, "p_cara", "in", "whoosh", ""),
    (324, "p_cara2", "in", "whoosh", ""), (333, "p_camara", "in", "whoosh", ""),
    (335, "p_ojos", "punch", "hit", ""), (341, "a_checkin_brazos", "in", "whoosh", ""),
    (349, "a_rampa", "pan", "whoosh", ""), (355, "p_pecho", "in", "whoosh", "warm"),
    (360, "p_brazos", "in", "whoosh", ""), (367, "p_ojos", "punch", "hit", ""),
    (371, "p_heroe", "in", "boom", "flash"), (373, "p_camara", "in", "whoosh", ""),
]

# etiquetas de color sobre el subtítulo: (palabra_inicio, palabra_fin, texto, color)
LABELS = [
    (0, 12, "FUERA DEL GRUPO", (255, 80, 80)), (37, 46, "EL RARO", (120, 200, 255)),
    (56, 59, "INTERCAMBIO", (255, 210, 60)), (62, 67, "SIN CARETA", (255, 120, 60)),
    (68, 71, "AEROPUERTO", (120, 200, 255)), (75, 77, "PRESIÓN", (255, 160, 60)),
    (80, 84, "CERO ERRORES", (255, 80, 80)), (95, 99, "A MIS ESPALDAS", (200, 140, 255)),
    (109, 114, "ETIQUETAS", (255, 210, 60)), (119, 122, "ANGELITO", (120, 230, 140)),
    (128, 128, "ILUSIÓN", (120, 230, 140)), (175, 178, "SALUD", (160, 160, 160)),
    (201, 206, "CONFIRMADO", (120, 230, 140)), (214, 216, "POR PRIVADO", (255, 80, 80)),
    (230, 245, "¿PARA QUÉ?", (200, 140, 255)), (261, 269, "ACORDADO", (120, 230, 140)),
    (276, 277, "DE CORAZÓN", (255, 120, 160)), (309, 311, "ELIMINADO", (255, 60, 60)),
    (314, 315, "2 LECCIONES", (255, 210, 60)), (316, 332, "1. ETIQUETA = EXCUSA", (255, 210, 60)),
    (334, 340, "2. PAZ MENTAL", (120, 230, 140)), (345, 354, "PROFESIONAL", (120, 200, 255)),
    (355, 359, "AMIGOS: AFUERA", (255, 120, 160)), (362, 363, "LÍMITES", (255, 160, 60)),
    (367, 372, "BIENVENIDO SEA", (120, 230, 140)),
]
KEYWORDS = {"raro": (120, 200, 255), "raro...": (120, 200, 255), "careta": (255, 120, 60), "aeropuerto.": (120, 200, 255),
            "error.": (255, 80, 80), "espaldas.": (200, 140, 255), "espaldas?": (200, 140, 255),
            "etiquetas...": (255, 210, 60), "regalo": (255, 210, 60), "regalos.": (255, 210, 60),
            "ilusión.": (120, 230, 140), "enfermo.": (170, 170, 170), "privado.": (255, 80, 80),
            "solo,": (200, 140, 255), "corazón.": (255, 120, 160), "irresponsables.": (255, 60, 60),
            "ti.": (255, 60, 60), "grupo.": (255, 80, 80), "paz": (120, 230, 140),
            "negociable.": (120, 230, 140), "límites": (255, 160, 60), "afuera.": (255, 120, 160),
            "bienvenido": (120, 230, 140), "molesto.": (120, 200, 255), "cena.": (255, 210, 60)}

# tarjetas (palabra_inicio, duración_s, tipo, datos)
CARDS = [
    (57, 3.2, "gift", None),
    (115, 3.6, "chat", [("Grupo · Cena del angelito", None), ("Compañera", "¿Te apuntas al angelito y la cena? 🎁")]),
    (143, 7.0, "list", ["camisa", "pantalón", "zapatos", "reloj", "anillo"]),
    (168, 4.0, "chat", [("Chat privado", None), ("Amigo de confianza", "No voy a poder ir, mi papá está enfermo 😔")]),
    (198, 3.2, "chat", [("Grupo · Cena del angelito", None), ("Tú", "Confirmado, voy ✔")]),
    (207, 4.6, "chat", [("Chat privado", None), ("Compañera", "Al final no voy a poder ir 😕")]),
    (249, 6.0, "chat", [("Chat privado", None), ("Tú", "Te doy tu regalo en persona, ¿te parece?"), ("Amigo secreto", "Tranquilo bro, sin problema 👍")]),
    (270, 3.4, "chat", [("Grupo · Cena del angelito", None), ("Tú", "Ya se lo daré en persona. Una disculpa de corazón ❤")]),
    (280, 1.8, "chat", [("Grupo · Cena del angelito", None), ("Organizadora", "Irresponsables")]),
    (281, 3.6, "chat", [("Grupo · Cena del angelito", None), ("Líder del grupo", "Mi niño, esperamos los regalos, no a ti")]),
    (287, 2.8, "chat", [("Grupo · Cena del angelito", None), ("Alguien", "[sticker llorando burlón] 😭😂")]),
    (292, 4.0, "chat", [("Grupo · Cena del angelito", None), ("Tú", "Pero mi regalo está listo y ya lo acordé con la persona")]),
    (303, 3.2, "system", "Una líder te eliminó del grupo"),
]
HOOK_TITLE = (0, 6.6, ["ME SACARON", "DEL GRUPO", "POR NO IR A", "UNA CENA"])

# ---------------------------------------------------------------- fuentes
F_CAP = ImageFont.truetype(P("assets", "Silkscreen-Bold.ttf"), 58)
F_LAB = ImageFont.truetype(P("assets", "PressStart2P-Regular.ttf"), 26)
F_HOOK = ImageFont.truetype(P("assets", "PressStart2P-Regular.ttf"), 40)
F_CHAT = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 30)
F_CHATB = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
F_CHATS = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 21)


def outlined(text, font, fill, stroke=6, shadow=True):
    l, tp, r, b = font.getbbox(text, stroke_width=stroke)
    w, h = r - l + 12, b - tp + 12
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        d.text((6 - l + 3, 6 - tp + 5), text, font=font, fill=(0, 0, 0, 150), stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    d.text((6 - l, 6 - tp), text, font=font, fill=fill, stroke_width=stroke, stroke_fill=(10, 10, 14))
    return im


def strip_emoji(s):
    return "".join(c for c in s if ord(c) < 0x2600 or c in "✔❤")


def wrap(text, font, maxw):
    lines, cur = [], ""
    for w_ in text.split():
        test = (cur + " " + w_).strip()
        if font.getlength(test) > maxw and cur:
            lines.append(cur)
            cur = w_
        else:
            cur = test
    lines.append(cur)
    return lines


def chat_card(msgs):
    header = msgs[0][0]
    pad, width = 26, 600
    rows = []
    for who, txt in msgs[1:]:
        lines = wrap(strip_emoji(txt), F_CHAT, width - 2 * pad - 40)
        rows.append((who, lines))
    h = 70 + sum(46 + 38 * len(l) + 34 for _, l in rows) + 10
    im = Image.new("RGBA", (width, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, width - 1, h - 1), 28, fill=(22, 27, 34, 235), outline=(70, 80, 95), width=3)
    d.text((pad, 20), header, font=F_CHATS, fill=(150, 165, 180))
    y = 62
    for who, lines in rows:
        me = who == "Tú"
        bw = max(F_CHAT.getlength(x) for x in lines + [who]) + 40
        bh = 46 + 38 * len(lines)
        x0 = width - pad - bw if me else pad
        d.rounded_rectangle((x0, y, x0 + bw, y + bh), 18, fill=(0, 92, 75) if me else (38, 45, 52))
        col = (120, 230, 170) if me else {"Líder del grupo": (255, 160, 120), "Organizadora": (120, 200, 255)}.get(who, (230, 190, 120))
        d.text((x0 + 20, y + 10), who, font=F_CHATB, fill=col)
        for k, ln in enumerate(lines):
            d.text((x0 + 20, y + 44 + 38 * k), ln, font=F_CHAT, fill=(235, 238, 240))
        y += bh + 34
    return im


def system_card(text):
    w = int(F_CHATB.getlength(text)) + 70
    im = Image.new("RGBA", (w, 74), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, 73), 22, fill=(40, 20, 22, 240), outline=(255, 70, 70), width=4)
    d.text((35, 22), text, font=F_CHATB, fill=(255, 210, 210))
    return im


def gift_card():
    im = Image.new("RGBA", (300, 300), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((40, 130, 260, 280), fill=(220, 60, 70), outline=(20, 20, 20), width=6)
    d.rectangle((25, 90, 275, 140), fill=(240, 80, 90), outline=(20, 20, 20), width=6)
    d.rectangle((135, 90, 165, 280), fill=(255, 210, 60), outline=(20, 20, 20), width=4)
    d.polygon([(150, 90), (90, 40), (80, 85)], fill=(255, 210, 60), outline=(20, 20, 20))
    d.polygon([(150, 90), (210, 40), (220, 85)], fill=(255, 210, 60), outline=(20, 20, 20))
    return im


def list_card(items, n):
    im = Image.new("RGBA", (440, 90 + 64 * len(items)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 439, im.height - 1), 24, fill=(250, 245, 230, 240), outline=(20, 20, 20), width=5)
    d.text((28, 24), "PEDIDO ONLINE", font=F_LAB, fill=(30, 30, 30))
    for i, it in enumerate(items[:n]):
        y = 84 + 64 * i
        d.rectangle((30, y, 68, y + 38), outline=(30, 30, 30), width=4)
        d.line((36, y + 20, 47, y + 31, 64, y + 6), fill=(40, 160, 80), width=7)
        d.text((88, y + 4), it.upper(), font=F_CAP.font_variant(size=36), fill=(30, 30, 30))
    return im


# ---------------------------------------------------------------- recursos de imagen
SHOTS = {}


def shot(name):
    if name not in SHOTS:
        SHOTS[name] = Image.open(P("tomas", name + ".png")).convert("RGB")
    return SHOTS[name]


VIGN = Image.new("L", (W, H), 0)
_v = np.zeros((H, W), np.float32)
yy, xx = np.mgrid[0:H, 0:W]
_v = np.clip(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2, 0, 1)
VIGN = Image.fromarray((_v * 170).astype(np.uint8))
BLACK = Image.new("RGB", (W, H), (0, 0, 0))

PARTICLES = [[random.uniform(0, W), random.uniform(0, H), random.uniform(4, 10), random.uniform(10, 35),
              random.uniform(0, 6.28)] for _ in range(26)]

cap_cache = {}


def caption_img(word):
    key = word
    if key not in cap_cache:
        clean = word.replace('"', "").replace("...", "…")
        col = KEYWORDS.get(word.replace('"', "").lower(), KEYWORDS.get(clean.lower().strip(".,:;?¿!¡…"), (255, 255, 255)))
        cap_cache[key] = outlined(clean.lower(), F_CAP, col)
    return cap_cache[key]


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


def frame_at(fi, segs, cards_cache):
    tt = fi / FPS
    # segmento actual
    k = max(j for j, s in enumerate(segs) if s[0] <= tt)
    s0, name, mov, sfx, extra = segs[k]
    s1 = segs[k + 1][0] if k + 1 < len(segs) else DUR
    u = (tt - s0) / max(0.01, s1 - s0)
    src = shot(name)
    sw, sh = src.size
    z, ox, oy = 1.0, 0.0, 0.0
    if mov == "in":
        z = 1.0 + 0.08 * u
    elif mov == "out":
        z = 1.1 - 0.08 * u
    elif mov == "pushfast":
        z = 1.0 + 0.22 * ease(u * 1.4)
    elif mov == "punch":
        z = 1.3 - 0.1 * ease((tt - s0) * 4)
    elif mov == "pan":
        z = 1.12
        ox = (u - 0.5) * 0.09 * sw
    elif mov == "shake":
        z = 1.12
    # rebote de entrada en cada corte
    z *= 1.0 + 0.045 * max(0.0, 1 - (tt - s0) * 6)
    shake = 0.0
    if mov == "shake" or extra == "glitch":
        shake = 14 * max(0.25, 1 - (tt - s0) * 1.5)
    if mov == "punch":
        shake = 10 * max(0.0, 1 - (tt - s0) * 5)
    ox += random.uniform(-shake, shake)
    oy += random.uniform(-shake, shake)
    cw, ch_ = sw / z, sh / z
    focus = 0.40 if name.startswith("p_") and name not in ("p_amplio", "p_lateral") else 0.5
    cy_c = min(max(sh * focus, ch_ / 2), sh - ch_ / 2)
    cx, cy = sw / 2 + ox, cy_c + oy
    cx = min(max(cx, cw / 2), sw - cw / 2)
    cy = min(max(cy, ch_ / 2), sh - ch_ / 2)
    box = (cx - cw / 2, cy - ch_ / 2, cx + cw / 2, cy + ch_ / 2)
    im = src.resize((W, H), Image.BILINEAR, box=box)
    # gradación
    if extra in ("gray", "dark", "red", "glitch"):
        g = im.convert("L").convert("RGB")
        im = Image.blend(im, g, 0.65 if extra == "gray" else 0.35)
        if extra == "red":
            im = Image.blend(im, Image.new("RGB", (W, H), (120, 10, 10)), 0.18)
        im = Image.composite(BLACK, im, VIGN.point(lambda v: min(255, int(v * 1.4))))
    elif extra == "warm":
        im = Image.blend(im, Image.new("RGB", (W, H), (255, 170, 80)), 0.08)
        im = Image.composite(BLACK, im, VIGN.point(lambda v: v // 2))
    else:
        im = Image.composite(BLACK, im, VIGN.point(lambda v: v // 2))
    if extra == "glitch" and (tt - s0) < 0.6:
        a = np.array(im)
        sh_ = int(16 * (1 - (tt - s0) / 0.6))
        a[:, :, 0] = np.roll(a[:, :, 0], sh_, axis=1)
        a[:, :, 2] = np.roll(a[:, :, 2], -sh_, axis=1)
        for _ in range(5):
            y = random.randint(0, H - 40)
            y2 = min(H, y + random.randint(8, 40))
            a[y:y2] = np.roll(a[y:y2], random.randint(-60, 60), axis=1)
        im = Image.fromarray(a)
    im = im.convert("RGBA")
    d = ImageDraw.Draw(im)
    # partículas pixel
    for p in PARTICLES:
        x = (p[0] + math.sin(tt * 0.7 + p[4]) * 20) % W
        y = (p[1] - tt * p[3]) % H
        s = p[2]
        d.rectangle((x, y, x + s, y + s), fill=(255, 255, 255, 70))
    # flash
    if extra == "flash" and tt - s0 < 0.35:
        im = Image.blend(im, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.85 * (1 - (tt - s0) / 0.35))
    # título del gancho
    hs, he, hl = HOOK_TITLE
    if hs <= tt < he:
        for i, ln in enumerate(hl):
            app = hs + i * 0.55
            if tt >= app:
                img = outlined(ln, F_HOOK, (255, 255, 255) if i % 2 == 0 else (255, 210, 60), stroke=7)
                sc = 1 + 0.4 * max(0, 1 - (tt - app) * 6)
                if sc != 1:
                    img = img.resize((int(img.width * sc), int(img.height * sc)), Image.NEAREST)
                im.alpha_composite(img, (W // 2 - img.width // 2, 150 + i * 70 - (img.height - 60) // 2))
    # tarjetas
    for (wi, dur, kind, data) in CARDS:
        a0 = t(wi)
        if a0 <= tt < a0 + dur:
            if kind == "list":
                n = 1 + sum(1 for j in range(147, 154) if WORDS[j][1] <= tt and WORDS[j][0].rstrip(",.").lower() in data)
                card = list_card(data, min(n, len(data)))
            else:
                if (wi, kind) not in cards_cache:
                    cards_cache[(wi, kind)] = {"chat": chat_card, "system": system_card, "gift": lambda _: gift_card()}[kind](data)
                card = cards_cache[(wi, kind)]
            k_in = ease((tt - a0) * 5)
            k_out = ease((a0 + dur - tt) * 6)
            al = min(k_in, k_out)
            y = int(60 + 50 * (1 - k_in))
            if kind == "gift":
                ang = math.sin(tt * 6) * 6
                card = card.rotate(ang, resample=Image.BICUBIC, expand=True)
                y = 70
            if kind == "system":
                y = 600
            c = card.copy()
            c.putalpha(c.getchannel("A").point(lambda v: int(v * al)))
            im.alpha_composite(c, (W // 2 - c.width // 2, y))
    # subtítulo palabra por palabra
    cur = None
    for i, (w_, a, b) in enumerate(WORDS):
        nxt = WORDS[i + 1][1] if i + 1 < len(WORDS) else b + 0.6
        if a <= tt < min(nxt, b + 0.5):
            cur = (i, w_, a)
            break
    cy0 = int(H * 0.70)
    if cur:
        img = caption_img(cur[1])
        sc = 1 + 0.28 * max(0, 1 - (tt - cur[2]) * 9)
        if img.width * sc > W - 40:
            sc = (W - 40) / img.width
        if sc != 1:
            img = img.resize((int(img.width * sc), int(img.height * sc)), Image.BILINEAR)
        im.alpha_composite(img, (W // 2 - img.width // 2, cy0 - img.height // 2))
    for (a, b, txt, col) in LABELS:
        ta, tb = t(a), WORDS[b][2] + 0.4
        if ta <= tt < tb:
            img = outlined(txt, F_LAB, col, stroke=5)
            sc = 1 + 0.3 * max(0, 1 - (tt - ta) * 7)
            if sc != 1:
                img = img.resize((int(img.width * sc), int(img.height * sc)), Image.NEAREST)
            im.alpha_composite(img, (W // 2 - img.width // 2, cy0 - 95 - img.height // 2))
    # barra de progreso
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, W, 8), fill=(0, 0, 0, 120))
    d.rectangle((0, 0, int(W * tt / DUR), 8), fill=(255, 210, 60, 255))
    return im.convert("RGB")


# ---------------------------------------------------------------- audio
def load_voice():
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", P("voz_chris.mp3"), "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def env(n, a=0.005, r=0.2):
    x = np.arange(n) / SR
    return np.minimum(1, x / a) * np.exp(-x / r)


def sfx(kind):
    n = int(SR * {"whoosh": 0.45, "boom": 1.6, "hit": 0.6, "pop": 0.15, "down": 1.0, "ding": 1.2}[kind])
    x = np.arange(n) / SR
    rng = np.random.default_rng(len(kind))
    if kind == "whoosh":
        noise = rng.standard_normal(n)
        # filtro paso banda deslizante aproximado con media móvil variable
        out = np.zeros(n)
        acc = 0.0
        for i in range(n):
            k = 0.02 + 0.25 * math.sin(math.pi * i / n)
            acc += k * (noise[i] - acc)
            out[i] = acc
        return out * np.sin(np.pi * x / x[-1]) ** 2 * 0.35
    if kind == "boom":
        f = 70 * np.exp(-x * 2.5) + 35
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.003, 0.6) * 0.9
    if kind == "hit":
        f = 140 * np.exp(-x * 9) + 50
        return (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.18) * 0.8
                + rng.standard_normal(n) * env(n, 0.001, 0.03) * 0.25)
    if kind == "pop":
        f = 900 * np.exp(-x * 25) + 500
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.001, 0.04) * 0.45
    if kind == "down":
        f = 500 * np.exp(-x * 2) + 80
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.01, 0.5) * 0.3
    if kind == "ding":
        return (np.sin(2 * np.pi * 1318 * x) + 0.5 * np.sin(2 * np.pi * 2637 * x)) * env(n, 0.002, 0.35) * 0.25
    return np.zeros(n)


def music(n):
    """Pad lo-fi tranquilo: Am7 - Fmaj7 - Cmaj7 - G6, 72 bpm, con bombo suave y crujido de vinilo."""
    x = np.arange(n) / SR
    out = np.zeros(n)
    beat = 60 / 72
    bar = beat * 4
    chords = [[57, 60, 64, 67], [53, 57, 60, 64], [48, 52, 55, 59], [55, 59, 62, 64]]
    mtof = lambda m: 440 * 2 ** ((m - 69) / 12)  # noqa: E731
    for ci in range(int(n / SR / bar) + 1):
        a = int(ci * bar * SR)
        b = min(n, int((ci + 1) * bar * SR) + int(0.3 * SR))
        if a >= n:
            break
        seg = x[a:b] - x[a]
        e = np.minimum(1, seg / 0.6) * np.exp(-seg / 5)
        for m in chords[ci % 4]:
            f = mtof(m)
            out[a:b] += (np.sin(2 * np.pi * f * seg) + 0.3 * np.sin(2 * np.pi * 2 * f * seg + 0.3)) * e * 0.05
        root = mtof(chords[ci % 4][0] - 12)
        out[a:b] += np.sin(2 * np.pi * root * seg) * e * 0.08
        for bt in (0, 2):  # bombo suave
            s = int((ci * bar + bt * beat) * SR)
            kn = int(0.35 * SR)
            if s + kn < n:
                kx = np.arange(kn) / SR
                out[s:s + kn] += np.sin(2 * np.pi * np.cumsum(55 * np.exp(-kx * 8) + 45) / SR) * np.exp(-kx * 9) * 0.22
    rng = np.random.default_rng(1)
    crackle = (rng.random(n) > 0.9993) * rng.standard_normal(n) * 0.08
    return out + crackle + rng.standard_normal(n) * 0.002


def build_audio(segs):
    voice = load_voice()
    n = int(DUR * SR)
    mix = np.zeros(n)
    mix[:len(voice)] += voice[:n] * 1.0
    # música con ducking según la envolvente de la voz
    m = music(n)
    venv = np.abs(mix)
    k = int(0.25 * SR)
    cs = np.concatenate([[0.0], np.cumsum(venv)])
    lo = np.clip(np.arange(n) - k // 2, 0, n)
    hi = np.clip(np.arange(n) + k // 2, 0, n)
    venv = (cs[hi] - cs[lo]) / k
    duck = 1 - 0.65 * np.clip(venv / 0.05, 0, 1)
    mix += m * duck * 0.4
    cache = {}
    events = [(s[0], s[3]) for s in segs if s[3]]
    events += [(t(c[0]), "pop") for c in CARDS]
    events += [(t(lb[0]), "ding") for lb in LABELS if lb[3] == (120, 230, 140)]
    for at, kind in events:
        if kind not in cache:
            cache[kind] = sfx(kind)
        s = cache[kind]
        i = int(max(0, at - (0.12 if kind == "whoosh" else 0)) * SR)
        j = min(n, i + len(s))
        mix[i:j] += s[:j - i] * 0.8
    # fade out final
    fo = int(1.5 * SR)
    mix[-fo:] *= np.linspace(1, 0, fo)
    peak = np.max(np.abs(mix))
    mix = mix / peak * 0.95
    pcm = (mix * 32767).astype(np.int16)
    with wave.open(P("mezcla.wav"), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())


def main():
    segs = [(t(i), name, mov, sfx_, extra) for i, name, mov, sfx_, extra in EDIT]
    segs[0] = (0.0,) + segs[0][1:]
    print("audio...")
    build_audio(segs)
    out = P("video_podcast_prueba.mp4")
    proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-i", P("mezcla.wav"), "-c:v", "libx264", "-preset", "medium",
                             "-crf", "19", "-pix_fmt", "yuv420p", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "192k", "-shortest",
                             "-movflags", "+faststart", out], stdin=subprocess.PIPE)
    cards_cache = {}
    for fi in range(NF):
        proc.stdin.write(frame_at(fi, segs, cards_cache).tobytes())
        if fi % 300 == 0:
            print("frame", fi, "/", NF, flush=True)
    proc.stdin.close()
    proc.wait()
    print("listo:", out)


if __name__ == "__main__":
    main()
