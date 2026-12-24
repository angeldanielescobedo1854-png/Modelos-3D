"""Distrito financiero: supertorres de 260 a 1 200 m."""
import math

import numpy as np

from ..nucleo.malla import chaflan, con_z, girar, rect, regular
from .comun import (azotea, antena, banda, bandera, en_fachada, esquinas, helipuerto, pantalla, piel, planta_tecnica, plataforma,
                    salientes, tiras, torre, zocalo_tiendas, celosia, NEONES)


def torre_haz(o):
    """Haz de tubos de distinta altura, con aletas profundas."""
    r = o.r
    W = 72
    m = W / 3
    H = r.uniform(480, 900)
    g = [[0] * 3 for _ in range(3)]
    orden = [(1, 1), (0, 1), (2, 1), (1, 0), (1, 2), (0, 0), (2, 2), (0, 2), (2, 0)]
    for q, (i, j) in enumerate(orden):
        g[i][j] = 4 * round(H * (1 - q * r.uniform(.045, .085)) / 4)
    vid = r.choice(["vidrio_oficina", "vidrio_micro", "vidrio_oficina"])
    luz = r.choice(["cian", "blanco", "turquesa"])
    for i in range(3):
        for j in range(3):
            h = g[i][j]
            P = rect(m, m, (i - 1) * m, (j - 1) * m)
            vec = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
            for c, (a, b) in enumerate(vec):
                z0 = g[a][b] if 0 <= a < 3 and 0 <= b < 3 else 14
                if h - z0 > 4:
                    torre(o, P, z0, h, vid, caras=[c], tapa=None, vano=3, piso=4, mont=(.55, 1.0, 1), forj=(.7, .45, 1))
            o.k.tapa(con_z(P, h), "panel_oscuro")
            planta_tecnica(o, P, h, r.choice([6, 9, 12]), f"neon_{luz}" if r.random() < .6 else None)
            if h == g[1][1]:
                azotea(o, P, h + 9, 1.0, mastil=H * .13)
            else:
                azotea(o, P, h + 9, .8, petos=False)
    P = rect(W, W)
    zocalo_tiendas(o, P, 0, 14, 9)
    for z in np.arange(120, min(map(min, g)) - 30, r.choice([88, 120])):
        banda(o, P, 4 * round(z / 4), 6, 1.3, "panel_oscuro")
        banda(o, P, 4 * round(z / 4) + 6, .7, 1.6, f"neon_{luz}")
    salientes(o, P, 30, min(map(min, g)) - 10, 90, vano=3)
    if r.random() < .7:
        pantalla(o, P, r.randrange(4), .5, 60, 46, 23, borde=f"neon_{luz}")
    o.meta.update(base=(W, W), alto=H)


def torre_conica(o):
    """Aguja escalonada achaflanada con anillos de luz y linterna."""
    r = o.r
    W, H = 74, r.uniform(520, 960)
    n = r.randint(5, 8)
    vid = r.choice(["vidrio_oficina", "vidrio_cian", "vidrio_micro"])
    luz = r.choice(["cian", "turquesa", "azul", "violeta"])
    z = 0
    zocalo_tiendas(o, chaflan(W, W, 12), 0, 12, 8)
    z = 12
    hs = np.array([1.35 ** (-i) for i in range(n)])
    hs = np.maximum(24, 4 * np.round(hs / hs.sum() * (H * .86) / 4))
    e = 1.0
    for i, h in enumerate(hs):
        e2 = e * r.uniform(.90, .96)
        P, Q = chaflan(W * e, W * e, 12 * e), chaflan(W * e2, W * e2, 12 * e2)
        piel(o, [con_z(P, z), con_z(Q, z + h)], vid, vano=3.1, piso=4, mont=(.4, .9, 1), forj=(.6, .4, 1))
        for q in range(1, 8, 2):      # tira dinámica en cada chaflán
            a, b = (P[q] + P[(q + 1) % 8]) / 2, (Q[q] + Q[(q + 1) % 8]) / 2
            nrm = (a - 0) / np.linalg.norm(a)
            o.k.vigas([(*a, z)], [(*b, z + h)], 1.1, 1.4, (*nrm, 0), f"dinamico_{luz}", tapas=True)
        z += h
        planta_tecnica(o, Q, z, 7, f"neon_{luz}")
        if i % 2 == 1 and o.lod < 2:
            plataforma(o, W * e2 / 2 + 7, 0, z, 18, 12, 0, f"neon_{luz}")
        z += 7
        e = e2 * .90
    P = chaflan(W * e, W * e, 12 * e)
    o.k.loft([con_z(P, z), con_z(P * .8, z + 16), con_z(P * .15, z + 46)], "panel_medio", tapa="panel_medio")
    esquinas(o, P, z, z + 14, .8, .8, f"neon_{luz}")
    antena(o, 0, 0, z + 44, H * .14, 4)
    o.meta.update(base=(W, W), alto=z + 46, cubierta=z)


def torre_torsion(o):
    """Torre retorcida: cada tramo gira sobre el anterior."""
    r = o.r
    W, H = 66, r.uniform(380, 640)
    n = int(H / 12) if o.lod == 0 else (int(H / 30) if o.lod == 1 else 9)
    giro = math.radians(r.choice([70, 95, 130, -95]))
    base = chaflan(W, W, 15) if r.random() < .5 else regular(6, W * .56)
    luz = r.choice(["magenta", "violeta", "cian"])
    t = np.linspace(0, 1, n + 1)
    H = 12 * round(H / 12)
    an = [con_z(girar(base * (1 - .30 * q ** 1.6), giro * q), 12 + q * H) for q in t]
    zocalo_tiendas(o, base * 1.06, 0, 12, 8)
    piel(o, an, r.choice(["vidrio_oficina", "vidrio_violeta"]), vano=3.4, piso=4, mont=(.35, .6, 2), forj=(.8, 1.2, 1), arista=f"dinamico_{luz}" if len(base) == 8 else None)
    if len(base) == 6:
        for j in range(6):
            p = np.array([a[j] for a in an])
            nr = p.copy()
            nr[:, 2] = 0
            o.k.vigas(p[:-1], p[1:], 1.2, 1.2, nr[:-1], f"dinamico_{luz}")
    top = girar(base * .70, giro)
    z = 12 + H
    planta_tecnica(o, top, z, 9, f"neon_{luz}")
    helipuerto(o, 0, 0, z + 9, 13, f"neon_{luz}")
    o.meta.update(base=(W * 1.05, W * 1.05), alto=z + 10, cubierta=z + 10)


def torre_gemela(o):
    """Dos láminas unidas por puentes acristalados."""
    r = o.r
    W, D = 84, 60
    luz = r.choice(["cian", "blanco", "azul", "naranja"])
    vid = r.choice(["vidrio_oficina", "vidrio_oscuro", "vidrio_naranja", "vidrio_micro"])
    H = [4 * round(r.uniform(440, 800) / 4) for _ in range(2)]
    w = 30
    o.k.caja(-W / 2, -D / 2, 0, W / 2, D / 2, 0.4, "panel_oscuro")
    P0 = rect(W, D)
    zocalo_tiendas(o, P0, 0, 10, 8)
    torre(o, P0, 10, 34, "vidrio_oficina", vano=4)
    banda(o, P0, 33, 1.2, 1.2, f"neon_{luz}")
    for s, h in zip((-1, 1), H):
        P = rect(w, D * .86, s * (W / 2 - w / 2), 0)
        torre(o, P, 34, h, vid, vano=3, piso=4, mont=(.4, .8, 1), forj=(.6, .4, 1))
        esquinas(o, P, 34, h, .7, .7, f"dinamico_{luz}", cada=1)
        salientes(o, P, 60, h - 10, 60, vano=3)
        planta_tecnica(o, P, h, 8, f"neon_{luz}")
        azotea(o, P, h + 8, .8, mastil=r.choice([0, 40, 70]))
        o.k.cajas([[s * (W / 2 - w / 2), 0, 34 + q * (h - 34) / 5]for q in range(1, 5)], (w + 1.6, D * .86 + 1.6, 5), "panel_oscuro", base=True)
    hm = min(H)
    for z in np.arange(90, hm - 20, r.choice([64, 84])):
        z = 4 * round(z / 4)
        P = rect(W - 2 * w + .1, 14, 0, r.uniform(-10, 10))
        o.k.cajas([[0, P[0][1] + 7, z - 1.5]], (W - 2 * w, 15, 1.5), "panel_medio", base=True)
        torre(o, P, z, z + 8, "vidrio_cian", vano=3, caras=[0, 2])
        o.k.cajas([[0, P[0][1] + 7, z - 1.9]], (W - 2 * w, .8, .4), f"neon_{luz}", base=True)
    o.meta.update(base=(W, D), alto=max(H) + 12)


def torre_portal(o):
    """Bloque monumental con un gran vacío central y pantalla suspendida."""
    r = o.r
    W, D = 96, 46
    H = 4 * round(r.uniform(300, 470) / 4)
    luz = r.choice(["magenta", "cian", "violeta", "naranja"])
    vid = r.choice(["vidrio_oficina", "vidrio_violeta", "vidrio_cian"])
    z1, z2 = 4 * round(H * .34 / 4), 4 * round(H * .70 / 4)
    P = rect(W, D)
    zocalo_tiendas(o, P, 0, 12, 8)
    torre(o, P, 12, z1, vid, vano=3.2, mont=(.5, .9, 1))
    for s in (-1, 1):
        Q = rect(22, D, s * (W / 2 - 11), 0)
        torre(o, Q, z1, z2, vid, vano=3.2, mont=(.5, .9, 1), tapa=None)
        o.k.vigas([[s * (W / 2 - 22), -D / 2, z1]], [[s * (W / 2 - 22), -D / 2, z2]], 1.2, .8, (0, -1, 0), f"neon_{luz}")
        o.k.vigas([[s * (W / 2 - 22), D / 2, z1]], [[s * (W / 2 - 22), D / 2, z2]], 1.2, .8, (0, 1, 0), f"neon_{luz}")
    o.k.caja(-W / 2, -D / 2, z2 - 5, W / 2, D / 2, z2, "panel_oscuro", base=True)
    torre(o, P, z2, H, vid, vano=3.2, mont=(.5, .9, 1))
    o.k.vigas([[-W / 2 + 22, -D / 2, z2 - 5]], [[W / 2 - 22, -D / 2, z2 - 5]], 1.2, .8, (0, -1, 0), f"neon_{luz}")
    planta_tecnica(o, P, H, 8, f"neon_{luz}")
    azotea(o, P, H + 8, 1.2, mastil=60)
    salientes(o, P, 20, z1, 40)
    # cristal flotante en el vacío
    zc = (z1 + z2) / 2
    s = 13
    A = regular(4, s, .4)
    o.k.loft([con_z(A * .02, zc - s * 1.7), con_z(A, zc), con_z(A * .02, zc + s * 1.7)], f"holo_{'cian' if luz != 'magenta' else 'magenta'}")
    pantalla(o, P, 0, .5, z2 + 12, 56, 28, borde=f"neon_{luz}")
    pantalla(o, P, 2, .5, z2 + 12, 56, 28, borde=f"neon_{luz}")
    o.meta.update(base=(W, D), alto=H + 14)


def monolito(o):
    """Prisma negro casi mudo (referencia 1): pocas luces, coronación técnica."""
    r = o.r
    W, D = r.choice([(62, 62), (70, 54)])
    H = 4 * round(r.uniform(300, 520) / 4)
    P = rect(W, D)
    zocalo_tiendas(o, P, 0, 10, 8)
    torre(o, P, 10, H, "vidrio_oscuro", marco="negro", vano=3, piso=4, mont=(.5, .7, 1), forj=(.9, .5, 1))
    for z in (H * .34, H * .67):
        z = 4 * round(z / 4)
        banda(o, P, z, 7, .9, "panel_oscuro")
    salientes(o, P, 30, H - 8, 110, mats=("panel_oscuro", "negro"), vano=3)
    c = 3.2
    for i in range(4):
        a, b = P[i], P[(i + 1) % 4]
        o.k.vigas([(*a, H)], [(*b, H)], 1.0, .8, (0, 0, 1), "panel_oscuro")
        n = int(np.linalg.norm(b - a) / 5)
        q = a + (b - a) * ((np.arange(n) + .5) / n)[:, None]
        e = (b - a) / np.linalg.norm(b - a)
        o.k.cajas(con_z(q - np.array([e[1], -e[0]]) * 1.2, H), (.6, .6, 7), "metal_sucio")
        o.k.vigas([(*a, H + 7)], [(*b, H + 7)], 1.2, 1.0, (0, 0, 1), "panel_oscuro")
        o.k.cajas(con_z(q + np.array([e[1], -e[0]]) * .4, H - 6), (1.4, .3, 1.4) if abs(e[0]) > .5 else (.3, 1.4, 1.4), "neon_blanco")
    azotea(o, P, H, 2.2, mastil=r.choice([0, 55]), petos=False)
    pantalla(o, P, r.randrange(4), .55, H * .42, 13, 6.5)
    o.meta.update(base=(W, D), alto=H + 8)


def megaestructura(o):
    """Coloso de 700-1 150 m: cuatro pilonos, cuerpos de vidrio, cinturones de
    celosía, muelles de carga con grúas."""
    r = o.r
    W = 128
    H = 4 * round(r.uniform(700, 1150) / 4)
    pl = 24
    vid = r.choice(["vidrio_naranja", "vidrio_micro", "vidrio_oficina"])
    luz = r.choice(["naranja", "cian", "turquesa"])
    zocalo_tiendas(o, rect(W, W), 0, 16, 10)
    q = W / 2 - pl / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            h = 4 * round(H * r.uniform(.88, 1.0) / 4)
            P = chaflan(pl, pl, 4, sx * q, sy * q)
            o.k.loft([con_z(P, 16), con_z(P, h)], "panel_oscuro", tapa="panel_oscuro")
            torre(o, rect(pl * .55, pl + .8, sx * q, sy * q), 40, h - 24, "vidrio_oscuro", marco="negro", caras=[0, 2], tapa=None, vano=3)
            torre(o, rect(pl + .8, pl * .55, sx * q, sy * q), 40, h - 24, "vidrio_oscuro", marco="negro", caras=[1, 3], tapa=None, vano=3)
            esquinas(o, P, 20, h, .6, .5, f"dinamico_{luz}", cada=4)
            salientes(o, P, 30, h, 60, canto=(.8, 3.0))
            planta_tecnica(o, P, h, 14, f"neon_{luz}")
            antena(o, sx * q, sy * q, h + 14, r.uniform(40, 130), 5)
    # cuerpos de vidrio entre pilonos, en tramos con huecos
    z = 16
    tramo = 4 * round(r.uniform(110, 150) / 4)
    B = chaflan(W - 14, W - 14, pl + 1)
    while z < H * .90:
        z1 = min(z + tramo - 24, 4 * round(H * .9 / 4))
        if z1 - z < 24:
            break
        torre(o, B, z, z1, vid, vano=3.4, piso=4, mont=(.5, 1.0, 1), forj=(.7, .5, 1), caras=[0, 2, 4, 6])
        salientes(o, B, z, z1, 70, canto=(1, 5), maxi=(7, 7), vano=3.4)
        C = rect(W - 40, W - 40)
        torre(o, C, z1, z1 + 24, "vidrio_oscuro", marco="negro", vano=6, tapa=None)
        for s in (-1, 1):
            for eje in (0, 1):
                for zz in (z1 + 2, z1 + 21):
                    a = [-W / 2 + pl, s * (W / 2 - 9), zz]
                    b = [W / 2 - pl, s * (W / 2 - 9), zz]
                    if eje:
                        a, b = [a[1], a[0], zz], [b[1], b[0], zz]
                    celosia(o, a, b, 4.5, "metal_sucio", g=.5)
        banda(o, B, z1 - 1, 1.6, 1.6, f"neon_{luz}", caras=[0, 2, 4, 6])
        z = z1 + 24
        # muelles en voladizo
        for _ in range(r.randint(1, 3)):
            c = r.randrange(4)
            L = r.uniform(26, 52)
            s = r.uniform(-24, 24)
            a = c * math.pi / 2
            x, y = (W / 2 + L / 2 - 8), s
            zz = z + r.uniform(-10, tramo * .6)
            plataforma(o, x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), zz, L, r.uniform(12, 22), a,
                       f"neon_{r.choice(['naranja', luz, 'rojo'])}", grua=True)
    P = chaflan(W - 30, W - 30, 20)
    o.k.loft([con_z(P, z - 26), con_z(P * .8, z + 20), con_z(P * .55, z + 60)], "panel_oscuro", tapa="panel_oscuro")
    banda(o, P * .8, z + 20, 1.6, 2, f"neon_{luz}")
    azotea(o, P * .5, z + 60, 2, mastil=110)
    pantalla(o, B, 0, .5, 150, 60, 30, borde=f"neon_{luz}")
    pantalla(o, B, 4, .5, 210, 60, 30, borde=f"neon_{luz}")
    if o.lod < 2:
        for c in (2, 6):
            pantalla(o, B, c, .3, 260, 40, 20)
    o.meta.update(base=(W, W), alto=z + 60)


def lamina_cristal(o):
    """Rascacielos comercial de cristal, dos cuerpos deslizados."""
    r = o.r
    W, D = 58, 40
    H = 4 * round(r.uniform(180, 380) / 4)
    luz = r.choice(NEONES)
    vid = r.choice(["vidrio_oficina", "vidrio_cian", "vidrio_oficina", "vidrio_naranja", "vidrio_micro"])
    P, Q = rect(W * .8, D * .7, -W * .1, -D * .15), rect(W * .8, D * .7, W * .1, D * .15)
    zocalo_tiendas(o, rect(W, D), 0, 9, 7)
    o.k.caja(-W / 2, -D / 2, 9, W / 2, D / 2, 10, "panel_oscuro")
    h2 = 4 * round(H * r.uniform(.72, .93) / 4)
    for A, h in ((P, H), (Q, h2)):
        torre(o, A, 10, h, vid, vano=3, piso=4, mont=(.28, .7, 1), forj=(.5, .3, 1))
        planta_tecnica(o, A, h, 6, f"neon_{luz}" if r.random() < .5 else None)
        azotea(o, A, h + 6, 1.0, mastil=r.choice([0, 0, 35]))
        salientes(o, A, 20, h, 30, vano=3)
        if r.random() < .6:
            tiras(o, A, 14, h, f"dinamico_{luz}", 1, .8)
    if r.random() < .5:
        pantalla(o, P, 0, .5, H * r.uniform(.5, .75), 26, 13, borde=f"neon_{luz}")
    o.meta.update(base=(W, D), alto=H + 10)


ARQUETIPOS = {
    "haz": (torre_haz, 3), "conica": (torre_conica, 3), "torsion": (torre_torsion, 2), "gemela": (torre_gemela, 2),
    "portal": (torre_portal, 1), "monolito": (monolito, 2), "mega": (megaestructura, 2), "lamina": (lamina_cristal, 3),
}
