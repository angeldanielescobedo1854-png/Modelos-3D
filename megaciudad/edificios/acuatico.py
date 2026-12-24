"""Distrito acuático: edificios sobre pilotes, lotos habitados y mercados."""
import math

import numpy as np

from .. import config as C
from ..nucleo.malla import chaflan, con_z, girar, rect, regular
from .comun import (AC, BALCON, antena, azotea, banda, bandera, en_fachada, esquinas, helipuerto, pantalla, piel, planta_tecnica, salientes,
                    tiras, torre, zocalo_tiendas, NEONES)


def palafito(o):
    """Racimo de viviendas de madera y chapa sobre plataforma."""
    r = o.r
    W, D = 54, 46
    k = o.k
    luz = r.choice(["cian", "naranja", "turquesa"])
    for _ in range(9):
        w, d = r.uniform(9, 17), r.uniform(9, 17)
        x, y = r.uniform(-.5, .5) * (W - w), r.uniform(-.5, .5) * (D - d)
        z, m = 0, r.randint(2, 6)
        for i in range(m):
            P = rect(w, d, x + r.uniform(-1.5, 1.5), y + r.uniform(-1.5, 1.5))
            k.tapa(con_z(P, z), "chapa", True)
            torre(o, P, z, z + 4, "vidrio_residencial", marco=r.choice(["chapa", "hormigon_osc", "panel_medio"]), vano=3, piso=4, mont=(.8, .4, 1), forj=(.7, .9, 1), tapa="chapa")
            en_fachada(o, AC, P, z, z + 4, 3, vano=3, dz=.6)
            z += 4
        c = P.mean(0)
        q = r.uniform(1.8, 3.6)     # cubierta a dos aguas
        A = P + (P - c) * .18
        k.loft([con_z(A, z), con_z(np.column_stack([c[0] + (A[:, 0] - c[0]), c[1] + (A[:, 1] - c[1]) * .04]), z + q)], "chapa", base="chapa")
        k.vigas([(*A[0], z)], [(*A[1], z)], .3, .3, (0, -1, 0), f"neon_{luz}")
        if o.lod == 0 and o.d.random() < .6:
            bandera(o, P, o.d.randrange(4), .5, max(1, z - 8), 1.7, 6.8, idx=o.d.randrange(32))
    o.meta.update(base=(W, D), alto=26)


def torre_loto(o):
    """Torre que emerge del agua entre pétalos-plataforma."""
    r = o.r
    H = r.uniform(110, 210)
    k = o.k
    luz = r.choice(["turquesa", "cian", "magenta"])
    n = 24 if o.lod == 0 else 12
    zz = np.linspace(0, 1, 15 if o.lod == 0 else 7)
    an = [con_z(regular(n, 15 * (1 - .45 * q + .35 * q ** 4)), 6 + q * H) for q in zz]
    zocalo_tiendas(o, regular(12, 19), 0, 6, 6)
    k.tapa(con_z(regular(12, 19), 6), "panel_oscuro")
    piel(o, an, "vidrio_cian", marco="panel_claro", vano=3, piso=4, mont=(.3, .5, 1), forj=(.7, .9, 1))
    for m, (R, z, e) in enumerate(((30, 8, 8), (24, 26, 8), (18, H * .72, 6))):
        for a in range(e):
            t = a / e * 2 * math.pi + m * .3
            s = np.linspace(0, 1, 6)
            w = np.sin(s * math.pi * .86 + .3) * R * .26
            c, q = math.cos(t), math.sin(t)
            L, Q = [], []
            for si, wi in zip(s, w):
                d = 12 + si * (R - 6)
                z1 = z + si ** 2 * R * .28
                L.append((d * c + q * wi, d * q - c * wi, z1)); Q.append((d * c - q * wi, d * q + c * wi, z1))
            for i in range(5):
                k.cuad(L[i], L[i + 1], Q[i + 1], Q[i], "panel_claro")
                k.cuad(Q[i], Q[i + 1], L[i + 1], L[i], "panel_medio")
            k.tubo(L + Q[::-1], .28, f"neon_{luz}", 4)
    z = 6 + H
    k.revolucion([(15 * .9, z), (18, z + 5), (13, z + 11), (.05, z + 13)], "vidrio_cian", n, suave=False)
    k.toro((0, 0, z + 5), 18.2, .5, f"neon_{luz}", n, 4)
    antena(o, 0, 0, z + 12, 30, 2)
    o.meta.update(base=(60, 60), alto=z + 13)


def plataforma_hex(o):
    """Archipiélago de hexágonos con cúpulas, invernaderos y grúas."""
    r = o.r
    k = o.k
    luz = r.choice(["cian", "turquesa", "azul"])
    R = 13
    C_ = [(0, 0)] + [(R * 1.8 * math.cos(a), R * 1.8 * math.sin(a)) for a in np.arange(6) * math.pi / 3 + math.pi / 6]
    for i, (x, y) in enumerate(C_):
        z = r.uniform(0, 5)
        P = regular(6, R, 0, x, y)
        k.loft([con_z(P, -8), con_z(P, z)], "hormigon_osc", tapa="acera")
        banda(o, P, z - .8, .5, .3, f"neon_{luz}")
        t = r.random() if i else 0
        if t < .35:
            q = regular(6, R * .72, 0, x, y)
            h = r.uniform(18, 70) if i else r.uniform(60, 120)
            torre(o, q, z, z + h, r.choice(["vidrio_cian", "vidrio_oficina", "vidrio_residencial"]), marco="panel_medio", vano=3, mont=(.4, .6, 1))
            azotea(o, q, z + h, 1, mastil=r.choice([0, 14]))
            esquinas(o, q, z, z + h, .5, .5, f"dinamico_{luz}", 2)
        elif t < .7:
            k.esfera((x, y, z), R * .72, "vidrio_cian", 20 if o.lod == 0 else 10, mitad=True)
            k.toro((x, y, z + .3), R * .74, .4, f"neon_{luz}", 24, 4)
        else:
            helipuerto(o, x, y, z, 8.5, f"neon_{luz}")
    o.meta.update(base=(74, 70), alto=60)


def mercado(o):
    """Mercado flotante: naves abiertas, toldos y farolillos."""
    r = o.r
    W, D = 56, 40
    k, d = o.k, o.d
    for i in range(4):
        y = -D / 2 + (i + .5) * D / 4
        h = 5.5
        x = np.linspace(-W / 2, W / 2, 9)
        k.cajas(np.column_stack([np.repeat(x, 2), np.tile([y - 3.6, y + 3.6], 9), x.repeat(2) * 0]), (.3, .3, h), "metal_sucio")
        s = np.linspace(-1, 1, 7)
        A = [np.array([[xx, y + q * 4.4, h + 2.2 * (1 - q * q)] for q in s]) for xx in (-W / 2 - 1, W / 2 + 1)]
        k.loft(A[::-1], ["chapa_roja", "chapa", "panel_medio", "chapa"][i], cerrado=False)
        k.vigas([[-W / 2, y, h + 1.6]], [[W / 2, y, h + 1.6]], .3, .2, (0, 0, -1), "neon_ambar")
        if o.lod < 2:
            n = 11
            for q in range(n):      # puestos
                xx = -W / 2 + (q + .5) * W / n
                g = d.randrange(16)
                for sg in (-1, 1):
                    yy = y + sg * 2.6
                    k.cajas([[xx, yy, 0]], (W / n * .8, 1.6, 1.1), "chapa")
                    a, b = (xx - 2, yy, 1.1), (xx + 2, yy, 1.1)
                    if sg > 0:
                        a, b = b, a
                    k.cuad(a, b, (b[0], yy, 3.0), (a[0], yy, 3.0), "tienda", [[[g, 0], [g + 1, 0], [g + 1, 1], [g, 1]]])
                if o.lod == 0 and d.random() < .7:
                    k.esfera((xx, y + d.uniform(-3, 3), 4.2), .4, "neon_" + d.choice(["naranja", "rojo", "ambar"]), 8, achat=1.2)
    P = rect(12, 12, W * .30, D * .30)
    H = 4 * round(r.uniform(28, 60) / 4)
    torre(o, P, 0, H, "vidrio_residencial", marco="hormigon_osc", vano=3, mont=(.6, .5, 1))
    azotea(o, P, H, 1.4, mastil=14)
    for c in range(4):
        bandera(o, P, c, .3, H - 22, 4.5, 18, luz="neon_" + r.choice(NEONES))
    o.meta.update(base=(W + 3, D), alto=H)


def vela(o):
    """Torre residencial con perfil de vela sobre el canal."""
    r = o.r
    H = r.uniform(130, 230)
    n = 16 if o.lod == 0 else 8
    luz = r.choice(["cian", "blanco", "turquesa"])
    an = []
    for q in np.linspace(0, 1, n):
        w, d = 42 * (1 - q ** 2.2) + 5, 20 * (1 - .5 * q)
        an.append(con_z(chaflan(w, d, 3.5, -21 + w / 2, 0), 6 + q * H))
    zocalo_tiendas(o, chaflan(46, 26, 3.5))
    o.k.tapa(con_z(chaflan(46, 26, 3.5), 6.2), "panel_oscuro")
    piel(o, an, "vidrio_oficina", marco="panel_claro", vano=3.2, piso=4, mont=(.3, .5, 1), forj=(.7, 1.2, 1), arista=f"dinamico_{luz}")
    o.k.cajas([[-21, 0, 6]], (2.5, 12, H + 18), "panel_medio")
    o.k.vigas([[-22.4, 0, 6]], [[-22.4, 0, H + 24]], 1.2, .6, (-1, 0, 0), f"neon_{luz}")
    antena(o, -21, 0, H + 24, 26, 2)
    o.meta.update(base=(48, 28), alto=H + 24)


ARQUETIPOS = {"palafito": (palafito, 4), "loto": (torre_loto, 1), "hex": (plataforma_hex, 2), "mercado": (mercado, 2), "vela": (vela, 2)}
