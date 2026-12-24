"""Distrito tecnológico: laboratorios, reactores y arquitectura experimental."""
import math

import numpy as np

from ..nucleo.malla import chaflan, con_z, girar, rect, regular
from .comun import (antena, azotea, banda, celosia, esquinas, helipuerto, pantalla, parabolica, piel, planta_tecnica, plataforma, salientes,
                    tiras, torre, zocalo_tiendas)


def domo(o):
    """Cúpula geodésica con anillos en órbita."""
    r = o.r
    R = 38
    k = o.k
    luz = r.choice(["cian", "azul", "turquesa"])
    n = 32 if o.lod == 0 else 16
    k.revolucion([(R * 1.12, 0), (R * 1.12, 9), (R * 1.02, 11), (R, 11)], "panel_medio", n, suave=False)
    torre(o, regular(n, R * 1.13), 1.5, 7.5, "vidrio_cian", vano=3, piso=6, mont=(.4, .4, 1), tapa=None)
    t = np.linspace(0, math.pi / 2, 10 if o.lod == 0 else 6)
    A = []
    for i, q in enumerate(t):
        a = np.arange(n) / n * 2 * math.pi + (i % 2) * math.pi / n
        A.append(np.column_stack([np.cos(a) * R * math.cos(q) + 0, np.sin(a) * R * math.cos(q), np.full(n, 11 + math.sin(q) * R * .92)]))
    k.loft(A[:-1], "vidrio_cian")
    A = np.array(A[:-1])
    if o.lod < 2:
        for i in range(len(A) - 1):
            N = A[i] - [0, 0, 11]
            k.vigas(A[i], A[i + 1], .5, .5, N, "panel_claro")
            k.vigas(A[i], np.roll(A[i + 1], 1, 0), .5, .5, N, "panel_claro")
            k.vigas(A[i], np.roll(A[i], -1, 0), .5, .5, N, "panel_claro")
    z = A[-1][0, 2]
    k.cilindro(0, 0, z - 1, z + 7, R * .2, "panel_oscuro", 16)
    antena(o, 0, 0, z + 7, 46, 3)
    for i, (q, zz) in enumerate(((1.28, 20), (1.42, 34), (1.28, 48))):
        k.toro((0, 0, zz), R * q, 1.1, "panel_claro", 48, 6)
        k.toro((0, 0, zz - .9), R * q, .5, f"neon_{luz}", 48, 4)
    for a in range(6):
        c, s = math.cos(a * math.pi / 3 + .3), math.sin(a * math.pi / 3 + .3)
        k.vigas([[c * R * 1.36, s * R * 1.36, 0]], [[c * R * 1.36, s * R * 1.36, 54]], 2.4, 1.6, (c, s, 0), "panel_medio", tapas=True)
    o.meta.update(base=(R * 2.7, R * 2.7), alto=z + 10)


def reactor(o):
    """Cuatro pilonos confinando un núcleo de plasma."""
    r = o.r
    H = r.uniform(170, 300)
    W = 72
    luz = r.choice(["cian", "violeta", "turquesa"])
    zocalo_tiendas(o, chaflan(W, W, 14), 0, 10, 8)
    P = chaflan(W, W, 14)
    torre(o, P, 10, 34, "vidrio_cian", vano=4)
    banda(o, P, 33, 1.4, 1.4, f"neon_{luz}")
    for a in range(4):
        t = a * math.pi / 2 + math.pi / 4
        c = np.array([math.cos(t), math.sin(t)])
        B = girar(rect(15, 12), t)
        an = [con_z(B * e + c * q, z) for e, q, z in ((1.2, 32, 34), (1, 30, H * .5), (.8, 24, H * .85), (.5, 15, H))]
        piel(o, an, "vidrio_oficina", marco="panel_oscuro", vano=3, mont=(.4, .7, 1))
        p = np.array([[*(c * (q - 7 * e)), z] for e, q, z in ((1.2, 32, 34), (1, 30, H * .5), (.8, 24, H * .85))])
        o.k.vigas(p[:-1], p[1:], 2.0, .8, (*-c, 0), f"dinamico_{luz}")
    zz = np.linspace(38, H * .98, 26 if o.lod == 0 else 12)
    o.k.revolucion([(3.0 + 1.6 * math.sin(i * 1.1) + 3 * math.sin(i / len(zz) * 3.14), z) for i, z in enumerate(zz)], f"neon_{luz}", 14)
    o.k.revolucion([(9.5, z) for z in (38, H * .9)], f"holo_{luz}", 24)
    for q in np.linspace(.2, .9, 6):
        z = H * q
        rr = np.interp(z, [34, H * .5, H * .85, H], [30, 27, 21, 13])
        o.k.toro((0, 0, z), rr, 1.5, "panel_claro", 32, 6)
        o.k.toro((0, 0, z), rr - 1.5, .4, f"neon_{luz}", 32, 4)
    o.k.cilindro(0, 0, H, H + 8, 13, "panel_oscuro", 16)
    antena(o, 0, 0, H + 8, 60, 4)
    o.meta.update(base=(W, W), alto=H + 8)


def datacenter(o):
    """Cubos negros con retícula de LED y torres de disipación."""
    r = o.r
    W, D = 78, 62
    H = 5 * round(r.uniform(50, 110) / 5)
    luz = r.choice(["cian", "azul", "turquesa"])
    P = rect(W, D)
    torre(o, P, 0, H, "vidrio_oscuro", marco="negro", vano=5, piso=5, mont=(1.2, 1.2, 1), forj=(1.2, 1.2, 1))
    n = 220 if o.lod == 0 else (70 if o.lod == 1 else 0)
    d = o.d
    for m, s in ((f"neon_{luz}", .5), ("neon_blanco", .2), ("neon_naranja", .06)):
        p, t = [], []
        for _ in range(int(n * s)):
            c = d.randrange(4)
            u, z = d.randint(0, int((W if c % 2 == 0 else D) / 5) - 1) * 5 + 2.5, d.randint(1, int(H / 5) - 1) * 5 + 2
            q = [(-W / 2 + u, -D / 2 - .3), (W / 2 + .3, -D / 2 + u), (-W / 2 + u, D / 2 + .3), (-W / 2 - .3, -D / 2 + u)][c]
            p.append((*q, z)); t.append((3.2, .3, .35) if c % 2 == 0 else (.3, 3.2, .35))
        if p:
            o.k.cajas(p, t, m, base=True)
    for z in (H * .33, H * .66):
        banda(o, P, 5 * round(z / 5), .8, 1.6, f"dinamico_{luz}")
    salientes(o, P, 0, H, 40, ("panel_oscuro", "panel_medio"), 5, 5, (1.4, 4), (3, 4))
    nx, ny = 6, 4
    for i in range(nx):
        for j in range(ny):
            x, y = (i - (nx - 1) / 2) * W / nx, (j - (ny - 1) / 2) * D / ny
            o.k.cilindro(x, y, H, H + 6, 4.4, "panel_medio", 14 if o.lod == 0 else 8)
            o.k.revolucion([(3.7, H + 6.1), (.05, H + 5.6)], f"neon_{luz}" if (i + j) % 3 == 0 else "negro", 12, (x, y, 0))
    pantalla(o, P, 0, .5, H * .35, 36, 18, borde=f"neon_{luz}")
    o.meta.update(base=(W, D), alto=H + 7)


def aguja(o):
    """Torre de comunicaciones con discos habitados."""
    r = o.r
    H = r.uniform(330, 560)
    luz = r.choice(["cian", "violeta", "turquesa", "azul"])
    k = o.k
    n = 28 if o.lod == 0 else 14
    zocalo_tiendas(o, regular(16, 32), 0, 8, 6)
    k.tapa(con_z(regular(16, 32), 8), "panel_oscuro")
    for a in range(3):
        t = a * 2 * math.pi / 3
        c = np.array([math.cos(t), math.sin(t)])
        an = [con_z(girar(rect(9 * e, 7 * e), t) + c * q, z) for e, q, z in ((1.3, 26, 8), (1, 12, H * .22), (.8, 6, H * .55), (.5, 3, H * .92))]
        k.loft(an, "panel_medio", tapa="panel_medio")
        p = np.array([[*(c * (q + 4.6 * e)), z] for e, q, z in ((1.3, 26, 8), (1, 12, H * .22), (.8, 6, H * .55), (.5, 3, H * .92))])
        k.vigas(p[:-1], p[1:], 1.0, .5, (*c, .15), f"dinamico_{luz}")
    k.cilindro(0, 0, 8, H * .95, 5, "panel_oscuro", 14, r1=2.4)
    for q, R in ((.30, 24), (.52, 31), (.60, 21), (.80, 15)):
        z = H * q
        k.revolucion([(5, z - R * .35), (R * .8, z - 2), (R, z)], "panel_claro", n, suave=False)
        piel(o, [con_z(regular(n, R), z), con_z(regular(n, R * .97), z + 8)], "vidrio_cian", marco="panel_claro", vano=3, piso=4, mont=(.3, .4, 1), tapa=None)
        k.revolucion([(R * 1.04, z + 8), (R * .9, z + 10), (6, z + 14)], "panel_medio", n, suave=False)
        k.toro((0, 0, z - .4), R + .3, .55, f"neon_{luz}", n, 4)
        k.toro((0, 0, z + 8.6), R + .6, .35, "neon_blanco", n, 4)
    antena(o, 0, 0, H * .92, H * .22, 5)
    o.meta.update(base=(66, 66), alto=H * .92)


def arcologia(o):
    """Pirámide escalonada habitada: ciudad dentro de la ciudad."""
    r = o.r
    W = 140
    H = r.uniform(230, 330)
    n = 9
    luz = r.choice(["naranja", "cian", "ambar"])
    vid = "vidrio_naranja" if luz != "cian" else "vidrio_micro"
    zocalo_tiendas(o, rect(W, W), 0, 12, 10)
    z = 12
    h = 4 * round(H / n / 4)
    for i in range(n):
        e0, e1 = 1 - i / n * .86, 1 - (i + .8) / n * .86
        P, Q = chaflan(W * e0, W * e0, 14 * e0), chaflan(W * e1, W * e1, 14 * e1)
        piel(o, [con_z(P, z), con_z(Q, z + h)], vid, marco="panel_oscuro", vano=4, piso=4, mont=(.7, 1.2, 1), forj=(.7, .6, 1))
        banda(o, Q, z + h - .5, 1.2, 1.4, f"neon_{luz}" if i % 2 else "panel_medio")
        for c in range(0, 8, 2):    # contrafuertes
            for s in (.25, .5, .75):
                a, b = P[c] + (P[c + 1] - P[c]) * s, Q[c] + (Q[c + 1] - Q[c]) * s
                nr = np.array([(P[c + 1] - P[c])[1], -(P[c + 1] - P[c])[0]])
                o.k.vigas([(*a, z)], [(*b, z + h)], 5 * e0, 3.4, (*nr, 0), "panel_oscuro", tapas=True)
        z += h
    planta_tecnica(o, Q, z, 10, f"neon_{luz}")
    o.k.revolucion([(3, z + 10), (3.5, z + 11), (26, z + 620)], "haz_cian" if luz == "cian" else "haz_naranja", 20, uv="01")
    antena(o, 6, 6, z + 10, 50, 4)
    for c in (0, 2, 4, 6):
        pantalla(o, chaflan(W * .87, W * .87, 12), c, .5, 12 + h * 1.2, 40, 20, borde=f"neon_{luz}")
    o.meta.update(base=(W, W), alto=z + 10)


def laboratorio(o):
    """Campus de volúmenes suspendidos, radares y puentes."""
    r = o.r
    W, D = 86, 70
    luz = r.choice(["turquesa", "cian", "azul", "violeta"])
    k = o.k
    zocalo_tiendas(o, rect(W * .5, D * .6), 0, 6, 7)
    torre(o, rect(W * .3, D * .4), 6, r.uniform(110, 190), "vidrio_oficina", vano=3, mont=(.4, .8, 1))
    h = 0
    for i in range(4):
        z = 22 + i * 25
        a = r.choice([0, math.pi / 2]) + r.uniform(-.12, .12)
        P = girar(chaflan(W * r.uniform(.7, .98), D * .42, 7), a)
        k.tapa(con_z(P, z), "panel_oscuro", True)
        torre(o, P, z, z + 12, r.choice(["vidrio_cian", "vidrio_oficina"]), marco="panel_claro", vano=3.4, piso=4, mont=(.4, .8, 1), arista="panel_claro", tapa="panel_medio")
        banda(o, P, z - .8, .9, .5, f"neon_{luz}")
        banda(o, P, z + 12, 1.4, .8, "panel_claro")
        if o.lod < 2:
            for q in range(3):
                c = girar(np.array([o.d.uniform(-.4, .4) * W * .8, o.d.uniform(-.1, .1) * D]), a)
                parabolica(o, *c, z + 12, o.d.uniform(2, 5), o.d.uniform(0, 6))
        h = z + 12
    for s in (-1, 1):
        k.cilindro(s * W * .34, D * .30, 0, 14, 9, "panel_claro", 20)
        k.esfera((s * W * .34, D * .30, 14), 9, "panel_claro", 20, mitad=True)
        k.toro((s * W * .34, D * .30, 14), 9.2, .35, f"neon_{luz}", 24, 4)
    antena(o, 0, 0, h, 90, 5)
    o.meta.update(base=(W, D), alto=h + 30)


ARQUETIPOS = {"domo": (domo, 1), "reactor": (reactor, 2), "datacenter": (datacenter, 3), "aguja": (aguja, 1), "arcologia": (arcologia, 1),
              "laboratorio": (laboratorio, 3)}
