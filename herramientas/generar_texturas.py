"""Genera los atlas de textura propios de la megaciudad (requiere Pillow + numpy).

    python herramientas/generar_texturas.py

Los resultados ya están versionados en recursos/texturas, así que Blender NO
necesita Pillow: sólo hay que volver a lanzar este script para rediseñar los
anuncios, letreros o interiores.

Disposición de los atlas (columnas x filas):
    ventanas.png      8 x 8   interiores de habitación/oficina
    pantallas.jpg     4 x 8   anuncios apaisados 2:1
    letreros_v.jpg   16 x 2   rótulos verticales 1:4
    letreros_h.jpg    4 x 8   rótulos horizontales 4:1
    tiendas.jpg       4 x 4   interiores de comercio
    hologramas.png    4 x 2   figuras holográficas 1:2 (sobre negro)
    paneles_*.png             PBR teselable de chapa futurista
"""
import math
import os
import random

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SAL = os.path.join(RAIZ, "recursos", "texturas")
FUE = os.path.join(RAIZ, "recursos", "fuentes")
os.makedirs(SAL, exist_ok=True)

DELA, AUDIO, MONO = "DelaGothicOne-Regular.ttf", "Audiowide-Regular.ttf", "Monoton-Regular.ttf"
PACI, BEBAS, RAJ = "Pacifico-Regular.ttf", "BebasNeue-Regular.ttf", "Rajdhani-Bold.ttf"
ROCK, TILT = "RocknRollOne-Regular.ttf", "TiltNeon.ttf"

CIAN, TURQ, AZUL = (40, 225, 255), (30, 255, 205), (45, 95, 255)
VIOL, MAGE, ROSA = (150, 60, 255), (255, 30, 140), (255, 110, 190)
NARA, AMAR, ROJO = (255, 125, 30), (255, 215, 60), (255, 40, 45)
BLAN = (235, 250, 255)
PALETA = [CIAN, TURQ, AZUL, VIOL, MAGE, ROSA, NARA, AMAR, ROJO, BLAN]


def fuente(nombre, tam):
    return ImageFont.truetype(os.path.join(FUE, nombre), int(tam))


def mezcla(a, b, t):
    return tuple(int(x + (y - x) * t) for x, y in zip(a, b))


def degradado(w, h, c0, c1, ang=90):
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(ang)
    t = (x / w - .5) * math.cos(a) + (y / h - .5) * math.sin(a) + .5
    t = np.clip(t, 0, 1)[..., None]
    img = np.array(c0, np.float32) * (1 - t) + np.array(c1, np.float32) * t
    return Image.fromarray(img.astype(np.uint8))


def ajustar(nombre, txt, w, h):
    """Mayor tamaño de fuente con el que `txt` cabe en w x h."""
    t = h * 1.3
    while t > 6:
        f = fuente(nombre, t)
        b = f.getbbox(txt)
        if b[2] - b[0] <= w and b[3] - b[1] <= h:
            return f
        t *= .94
    return fuente(nombre, 6)


def texto(img, txt, caja, nombre, color, brillo=0.0, ancla="c"):
    x0, y0, x1, y1 = caja
    f = ajustar(nombre, txt, x1 - x0, y1 - y0)
    b = f.getbbox(txt)
    w, h = b[2] - b[0], b[3] - b[1]
    px = x0 if ancla == "i" else (x1 - w if ancla == "d" else (x0 + x1 - w) / 2)
    py = (y0 + y1 - h) / 2
    if nombre == DELA:          # trazo muy grueso: menos halo o los kanji se empastan
        brillo *= .42
    if brillo:
        capa = Image.new("RGB", img.size)
        ImageDraw.Draw(capa).text((px - b[0], py - b[1]), txt, font=f, fill=color)
        halo = capa.filter(ImageFilter.GaussianBlur(max(2, h * .16)))
        halo = halo.point(lambda v: min(255, int(v * brillo)))
        img.paste(ImageChops.add(img, halo))
    ImageDraw.Draw(img).text((px - b[0], py - b[1]), txt, font=f, fill=color)


def texto_vertical(img, txt, caja, nombre, color, brillo=0.0):
    x0, y0, x1, y1 = caja
    paso = (y1 - y0) / len(txt)
    for i, ch in enumerate(txt):
        texto(img, ch, (x0, y0 + i * paso + paso * .06, x1, y0 + (i + 1) * paso - paso * .06),
              nombre, color, brillo)


# --------------------------------------------------------------- interiores
def ventanas():
    n, t = 8, 128
    at = Image.new("RGB", (n * t, n * t))
    R = random.Random(11)
    for i in range(n * n):
        tono = R.choice([(255, 255, 255), (235, 245, 255), (255, 238, 215)])
        base = R.uniform(.45, .85)
        im = degradado(t, t, mezcla((0, 0, 0), tono, base), mezcla((0, 0, 0), tono, base * .45))
        d = ImageDraw.Draw(im)
        k = i % 8
        if k == 0:      # oficina con luminarias y mesas
            for x in range(8, t, 40):
                d.rectangle((x, 8, x + 26, 14), fill=(255, 255, 255))
            for x in range(4, t, 30):
                d.rectangle((x, 84, x + 22, 128), fill=(40, 44, 50))
                d.rectangle((x + 5, 70, x + 17, 82), fill=(120, 190, 220))
        elif k == 1:    # persiana veneciana
            for y in range(0, t, 7):
                d.rectangle((0, y, t, y + 3), fill=mezcla((0, 0, 0), tono, base * .35))
        elif k == 2:    # cortinas a medio cerrar
            c = mezcla((0, 0, 0), tono, .3)
            a = R.randint(20, 60)
            d.rectangle((0, 0, a, t), fill=c)
            d.rectangle((t - R.randint(10, 50), 0, t, t), fill=c)
            for x in range(0, a, 9):
                d.line((x, 0, x, t), fill=mezcla((0, 0, 0), tono, .15), width=2)
        elif k == 3:    # silueta de persona
            x = R.randint(30, 90)
            d.ellipse((x - 9, 44, x + 9, 64), fill=(12, 12, 16))
            d.rounded_rectangle((x - 17, 64, x + 17, 140), 10, fill=(12, 12, 16))
        elif k == 4:    # estanterías
            for y in range(20, t, 26):
                d.rectangle((0, y, t, y + 3), fill=(26, 24, 26))
                x = 3
                while x < t - 8:
                    w = R.randint(4, 12)
                    d.rectangle((x, y - R.randint(9, 20), x + w, y),
                                fill=mezcla((20, 20, 24), R.choice(PALETA), R.uniform(.1, .5)))
                    x += w + R.randint(1, 6)
        elif k == 5:    # planta diáfana con pilar
            d.rectangle((0, 0, t, 10), fill=(255, 255, 255))
            d.rectangle((R.randint(20, 90), 0, R.randint(91, 110), t), fill=(46, 48, 54))
            d.rectangle((0, 100, t, t), fill=(34, 36, 42))
        elif k == 6:    # estor bajado
            d.rectangle((0, 0, t, R.randint(40, 100)), fill=mezcla((0, 0, 0), tono, base * .5))
        else:           # sala con pantalla encendida
            c = R.choice(PALETA)
            d.rectangle((0, 0, t, t), fill=mezcla((8, 8, 12), c, .22))
            d.rectangle((30, 40, 98, 80), fill=mezcla(c, (255, 255, 255), .45))
            d.rectangle((0, 98, t, t), fill=(10, 10, 14))
        at.paste(im.filter(ImageFilter.GaussianBlur(.8)), ((i % n) * t, (i // n) * t))
    at.save(os.path.join(SAL, "ventanas.png"), optimize=True)


# ----------------------------------------------------------------- anuncios
def f_sol(im, d, w, h, c, R):
    cx, cy, r = w * .72, h * .5, h * .36
    for i in range(14):
        y = cy - r + i * 2 * r / 14
        s = math.sqrt(max(0, r * r - (y + r / 14 - cy) ** 2))
        d.rectangle((cx - s, y, cx + s, y + (2 * r / 14) * (1 - i / 18)), fill=mezcla(AMAR, c, i / 13))
    for i in range(7):
        y = h * .78 + i * i * h * .006 + i * 8
        d.line((w * .45, y, w, y), fill=c, width=2)


def f_ojo(im, d, w, h, c, R):
    cx, cy = w * .70, h * .5
    pts = [(cx + math.cos(a) * w * .26, cy + math.sin(a) * h * .30 * (1 - .35 * abs(math.cos(a)) ** 3))
           for a in np.linspace(0, 2 * math.pi, 90)]
    d.polygon(pts, fill=(225, 240, 250))
    for r, col in ((.25, mezcla(c, (0, 0, 0), .5)), (.235, c), (.12, (6, 6, 12))):
        d.ellipse((cx - h * r, cy - h * r, cx + h * r, cy + h * r), fill=col)
    for i in range(70):
        a = i / 70 * 2 * math.pi
        d.line((cx + math.cos(a) * h * .125, cy + math.sin(a) * h * .125,
                cx + math.cos(a) * h * R.uniform(.17, .23), cy + math.sin(a) * h * R.uniform(.17, .23)),
               fill=mezcla(c, BLAN, R.random()), width=2)
    d.ellipse((cx - h * .11, cy - h * .15, cx - h * .03, cy - h * .07), fill=(255, 255, 255))
    d.line(pts + [pts[0]], fill=(10, 5, 20), width=9)


def f_lata(im, d, w, h, c, R):
    for i in range(3):
        cx = w * (.58 + i * .15)
        an, al = w * .055, h * .33
        im.paste(degradado(int(2 * an), int(2 * al), mezcla(c, (0, 0, 0), .5), mezcla(c, BLAN, .4), 0),
                 (int(cx - an), int(h * .5 - al)))
        d.ellipse((cx - an, h * .5 - al - 14, cx + an, h * .5 - al + 14), fill=(205, 215, 225))
        d.rectangle((cx - an, h * .47, cx + an, h * .62), fill=BLAN)
        texto(im, "夢", (cx - an, h * .47, cx + an, h * .62), DELA, c)


def f_planeta(im, d, w, h, c, R):
    cx, cy, r = w * .72, h * .5, h * .27
    for i in range(130):
        x, y = R.randint(0, w), R.randint(0, h)
        d.point((x, y), fill=BLAN)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=mezcla(c, (0, 0, 0), .35))
    d.ellipse((cx - r * .95, cy - r * .95, cx + r * .7, cy + r * .7), fill=c)
    for k in range(4):
        q = 1.45 + k * .13
        d.arc((cx - r * q, cy - r * .42 * q / 1.5, cx + r * q, cy + r * .42 * q / 1.5), -22, 202,
              fill=mezcla(BLAN, c, k / 4), width=7)


def f_auto(im, d, w, h, c, R):
    x, y, s = w * .47, h * .62, w * .5
    d.polygon([(x, y), (x + s * .1, y - s * .07), (x + s * .32, y - s * .20), (x + s * .62, y - s * .20),
               (x + s * .86, y - s * .07), (x + s, y - s * .03), (x + s * .98, y + s * .05), (x, y + s * .05)],
              fill=(16, 18, 26))
    d.polygon([(x + s * .24, y - s * .08), (x + s * .36, y - s * .17), (x + s * .60, y - s * .17),
               (x + s * .74, y - s * .08)], fill=c)
    d.line((x, y + s * .055, x + s, y + s * .055), fill=c, width=8)
    d.rectangle((x + s * .93, y - s * .01, x + s, y + s * .015), fill=BLAN)


def f_ramen(im, d, w, h, c, R):
    cx, cy = w * .72, h * .55
    d.pieslice((cx - h * .36, cy - h * .36, cx + h * .36, cy + h * .36), 0, 180, fill=ROJO)
    d.ellipse((cx - h * .36, cy - h * .09, cx + h * .36, cy + h * .09), fill=AMAR)
    for i in range(9):
        d.arc((cx - h * .3 + i * h * .06, cy - h * .07, cx - h * .15 + i * h * .06, cy + h * .06), 0, 360,
              fill=(255, 240, 190), width=4)
    d.line((cx + h * .05, cy - h * .02, cx + h * .38, cy - h * .42), fill=(200, 120, 60), width=9)
    d.line((cx + h * .11, cy - h * .02, cx + h * .45, cy - h * .39), fill=(200, 120, 60), width=9)
    for i in range(3):
        px = cx - h * .18 + i * h * .13
        d.line([(px + math.sin(t * .7) * 10, cy - h * .13 - t * h * .025) for t in range(10)], fill=BLAN, width=5)


def f_ondas(im, d, w, h, c, R):
    for i in range(34):
        f = R.uniform(1, 1.3)
        d.line([(w * .42 + x, h * .5 + math.sin(x / w * 13 * f + i * .16) * h * .34 * math.sin(x / (w * .58) * math.pi)
                 * (1 - i / 40)) for x in range(0, int(w * .58), 6)], fill=mezcla(c, BLAN, i / 40), width=3)


def f_datos(im, d, w, h, c, R):
    v = h * .7
    for i in range(34):
        x = w * .45 + i * w * .016
        nv = min(h * .85, max(h * .2, v + R.uniform(-1, .72) * h * .08))
        d.rectangle((x, min(v, nv), x + w * .010, max(v, nv) + 4), fill=TURQ if nv < v else MAGE)
        v = nv
    for k in range(5):
        d.line((w * .45, h * (.2 + .15 * k), w * .99, h * (.2 + .15 * k)), fill=mezcla((0, 0, 0), c, .35))


def f_rejilla(im, d, w, h, c, R):
    for i in range(30):
        d.line((w * .7 + (i - 15) * 10, h * .5, w * .7 + (i - 15) * 90, h), fill=c, width=2)
    for i in range(9):
        y = h * .5 + (i / 9) ** 2 * h * .5
        d.line((w * .3, y, w, y), fill=c, width=2)
    pts = [(w * .4, h * .5)]
    for i in range(9):
        pts += [(w * (.43 + i * .065), h * R.uniform(.12, .42)), (w * (.46 + i * .065), h * .46)]
    d.polygon(pts + [(w, h * .5)], fill=mezcla((0, 0, 0), c, .35), outline=BLAN)


def f_flor(im, d, w, h, c, R):
    for q in range(3):
        cx, cy, s = w * (.6 + .15 * q), h * (.36 + .16 * (q % 2) + .06), h * (.2 - .03 * q)
        for k in range(5):
            a = k / 5 * 2 * math.pi - math.pi / 2 + q * .4
            px, py = cx + math.cos(a) * s * .72, cy + math.sin(a) * s * .72
            d.ellipse((px - s * .55, py - s * .55, px + s * .55, py + s * .55), fill=mezcla(ROSA, BLAN, .15 * k))
        d.ellipse((cx - s * .24, cy - s * .24, cx + s * .24, cy + s * .24), fill=AMAR)


def f_capsula(im, d, w, h, c, R):
    for i in range(6):
        x, y = w * (.56 + .14 * (i % 3)), h * (.32 + .34 * (i // 3))
        d.rounded_rectangle((x - w * .055, y - h * .06, x + w * .055, y + h * .06), h * .06, fill=BLAN)
        d.rounded_rectangle((x - w * .055, y - h * .06, x + w * .01, y + h * .06), h * .06, fill=PALETA[(i * 3) % 9])


def f_gato(im, d, w, h, c, R):
    cx, cy, r = w * .72, h * .56, h * .27
    for s in (-1, 1):
        d.polygon([(cx + s * r * .95, cy - r * .3), (cx + s * r * .85, cy - r * 1.35), (cx + s * r * .2, cy - r * .85)],
                  fill=BLAN)
        d.polygon([(cx + s * r * .82, cy - r * .5), (cx + s * r * .77, cy - r * 1.1), (cx + s * r * .4, cy - r * .85)],
                  fill=MAGE)
    d.ellipse((cx - r * 1.1, cy - r, cx + r * 1.1, cy + r), fill=BLAN)
    for s in (-1, 1):
        d.arc((cx + s * r * .5 - r * .25, cy - r * .3, cx + s * r * .5 + r * .25, cy + r * .2), 180, 360,
              fill=(20, 10, 30), width=9)
        for k in range(3):
            d.line((cx + s * r * .6, cy + r * (.3 + k * .1), cx + s * r * 1.35, cy + r * (.2 + k * .2)),
                   fill=(20, 10, 30), width=4)
    d.polygon([(cx - 14, cy + r * .18), (cx + 14, cy + r * .18), (cx, cy + r * .34)], fill=MAGE)


FIG = [f_sol, f_ojo, f_lata, f_planeta, f_auto, f_ramen, f_ondas, f_datos, f_rejilla, f_flor, f_capsula, f_gato]
ANUNCIOS = [
    ("NEXO", "未来都市", "EL FUTURO YA VIVE AQUÍ", 0, MAGE), ("OMNIVIA", "全視界", "VEMOS POR TI", 1, CIAN),
    ("NOVA COLA", "超炭酸", "DESPIERTA LA NOCHE", 2, ROJO), ("ORBITAL", "月面旅行", "LUNA · 3 DÍAS · DESDE 9 900", 3, VIOL),
    ("VOLTA", "飛行車", "MODELO S-9 AÉREO", 4, CIAN), ("RAMEN 24H", "拉麺横丁", "NIVEL 14 · PUENTE ESTE", 5, NARA),
    ("RESONA", "音楽", "NEURO AUDIO", 6, VIOL), ("ZENITH", "取引所", "ÍNDICE +4.82 %", 7, TURQ),
    ("ARCADIA", "電脳街", "MUNDOS SIN LÍMITE", 8, MAGE), ("SAKURA", "桜花", "SÍNTESIS BOTÁNICA", 9, ROSA),
    ("HELIX BIO", "長寿薬", "CIEN AÑOS MÁS", 10, TURQ), ("SUERTE", "招福", "LOTERÍA DE LA BAHÍA", 11, AMAR),
    ("AOI", "青電力", "FUSIÓN LIMPIA", 6, AZUL), ("KURO-9", "黒九", "SEGURIDAD TOTAL", 1, ROJO),
    ("MARINA", "海鮮市場", "PESCA DEL DÍA", 5, CIAN), ("LUMEN", "光", "LUZ PARA TODOS", 0, AMAR),
    ("TSUKI", "月光", "HOTEL CÁPSULA", 3, AZUL), ("MEMENTO", "記憶", "RECUERDOS A MEDIDA", 1, VIOL),
    ("HYDRA", "水都", "AGUA PURA", 6, CIAN), ("PULSO", "心臓", "IMPLANTES 2.0", 7, MAGE),
    ("KAIJU", "怪獣", "EN CINES 5D", 8, ROJO), ("LOTO", "蓮", "SPA FLOTANTE", 9, TURQ),
    ("SYNTH", "合成", "VITAMINAS", 10, VIOL), ("NEKO", "猫喫茶", "CAFÉ ROBÓTICO", 11, ROSA),
    ("GINGA", "銀河", "VUELOS DIARIOS", 3, MAGE), ("DRIFT", "疾走", "CARRERAS AÉREAS", 4, NARA),
    ("BAHÍA NEÓN", "夜市", "MERCADO NOCTURNO", 5, MAGE), ("IRIS", "虹彩", "IDENTIDAD DIGITAL", 1, TURQ),
    ("QUASAR", "量子", "CÓMPUTO CUÁNTICO", 7, AZUL), ("FIZZ", "泡", "SABOR ELÉCTRICO", 2, TURQ),
    ("SOLARIS", "太陽", "TORRE NORTE", 0, NARA), ("ECO", "静寂", "ZONA DE SILENCIO", 6, BLAN),
]


def pantallas():
    w, h = 1024, 512
    at = Image.new("RGB", (4 * w, 8 * h))
    for i, (marca, cjk, lema, fig, c) in enumerate(ANUNCIOS):
        R = random.Random(100 + i)
        c2 = R.choice(PALETA)
        im = degradado(w, h, mezcla((4, 4, 16), c, R.uniform(.12, .5)), mezcla((6, 3, 20), c2, R.uniform(.1, .45)),
                       R.choice([0, 30, 90, 150]))
        d = ImageDraw.Draw(im)
        for _ in range(6):
            x = R.randint(-200, w)
            d.polygon([(x, 0), (x + 90, 0), (x - 120, h), (x - 210, h)], fill=mezcla(im.getpixel((min(w - 1, max(0, x)), 10)), c, .16))
        FIG[fig](im, d, w, h, c, R)
        est = i % 4
        if est == 0:
            texto(im, cjk, (40, 40, 470, 270), DELA, BLAN, .9)
            texto(im, marca, (40, 300, 470, 400), AUDIO, c, .8)
        elif est == 1:
            texto(im, marca, (36, 60, 480, 230), BEBAS, BLAN, .9)
            texto(im, cjk, (36, 250, 480, 400), DELA, c, .8)
        elif est == 2:
            texto_vertical(im, cjk, (30, 30, 170, 480), DELA, c, .8)
            texto(im, marca, (195, 150, 500, 290), RAJ, BLAN, .8)
        else:
            texto(im, marca, (36, 130, 490, 290), TILT, BLAN, 1.2)
            texto(im, cjk, (36, 300, 330, 400), ROCK, c, .8)
        if est != 2:
            texto(im, lema, (40, 420, 470, 462), RAJ, BLAN)
        else:
            texto(im, lema, (195, 310, 500, 350), RAJ, c)
        d = ImageDraw.Draw(im)
        d.rectangle((0, 0, w - 1, h - 1), outline=c, width=6)
        d.rectangle((w - 110, 20, w - 20, 44), fill=c)
        at.paste(im, ((i % 4) * w, (i // 4) * h))
    at.save(os.path.join(SAL, "pantallas.jpg"), quality=88)


VERTICALES = ["ホテル", "酒場横丁", "電脳街", "拉麺", "薬局", "カラオケ", "質屋", "深夜食堂", "未来都市", "麻雀", "銀河旅館",
              "占い", "海鮮市場", "HOTEL", "NEÓN", "BAR", "夢幻", "桜花楼", "龍門", "CAFÉ", "映画館", "古書店", "SUSHI", "CLUB",
              "機械修理", "月光", "TAXI", "温泉", "大飯店", "義体屋", "TOKIO", "花園"]


def letreros_v():
    w, h = 256, 1024
    at = Image.new("RGB", (16 * w, 2 * h))
    for i, t in enumerate(VERTICALES):
        R = random.Random(300 + i)
        c = PALETA[(i * 7 + 1) % len(PALETA)]
        modo = i % 4
        if modo == 0:       # caja luminosa clara
            im = degradado(w, h, mezcla(BLAN, c, .12), mezcla(BLAN, c, .45))
            col, b = mezcla(c, (30, 0, 20), .55), 0
        elif modo == 1:     # neón sobre negro
            im = Image.new("RGB", (w, h), mezcla((3, 3, 8), c, .06))
            col, b = mezcla(c, BLAN, .25), 1.5
        elif modo == 2:     # fondo saturado
            im = degradado(w, h, c, mezcla(c, (10, 0, 30), .55))
            col, b = BLAN, .7
        else:               # damero de colores por carácter
            im = Image.new("RGB", (w, h), (8, 8, 14))
            dd = ImageDraw.Draw(im)
            p = (h - 60) / len(t)
            for k in range(len(t)):
                dd.rectangle((26, 30 + k * p + 5, w - 26, 30 + (k + 1) * p - 5), fill=c if k % 2 == 0 else mezcla(BLAN, c, .2))
            col, b = (12, 6, 22), 0
        texto_vertical(im, t, (38, 44, w - 38, h - 44), DELA if R.random() < .7 else ROCK, col, b)
        d = ImageDraw.Draw(im)
        d.rectangle((6, 6, w - 7, h - 7), outline=mezcla(c, BLAN, .3), width=8)
        at.paste(im, ((i % 16) * w, (i // 16) * h))
    at.save(os.path.join(SAL, "letreros_v.jpg"), quality=88)


HORIZ = [("HOTEL", "ホテル"), ("OPEN", "営業中"), ("RAMEN", "拉麺"), ("FARMACIA", "薬局"), ("BAR 9", "酒場"), ("SUSHI", "寿司"),
         ("ELECTRÓNICA", "電気"), ("HARDWARE", "部品"), ("CLÍNICA", "義体"), ("CASINO", "遊技場"), ("TATUAJES", "刺青"),
         ("CAFÉ LUNA", "月"), ("SUEÑOS", "夢"), ("LAVANDERÍA", "洗濯"), ("DRONES", "無人機"), ("NOODLES", "麺"),
         ("ARCADE", "遊戯"), ("24 HORAS", "年中無休"), ("BIO-LAB", "生体"), ("TOKIO", "東京"), ("MARINA", "海"), ("KARAOKE", "歌"),
         ("IMPLANTES", "移植"), ("LIBROS", "本"), ("SAKE", "酒"), ("PIZZA NEÓN", "窯"), ("TAXI AÉREO", "空"), ("BANCO KURO", "黒"),
         ("MERCADO", "市場"), ("CINE 5D", "映画"), ("TÉ VERDE", "茶"), ("AURORA", "暁")]


def letreros_h():
    w, h = 1024, 256
    at = Image.new("RGB", (4 * w, 8 * h))
    for i, (a, b) in enumerate(HORIZ):
        c = PALETA[(i * 3) % len(PALETA)]
        modo = i % 3
        if modo == 0:
            im = Image.new("RGB", (w, h), mezcla((3, 3, 8), c, .07))
            c1, c2, br = mezcla(c, BLAN, .35), PALETA[(i * 3 + 4) % 10], 1.5
        elif modo == 1:
            im = degradado(w, h, c, mezcla(c, (12, 0, 30), .5), 0)
            c1, c2, br = BLAN, AMAR, .6
        else:
            im = degradado(w, h, BLAN, mezcla(BLAN, c, .35))
            c1, c2, br = mezcla(c, (20, 0, 20), .45), mezcla(c, (0, 0, 0), .7), 0
        texto(im, a, (40, 40, 690, 216), [TILT, BEBAS, AUDIO, RAJ][i % 4], c1, br)
        texto(im, b, (720, 44, 984, 212), DELA, c2, br)
        ImageDraw.Draw(im).rectangle((5, 5, w - 6, h - 6), outline=mezcla(c, BLAN, .3), width=8)
        at.paste(im, ((i % 4) * w, (i // 4) * h))
    at.save(os.path.join(SAL, "letreros_h.jpg"), quality=88)


def tiendas():
    t = 512
    at = Image.new("RGB", (4 * t, 4 * t))
    for i in range(16):
        R = random.Random(500 + i)
        c = PALETA[(i * 3 + 2) % 10]
        im = degradado(t, t, mezcla(BLAN, c, .25), mezcla((25, 20, 30), c, .3))
        d = ImageDraw.Draw(im)
        for x in range(30, t, 120):
            d.rectangle((x, 14, x + 80, 26), fill=(255, 255, 255))
        k = i % 4
        if k in (0, 2):     # estanterías con producto
            for y in range(110, 380, 66):
                d.rectangle((0, y, t, y + 7), fill=(30, 28, 34))
                x = 6
                while x < t - 20:
                    b = R.randint(12, 34)
                    al = R.randint(22, 52)
                    d.rectangle((x, y - al, x + b, y), fill=mezcla((40, 30, 40), R.choice(PALETA), R.uniform(.4, .95)))
                    x += b + R.randint(2, 9)
        elif k == 1:        # barra con taburetes y clientes
            for q in range(7):
                x = 20 + q * 72
                d.ellipse((x + 12, 70, x + 46, 104), fill=mezcla(AMAR, ROJO, R.random()))
            d.rectangle((0, 300, t, 330), fill=(50, 34, 28))
            for q in range(5):
                x = 40 + q * 96 + R.randint(-14, 14)
                d.ellipse((x - 20, 205, x + 20, 250), fill=(14, 10, 16))
                d.rounded_rectangle((x - 36, 246, x + 36, 400), 18, fill=(14, 10, 16))
        else:               # monitores
            for q in range(12):
                x, y = 20 + (q % 4) * 122, 60 + (q // 4) * 96
                d.rectangle((x, y, x + 106, y + 78), fill=mezcla((6, 6, 10), PALETA[(q + i) % 10], .8))
                d.rectangle((x + 10, y + 12, x + 60, y + 20), fill=BLAN)
        d.rectangle((0, 400, t, t), fill=mezcla((14, 12, 18), c, .16))
        for _ in range(R.randint(0, 2)):
            x = R.randint(60, t - 60)
            d.ellipse((x - 22, 190, x + 22, 240), fill=(8, 8, 12))
            d.rounded_rectangle((x - 42, 236, x + 42, 470), 22, fill=(8, 8, 12))
        at.paste(im.filter(ImageFilter.GaussianBlur(1.2)), ((i % 4) * t, (i // 4) * t))
    at.save(os.path.join(SAL, "tiendas.jpg"), quality=86)


def hologramas():
    """Figuras luminosas sobre negro: en Blender el negro pasa a transparente."""
    w, h = 512, 1024
    at = Image.new("RGB", (4 * w, 2 * h))
    for i in range(8):
        R = random.Random(700 + i)
        c = [CIAN, MAGE, TURQ, VIOL, CIAN, NARA, AZUL, ROSA][i]
        im = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(im)
        if i in (0, 3):       # retrato de perfil trazado con curvas de nivel
            perfil = [(.30, .16), (.42, .10), (.56, .09), (.68, .13), (.76, .21), (.78, .29), (.77, .33), (.83, .405),
                      (.785, .425), (.80, .455), (.785, .475), (.795, .50), (.765, .53), (.74, .575), (.62, .59),
                      (.60, .67), (.66, .73), (.86, .80), (.95, .90), (.97, 1.0), (.05, 1.0), (.07, .88), (.22, .78),
                      (.30, .70), (.28, .58), (.20, .46), (.17, .32), (.22, .22)]
            P = [((x if i == 0 else 1 - x) * w, y * h) for x, y in perfil]
            m = Image.new("L", (w, h))
            ImageDraw.Draw(m).polygon(P, fill=255)
            m = m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: 255 if v > 127 else 0)
            dist = m.filter(ImageFilter.GaussianBlur(38))
            a = np.asarray(dist, np.float32) / 255
            mm = np.asarray(m, np.float32) / 255
            y = np.mgrid[0:h, 0:w][0]
            ond = (np.sin(a * 60 + y * .012) > .72) * .85 + (1 - a) * 1.5 + .10
            fade = np.clip((h - y) / (h * .25), 0, 1)
            im = Image.fromarray((np.clip(mm * ond * fade, 0, 1)[..., None] * np.array(c)).astype(np.uint8))
            ex = (.66 if i == 0 else .34) * w
            d = ImageDraw.Draw(im)
            d.ellipse((ex - 24, h * .35 - 11, ex + 24, h * .35 + 11), fill=BLAN)
            d.ellipse((ex - 9, h * .35 - 9, ex + 9, h * .35 + 9), fill=c)
        elif i in (1, 5):     # rótulo CJK gigante
            texto_vertical(im, ["", "夜未央", "", "", "", "龍神祭"][i], (70, 60, w - 70, h - 130), DELA, c, 1.4)
            texto(im, ["", "NOCHE SIN FIN", "", "", "", "FESTIVAL 2187"][i], (50, h - 110, w - 50, h - 50), RAJ, BLAN, .8)
        elif i == 2:          # hélice de ADN
            for k in range(60):
                y = 60 + k * 15
                a = k * .24
                x0, x1 = w / 2 + math.sin(a) * 170, w / 2 - math.sin(a) * 170
                d.line((x0, y, x1, y), fill=mezcla((0, 0, 0), c, .45), width=4)
                for x, s in ((x0, math.cos(a)), (x1, -math.cos(a))):
                    r = 11 + 6 * s
                    d.ellipse((x - r, y - r, x + r, y + r), fill=mezcla(c, BLAN, .5 + .5 * s))
        elif i == 4:          # interfaz circular
            for r in range(40, 240, 22):
                a0 = R.randint(0, 360)
                d.arc((w / 2 - r, h * .4 - r, w / 2 + r, h * .4 + r), a0, a0 + R.randint(110, 330), fill=c, width=R.choice([2, 4, 10]))
            texto(im, "NEXO", (130, h * .36, w - 130, h * .44), AUDIO, BLAN, 1)
            for k in range(9):
                d.rectangle((60, h * .70 + k * 24, 60 + R.randint(60, 380), h * .70 + k * 24 + 10), fill=mezcla((0, 0, 0), c, .8))
        elif i == 6:          # botella
            d.polygon([(200, 330), (312, 330), (312, 420), (380, 520), (380, 900), (132, 900), (132, 520), (200, 420)],
                      outline=c, width=10)
            for k in range(20):
                d.line((142, 560 + k * 17, 370, 560 + k * 17), fill=mezcla((0, 0, 0), c, .3 + k / 32), width=8)
            d.rectangle((190, 270, 322, 326), fill=c)
            texto(im, "夢水", (150, 620, 362, 800), DELA, BLAN, 1)
            texto(im, "NOVA", (100, 100, w - 100, 220), TILT, BLAN, 1.4)
        else:                 # flor de loto
            for k in range(11):
                a = math.pi * (k / 10)
                px, py = w / 2 - math.cos(a) * 200, h * .52 - math.sin(a) * 230
                d.polygon([(w / 2, h * .56), ((w / 2 + px) / 2 - math.sin(a) * 45, (h * .56 + py) / 2 - 30 * math.cos(a)), (px, py),
                           ((w / 2 + px) / 2 + math.sin(a) * 45, (h * .56 + py) / 2 + 30 * math.cos(a))],
                          fill=mezcla((0, 0, 0), c, .25), outline=mezcla(c, BLAN, .3), width=5)
            texto(im, "LOTO", (90, h * .64, w - 90, h * .74), MONO, BLAN, 1)
        halo = im.filter(ImageFilter.GaussianBlur(14))
        im = ImageChops.add(im, halo.point(lambda v: int(v * .55)))
        at.paste(im, ((i % 4) * w, (i // 4) * h))
    at.save(os.path.join(SAL, "hologramas.png"), optimize=True)


# ----------------------------------------------------- chapa sci-fi teselable
def paneles():
    n = 1024
    R = random.Random(42)
    alt = np.full((n, n), .5, np.float32)
    alb = np.full((n, n), .5, np.float32)
    rug = np.full((n, n), .45, np.float32)

    def partir(x, y, w, h, p):
        if p == 0 or (max(w, h) < 200 and R.random() < .35) or min(w, h) < 48:
            v = R.uniform(-.1, .1)
            alt[y + 3:y + h - 3, x + 3:x + w - 3] += .22 + v
            alb[y + 3:y + h - 3, x + 3:x + w - 3] = R.uniform(.38, .66)
            rug[y + 3:y + h - 3, x + 3:x + w - 3] = R.uniform(.25, .55)
            q = R.random()
            if q < .18 and w > 60 and h > 60:       # rejilla de ventilación
                for yy in range(y + 16, y + h - 16, 12):
                    alt[yy:yy + 6, x + 16:x + w - 16] -= .3
                    alb[yy:yy + 6, x + 16:x + w - 16] = .1
            elif q < .5 and w > 70 and h > 70:      # panel rebajado
                m = 18
                alt[y + m:y + h - m, x + m:x + w - m] -= .16
                alb[y + m:y + h - m, x + m:x + w - m] *= .85
            for cx, cy in ((x + 10, y + 10), (x + w - 14, y + 10), (x + 10, y + h - 14), (x + w - 14, y + h - 14)):
                if w > 40 and h > 40:
                    alt[cy:cy + 5, cx:cx + 5] += .18
            return
        if w > h:
            k = int(w * R.choice([.33, .5, .5, .66]))
            partir(x, y, k, h, p - 1); partir(x + k, y, w - k, h, p - 1)
        else:
            k = int(h * R.choice([.33, .5, .5, .66]))
            partir(x, y, w, k, p - 1); partir(x, y + k, w, h - k, p - 1)

    partir(0, 0, n, n, 6)

    def ruido(oct0, semilla):
        rs = np.random.default_rng(semilla)
        out = np.zeros((n, n), np.float32)
        amp = 1.0
        for o in range(oct0, 9):
            m = 2 ** o
            g = rs.random((m, m), np.float32)
            g = np.pad(g, ((0, 1), (0, 1)), mode="wrap")
            im = Image.fromarray((g * 255).astype(np.uint8)).resize((n + n // m, n + n // m), Image.BICUBIC)
            out += np.asarray(im, np.float32)[:n, :n] / 255 * amp
            amp *= .6
        return (out - out.min()) / (out.max() - out.min())

    suc = ruido(2, 5)
    chor = np.asarray(Image.fromarray((ruido(5, 9) * 255).astype(np.uint8)).resize((n, 24)).resize((n, n), Image.BICUBIC), np.float32) / 255
    alb = alb * (.55 + .55 * suc) * (.75 + .35 * chor)
    rug = np.clip(rug + (suc - .5) * .5, .12, .95)
    a = np.asarray(Image.fromarray((np.clip(alt, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(.9)), np.float32) / 255
    gx = (np.roll(a, -1, 1) - np.roll(a, 1, 1)) * 5
    gy = (np.roll(a, -1, 0) - np.roll(a, 1, 0)) * 5
    nz = 1 / np.sqrt(gx ** 2 + gy ** 2 + 1)
    nor = np.stack([-gx * nz, gy * nz, nz], -1) * .5 + .5
    col = np.clip(alb[..., None] * np.array([.92, .98, 1.06]), 0, 1)
    Image.fromarray((col * 255).astype(np.uint8)).save(os.path.join(SAL, "paneles_color.jpg"), quality=90)
    Image.fromarray((rug * 255).astype(np.uint8)).save(os.path.join(SAL, "paneles_rugosidad.jpg"), quality=90)
    Image.fromarray((nor * 255).astype(np.uint8)).save(os.path.join(SAL, "paneles_normal.png"), optimize=True)


if __name__ == "__main__":
    for f in (ventanas, pantallas, letreros_v, letreros_h, tiendas, hologramas, paneles):
        f()
        print("ok", f.__name__)
