"""Distrito industrial: refinerías, naves, torres de refrigeración y silos."""
import math

import numpy as np

from ..nucleo.malla import chaflan, con_z, girar, rect, regular
from .comun import (AC, antena, azotea, banda, celosia, en_fachada, esquinas, pantalla, piel, planta_tecnica, plataforma, salientes, tiras,
                    torre)


def _chimenea(o, x, y, h, r=2.6, z=0):
    k = o.k
    k.revolucion([(r * 1.25, z), (r, z + h * .5), (r * .82, z + h)], "hormigon_osc", 14, (x, y, 0))
    k.revolucion([(r * .75, z + h - 1), (.05, z + h - 1.2)], "neon_naranja", 14, (x, y, 0))
    if o.lod < 2:
        for q in (.35, .62, .88):
            s = r * (1.25 - .5 * q) + .5
            k.toro((x, y, z + h * q), s, .22, "metal_sucio", 14, 4)
        k.cajas([[x + r, y, z + h * .9], [x - r, y, z + h * .9]], (.6, .6, .6), "baliza")


def _tuberia(o, x0, y0, x1, y1, z, n=5):
    """Rack de tuberías sobre pórticos."""
    d = np.array([x1 - x0, y1 - y0], float)
    L = np.linalg.norm(d)
    d /= L
    nrm = np.array([d[1], -d[0]])
    m = n if o.lod == 0 else max(1, n // 2)
    for i in range(m):
        q = np.array([x0, y0]) + nrm * (i - m / 2) * 1.5
        o.k.tubo([(*q, z), (*(q + d * L), z)], .3 + .25 * (i % 3 == 0), ["metal_sucio", "chapa_roja", "panel_claro"][i % 3], 6)
    if o.lod < 2:
        s = np.arange(3, L, 12)
        for sg in (-1, 1):
            q = np.array([x0, y0]) + d * s[:, None] + nrm * sg * n * .8
            o.k.cajas(con_z(q, 0), (.5, .5, z + .5), "metal_sucio")
        a = np.array([x0, y0]) + d * s[:, None]
        o.k.vigas(con_z(a - nrm * n * .8, z - .8), con_z(a + nrm * n * .8, z - .8), .5, .5, (0, 0, 1), "metal_sucio")
        o.k.cajas(con_z(a, z + 1.4), .45, "neon_ambar")


def _tanque(o, x, y, r, h, luz=None):
    k = o.k
    k.revolucion([(r, 0), (r, h), (r * .55, h + r * .22), (.05, h + r * .3)], "chapa", 24 if o.lod == 0 else 12, (x, y, 0), suave=False)
    if o.lod < 2:
        for z in np.arange(h * .25, h, h * .25):
            k.toro((x, y, z), r + .1, .18, "metal_sucio", 24, 4)
        if luz:
            k.toro((x, y, h), r + .3, .28, luz, 24, 4)
        a = np.linspace(0, 1.7, 14)
        k.tubo(np.column_stack([x + np.cos(a) * (r + .6), y + np.sin(a) * (r + .6), a / 1.7 * h]), .16, "metal_sucio", 4)


def fabrica(o):
    """Nave en diente de sierra con chimeneas y conductos."""
    r = o.r
    W, D = 96, 74
    H = r.uniform(20, 34)
    P = rect(W, D * .8, 0, -D * .1)
    torre(o, P, 0, H, "vidrio_naranja", marco="chapa", vano=6, piso=6, mont=(1.4, .8, 1), forj=(2.6, .6, 1), tapa="chapa")
    n = 7
    w = W / n
    y0, y1 = P[0][1], P[2][1]
    for i in range(n):          # lucernarios
        x = -W / 2 + i * w
        a, b, c = (x, H), (x + w * .25, H + 8), (x + w, H)
        o.k.cuad((a[0], y1, a[1]), (a[0], y0, a[1]), (b[0], y0, b[1]), (b[0], y1, b[1]), "vidrio_naranja", [[[0, 0], [12, 0], [12, 2], [0, 2]]])
        o.k.cuad((b[0], y1, b[1]), (b[0], y0, b[1]), (c[0], y0, c[1]), (c[0], y1, c[1]), "chapa", [[[0, 0], [D, 0], [D, w], [0, w]]])
        for y in (y0, y1):
            o.k.cuad((a[0], y, a[1]), (c[0], y, c[1]), (c[0], y, c[1] + .01), (b[0], y, b[1]), "chapa")
    for i in range(r.randint(2, 4)):
        _chimenea(o, -W * .38 + i * 17, D * .40, r.uniform(62, 128), r.uniform(2.4, 3.8))
    _tuberia(o, -W / 2, D * .34, W / 2, D * .34, 12, 6)
    salientes(o, P, 2, H, 30, ("chapa", "panel_medio", "chapa_roja"), 6, 6, (1, 4), (3, 2))
    if o.lod == 0:
        for _ in range(9):
            x = o.d.uniform(-.4, .4) * W
            z = o.d.uniform(5, H - 4)
            o.k.tubo([(x, D * .3 + 1, z), (x, D * .34, z + 3), (x, D * .4, z + 3), (x, D * .4, H + 12)], o.d.uniform(.5, 1.1), "metal_sucio", 8)
    banda(o, P, H - 1, .6, .8, "neon_naranja")
    o.meta.update(base=(W, D), alto=128)


def refineria(o):
    """Columnas de destilación, esferas, pasarelas y antorcha."""
    r = o.r
    W, D = 92, 78
    k = o.k
    for i in range(r.randint(5, 8)):
        x, y = r.uniform(-.4, .1) * W, r.uniform(-.4, .4) * D
        h, q = r.uniform(34, 92), r.uniform(1.8, 4.2)
        k.revolucion([(q * 1.2, 0), (q * 1.2, 4), (q, 5), (q, h * .6), (q * .8, h * .62), (q * .8, h), (.05, h + q)], r.choice(["metal_sucio", "panel_claro", "chapa"]), 14, (x, y, 0))
        if o.lod < 2:
            for z in np.arange(10, h, 9 if o.lod == 0 else 24):
                k.revolucion([(q * .8, z), (q + 1.7, z), (q + 1.7, z + .25), (q * .8, z + .25)], "metal_sucio", 12, (x, y, 0), suave=False)
                a = o.d.uniform(0, 6.28)
                k.cajas([[x + math.cos(a) * (q + 1.5), y + math.sin(a) * (q + 1.5), z + 1.2]], .5, "neon_" + o.d.choice(["ambar", "ambar", "blanco", "naranja"]))
            k.tubo([(x + q + .8, y, 2), (x + q + .8, y, h * .9), (x, y, h + q)], .35, "chapa_roja", 6)
        k.cajas([[x, y, h + q]], .8, "baliza")
    for i in range(3):
        x, y, q = W * .33, -D * .33 + i * D * .30, 9
        k.esfera((x, y, q + 4), q, "panel_claro", 22 if o.lod == 0 else 12)
        for a in range(8):
            t = a * math.pi / 4
            k.cajas([[x + math.cos(t) * q * .86, y + math.sin(t) * q * .86, 0]], (.6, .6, q + 4), "metal_sucio")
        k.toro((x, y, q + 4), q + .2, .3, "neon_ambar", 24, 4)
    for y in (-D * .45, -D * .02, D * .42):
        _tuberia(o, -W / 2, y, W / 2, y, r.uniform(7, 14), 6)
    # antorcha
    x, y, h = -W * .44, D * .42, 105
    celosia(o, (x, y, 0), (x, y, h), 4, g=.3)
    k.cilindro(x, y, 0, h + 6, .8, "metal_sucio", 8)
    k.revolucion([(.8, h + 5), (1.5, h + 6), (1.5, h + 7.2), (1.1, h + 7.2)], "metal_sucio", 12, (x, y, 0), suave=False)
    for i, (e, dx) in enumerate(((1.0, 0), (.72, .9), (.55, -.8))):     # tres lenguas superpuestas
        s = np.linspace(0, 1, 18)
        rad = 4.4 * e * np.sin(np.clip(s * .86 + .10, 0, 1) * math.pi) ** .8 * (1 - .45 * s)
        eje = np.column_stack([x + dx + np.sin(s * 5 + i * 2) * 1.6 * s, y + np.cos(s * 4 + i) * 1.4 * s, h + 7 + s * 27 * e])
        k.loft([np.column_stack([c[0] + np.cos(q) * w, c[1] + np.sin(q) * w, q * 0 + c[2]]) for q in [np.arange(20) / 20 * 2 * math.pi] for c, w in zip(eje, rad)],
               "llama", suave=True, uv="01")
    # estructura abierta
    X, Y, n = np.linspace(-6, 18, 4), np.linspace(-14, 14, 4), 7
    k.cajas([[a, b, 0] for a in X for b in Y], (.8, .8, n * 6), "metal_sucio")
    for f in range(1, n + 1):
        k.caja(-6.5, -14.5, f * 6 - .3, 18.5, 14.5, f * 6, "panel_oscuro", base=True)
        if o.lod == 0:
            k.cajas([[o.d.uniform(-5, 16), o.d.uniform(-12, 12), f * 6] for _ in range(6)], [(o.d.uniform(2, 5), o.d.uniform(2, 5), o.d.uniform(1.5, 4.5)) for _ in range(6)], "chapa")
        k.cajas([[o.d.uniform(-6, 18), s * 14.4, f * 6 - 1] for s in (-1, 1) for _ in range(2)], (1.6, .3, .3), "neon_ambar")
    o.meta.update(base=(W, D), alto=130)


def refrigeracion(o):
    """Torres hiperbólicas con corona incandescente."""
    r = o.r
    W, D = 112, 72
    H = r.uniform(80, 125)
    for s in (-1, 1):
        h = H * r.uniform(.9, 1.05)
        z = np.linspace(0, 1, 16 if o.lod == 0 else 7)
        R = 24 * np.sqrt(.36 + ((z - .74) / .92) ** 2)
        x = s * 27
        o.k.revolucion([(a, 4 + b * h) for a, b in zip(R, z)], "hormigon_osc", 40 if o.lod == 0 else 16, (x, 0, 0))
        o.k.revolucion([(a - .8, 4 + b * h) for a, b in zip(R[::-1], z[::-1])], "hormigon_osc", 40 if o.lod == 0 else 16, (x, 0, 0))
        o.k.revolucion([(R[-1] * .93, 4 + h * .93), (.05, 4 + h * .9)], "neon_naranja", 24, (x, 0, 0))
        t, q = np.linspace(0, 1, 22), np.arange(28) / 28 * 2 * math.pi          # penacho de vapor
        w = R[-1] * (.86 + 1.5 * t ** .8 + .14 * np.sin(t * 17 + s))
        cx, cy = x + 26 * t ** 1.4 * s + 5 * np.sin(t * 9 + s), 7 * np.sin(t * 7) * t
        o.k.loft([np.column_stack([a + np.cos(q) * b, c + np.sin(q) * b, q * 0 + z0]) for a, b, c, z0 in zip(cx, w, cy, 4 + h * .97 + t * 175)], "humo", suave=True, uv="01")
        for q in (.45, .72, 1.0):
            rr = np.interp(q, z, R)
            o.k.toro((x, 0, 4 + q * h), rr + .3, .45, "neon_naranja" if q == 1 else "baliza", 40, 4)
        a = np.arange(24) / 24 * 2 * math.pi
        o.k.vigas(np.column_stack([x + np.cos(a) * R[0] * 1.04, np.sin(a) * R[0] * 1.04, a * 0]), np.column_stack([x + np.cos(a + .13) * R[0], np.sin(a + .13) * R[0], a * 0 + 4.4]), .8, .8, np.column_stack([np.cos(a), np.sin(a), a * 0]), "hormigon")
    P = rect(26, 60)
    torre(o, P, 0, 26, "vidrio_naranja", marco="panel_medio", vano=5, piso=5, tapa="panel_oscuro")
    azotea(o, P, 26, 1.8, mastil=30)
    _tuberia(o, -W / 2, -D * .46, W / 2, -D * .46, 9, 6)
    o.meta.update(base=(W, D), alto=H + 6)


def silos(o):
    """Terminal de graneles: silos, cinta elevada y grúa pórtico."""
    r = o.r
    W, D = 88, 64
    nx = 5
    q = 7.4
    h = r.uniform(34, 58)
    for i in range(nx):
        for j in range(2):
            _tanque(o, -W * .30 + i * 2.06 * q, -D * .26 + j * 2.06 * q, q, h, "neon_turquesa" if j == 0 else None)
    P = rect(nx * 2.06 * q, 8, -W * .30 + 2 * 2.06 * q, -D * .26 + q)
    torre(o, P, h + 1, h + 11, "vidrio_naranja", marco="chapa", vano=4, piso=5, tapa="chapa")
    celosia(o, (W * .40, D * .40, 2), (-W * .30, -D * .15, h + 6), 3.5, g=.3)
    x0, x1 = -W * .42, W * .42
    y0, y1, z = D * .10, D * .44, 36
    for x in (x0 * .6, x1 * .6):
        for y in (y0, y1):
            celosia(o, (x, y, 0), (x, y, z), 2.2, "chapa_roja", g=.35)
        celosia(o, (x, y0 - 18, z), (x, y1 + 12, z), 3, "chapa_roja", g=.35)
    celosia(o, (x0 * .6, y1, z), (x1 * .6, y1, z), 2.6, "chapa_roja", g=.35)
    o.k.cajas([[x, y, z + 2] for x in (x0 * .6, x1 * .6) for y in (y0 - 18, y1 + 12)], .9, "baliza")
    n = 46 if o.lod == 0 else 16
    pos, tam = {}, None
    for _ in range(n):          # contenedores apilados
        m = o.d.choice(["chapa", "chapa_roja", "panel_medio", "panel_claro"])
        pos.setdefault(m, []).append((round(o.d.uniform(-.44, .44) * W / 13) * 13, y0 + 3 + round(o.d.uniform(0, 1) * 6) * 2.8, o.d.randint(0, 4) * 2.7))
    for m, p in pos.items():
        o.k.cajas(p, (12.2, 2.45, 2.6), m)
    o.meta.update(base=(W, D), alto=h + 12)


def central(o):
    """Bloque de proceso: volumen macizo erizado de maquinaria y luz."""
    r = o.r
    W, D = 84, 70
    H = r.uniform(70, 150)
    P = chaflan(W * .8, D * .8, 8)
    torre(o, P, 0, H * .6, "vidrio_oscuro", marco="panel_medio", vano=5, piso=5, mont=(1.0, 1.2, 1), forj=(1.4, .8, 1))
    Q = P * .72
    torre(o, Q, H * .6, H, "vidrio_naranja", marco="panel_oscuro", vano=5, piso=5, mont=(.8, 1.0, 1), forj=(1.2, .8, 1))
    salientes(o, P, 0, H * .6, 120, ("panel_medio", "chapa", "metal_sucio"), 5, 5, (1.5, 7), (4, 4))
    salientes(o, Q, H * .6, H, 50, ("panel_medio", "chapa"), 5, 5, (1.5, 5), (3, 4))
    for i in range(0, 8, 2):
        c = (P[i] + P[(i + 1) % 8]) / 2 * 1.08
        o.k.tubo([(c[0], c[1], 0), (c[0], c[1], H * .66), (c[0] * .6, c[1] * .6, H * .72)], 2.0, "metal_sucio", 10)
    banda(o, P, H * .6 - 1, 1.2, 1.4, "neon_naranja")
    esquinas(o, Q, H * .6, H, .8, .8, "dinamico_naranja")
    azotea(o, Q, H, 2.4, mastil=40)
    for s in (-1, 1):
        _chimenea(o, s * W * .3, D * .36, H * 1.35, 3.2)
    if o.lod < 2:
        plataforma(o, W * .46, 0, H * .45, 26, 18, 0, "neon_naranja", grua=True)
    o.meta.update(base=(W, D), alto=H * 1.35)


ARQUETIPOS = {"fabrica": (fabrica, 3), "refineria": (refineria, 3), "refrigeracion": (refrigeracion, 1), "silos": (silos, 2), "central": (central, 3)}
