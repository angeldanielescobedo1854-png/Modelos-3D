"""Distrito comercial: neón, pantallas y actividad a pie de calle."""
import math

import numpy as np

from ..nucleo.malla import chaflan, con_z, girar, rect, regular
from .comun import (AC, azotea, banda, bandera, en_fachada, esquinas, helipuerto, pantalla, piel, planta_tecnica, salientes, tiras,
                    torre, zocalo_tiendas, NEONES)


def _rotulos_calle(o, P, zmax, n):
    r = o.r
    for _ in range(n):
        c = r.randrange(len(P))
        h = r.uniform(7, 19)
        z = r.uniform(6.5, max(8, zmax - h))
        bandera(o, P, c, r.uniform(.08, .92), z, h / 4, h, luz="neon_" + r.choice(NEONES) if r.random() < .4 else None)


def bloque_neon(o):
    """Bloque comercial escalonado cubierto de pantallas y banderolas."""
    r = o.r
    W, D = r.choice([(42, 42), (52, 38)])
    H = 4 * round(r.uniform(70, 190) / 4)
    luz, luz2 = r.sample(NEONES, 2)
    vid = r.choice(["vidrio_violeta", "vidrio_oficina", "vidrio_residencial", "vidrio_cian"])
    P = rect(W, D)
    zocalo_tiendas(o, P)
    h1 = 4 * round(r.uniform(18, 40) / 4) + 6.2
    torre(o, P, 6.2, h1, r.choice(["vidrio_violeta", "vidrio_naranja", "vidrio_residencial"]), marco="panel_medio", vano=4, mont=(.6, .7, 1))
    banda(o, P, h1 - .4, 1.1, .9, f"neon_{luz}")
    azotea(o, P, h1, .6)
    Q = rect(W * .78, D * .78, r.uniform(-3, 3), r.uniform(-3, 3))
    h2 = 4 * round(H * .66 / 4) + 6.2
    torre(o, Q, h1, h2, vid, vano=3.4, mont=(.4, .6, 1))
    tiras(o, Q, h1, h2, f"dinamico_{luz}", 2)
    banda(o, Q, h2 - .4, 1.0, .9, f"neon_{luz2}")
    S = rect(W * .55, D * .55, r.uniform(-3, 3), r.uniform(-3, 3))
    torre(o, S, h2, H, vid, vano=3.4, mont=(.4, .6, 1))
    planta_tecnica(o, S, H, 5, f"neon_{luz2}")
    azotea(o, S, H + 5, 1.2, mastil=r.choice([0, 22, 34]))
    salientes(o, Q, h1, h2, 26, vano=3.4)
    salientes(o, P, 8, h1, 14)
    for c in range(4):
        if r.random() < .75:
            w = r.uniform(16, 27)
            pantalla(o, P, c, r.uniform(.35, .65), r.uniform(9, max(10, h1 - w / 2 - 2)), w, w / 2, borde=f"neon_{luz}")
        if r.random() < .55:
            w = r.uniform(12, 24)
            pantalla(o, Q, c, .5, r.uniform(h1 + 3, max(h1 + 4, h2 - w / 2 - 4)), w, w / 2, borde=f"neon_{luz2}")
    _rotulos_calle(o, P, h1 + 8, r.randint(9, 14))
    en_fachada(o, AC, P, 7, h1, 60, dz=.6)
    en_fachada(o, AC, Q, h1, h2, 50, vano=3.4, dz=.6)
    o.meta.update(base=(W, D), alto=H + 5, rotulo=(h1 + .2, W, D))


def octogonal(o):
    """Torre octogonal con coronas rosas y líneas verticales (referencia 3)."""
    r = o.r
    R = 21
    H = 4 * round(r.uniform(150, 300) / 4)
    luz = r.choice(["magenta", "magenta", "violeta", "cian"])
    P = regular(8, R, math.pi / 8)
    zocalo_tiendas(o, P * 1.12, ancho=5)
    o.k.tapa(con_z(P * 1.12, 6.2), "panel_oscuro")
    vid = r.choice(["vidrio_oscuro", "vidrio_violeta", "vidrio_oficina"])
    torre(o, P, 6.2, H, vid, vano=3.2, mont=(.5, .8, 1), forj=(.8, .6, 1))
    esquinas(o, P, 6.2, H, 1.6, 1.3, "panel_oscuro")
    for c in range(0, 8, r.choice([1, 2])):
        a, b = P[c], P[(c + 1) % 8]
        m = (a + b) / 2
        z0 = r.uniform(.1, .5) * H
        o.k.vigas([(*m, z0)], [(*m, H * r.uniform(.86, 1))], .8, .9, (*m, 0), f"dinamico_{luz}", tapas=True)
    z = H
    for i, e in enumerate((1.1, .98, .82)):
        Q = P * e
        o.k.loft([con_z(Q, z), con_z(Q, z + 7)], "panel_oscuro", tapa="panel_oscuro", base="panel_oscuro")
        banda(o, Q, z + .6, 1.5, .5, f"neon_{luz}")
        banda(o, Q, z + 5.2, .8, .5, "neon_blanco" if i == 0 else f"neon_{luz}")
        z += 7
    azotea(o, P * .75, z, 1, mastil=r.choice([26, 44]))
    salientes(o, P, 10, H, 36, vano=3.2)
    for c in r.sample(range(8), 3):
        bandera(o, P, c, .5, r.uniform(12, H * .6), 6, 24, luz=f"neon_{luz}")
    en_fachada(o, AC, P, 10, H, 60, vano=3.2, dz=.5)
    o.meta.update(base=(R * 2.2, R * 2.2), alto=z)


def pagoda(o):
    """Pabellón de aleros superpuestos con gran rótulo (referencia 3)."""
    r = o.r
    W, D = 56, 46
    zocalo_tiendas(o, rect(W, D))
    n = r.randint(5, 8)
    z, e = 6.2, 1.0
    luz = r.choice(["magenta", "naranja", "rojo"])
    for i in range(n):
        P = chaflan(W * e, D * e, 4 * e)
        h = 8 if i % 2 == 0 else 5
        torre(o, P * .92, z, z + h, "vidrio_residencial", marco="panel_oscuro", vano=2.6, piso=h / 2, mont=(.35, .5, 1), tapa=None)
        z += h
        B, M, T = P * 1.20, P * 1.04, P * .82
        o.k.loft([con_z(P * .9, z - .3), con_z(B, z + .5), con_z(B, z + .9), con_z(M, z + 1.4), con_z(T, z + 3.0)], "panel_oscuro", tapa="panel_oscuro")
        banda(o, B, z + .55, .35, .25, f"neon_{luz}" if i % 2 == 0 else "neon_ambar")
        if o.lod == 0:
            for q in B:
                o.k.esfera((*(q * .985), z - 1.0), .7, "neon_naranja", 8, achat=1.3)
        z += 2.6
        e *= .86
    azotea(o, rect(W * e, D * e), z, .8, mastil=30)
    P = rect(W, D)
    for c in (0, 1, 2, 3):
        pantalla(o, P * 1.02, c, .5, 8, 24, 12, borde=f"neon_{luz}")
    _rotulos_calle(o, P, 20, 10)
    o.meta.update(base=(W * 1.05, D * 1.05), alto=z)


def cubos(o):
    """Volúmenes apilados y desplazados con aristas luminosas."""
    r = o.r
    W = 46
    P = rect(W, W)
    zocalo_tiendas(o, P)
    z = 6.2
    H = r.uniform(80, 200)
    luz = r.choice(NEONES)
    i = 0
    while z < H:
        e = r.uniform(.62, .98)
        m = W * (1 - e) / 2
        Q = rect(W * e, W * r.uniform(.62, .98), r.uniform(-m, m), r.uniform(-m, m))
        h = 4 * r.randint(4, 9)
        torre(o, Q, z, z + h, r.choice(["vidrio_oficina", "vidrio_violeta", "vidrio_cian", "vidrio_naranja"]), marco="panel_medio",
              vano=3.6, mont=(.4, .5, 1))
        o.k.tapa(con_z(Q, z), "panel_oscuro", True)
        banda(o, Q, z, .8, .6, f"neon_{luz}")
        if r.random() < .6:
            w = r.uniform(14, 24)
            pantalla(o, Q, r.randrange(4), .5, z + 3, min(w, (h - 5) * 2), min(w / 2, h - 5), borde=f"neon_{luz}")
        salientes(o, Q, z, z + h, 9, vano=3.6)
        en_fachada(o, AC, Q, z, z + h, 14, vano=3.6, dz=.5)
        azotea(o, Q, z + h, .5, petos=True)
        z += h
        i += 1
    azotea(o, Q, z, 1.2, mastil=28)
    _rotulos_calle(o, P, 26, 10)
    o.meta.update(base=(W, W), alto=z)


def hotel(o):
    """Hotel de lámina con rótulo vertical a toda altura (referencia 2)."""
    r = o.r
    W, D = 50, 24
    H = 4 * round(r.uniform(56, 130) / 4) + 6.2
    P = rect(W, D)
    luz = r.choice(["cian", "magenta", "azul"])
    zocalo_tiendas(o, P)
    torre(o, P, 6.2, H, "vidrio_residencial", marco="hormigon_osc", vano=4.2, mont=(1.3, .7, 1), forj=(1.1, .5, 1))
    bandera(o, P, 0, .06, 10, 8, 32, idx=r.choice([13, 24, 28, 0]), luz=f"neon_{luz}")
    bandera(o, P, 2, .06, 10, 8, 32, idx=r.choice([13, 24, 28, 0]), luz=f"neon_{luz}")
    tiras(o, P, 6.2, H, f"neon_{luz}", 2, .4, .8, .02)
    en_fachada(o, AC, P, 7, H, 130, vano=4.2, dz=.7)
    azotea(o, P, H, 1.6, mastil=r.choice([0, 18]))
    _rotulos_calle(o, P, 22, 9)
    pantalla(o, P, r.choice([0, 2]), .62, H * .55, 20, 10, borde=f"neon_{luz}")
    pantalla(o, P, 1, .5, 14, 18, 9, borde=f"neon_{luz}")
    o.meta.update(base=(W, D), alto=H + 3, rotulo=(H + .5, W, D))


def galeria(o):
    """Centro comercial bajo con gran fachada LED curva."""
    r = o.r
    W, D = 58, 46
    a = np.linspace(-1, 1, 9)
    frente = [(W / 2 * q, -D / 2 - 5 * (1 - q * q)) for q in a]
    P = np.array(frente + [(W / 2, D / 2), (W / 4, D / 2), (0, D / 2), (-W / 4, D / 2), (-W / 2, D / 2)])
    H = 4 * round(r.uniform(28, 52) / 4) + 6.2
    luz = r.choice(NEONES)
    zocalo_tiendas(o, P, ancho=5)
    torre(o, P, 6.2, H, "vidrio_violeta", marco="panel_medio", vano=4, mont=(.5, .6, 1))
    # pantalla curva: segmentos contiguos de un mismo anuncio
    i = r.randrange(32)
    n = 8
    z0, h = 11, (H - 14)
    for q in range(n):
        p0, p1 = np.array(frente[q]) + (0, -1.2), np.array(frente[q + 1]) + (0, -1.2)
        o.k.cuad((*p0, z0), (*p1, z0), (*p1, z0 + h), (*p0, z0 + h), "pantalla", [[[i + q / n, 0], [i + (q + 1) / n - 1e-4, 0], [i + (q + 1) / n - 1e-4, 1], [i + q / n, 1]]])
    banda(o, P, H, 1.2, 1.4, f"neon_{luz}")
    banda(o, P, 7.4, .8, 1.6, f"neon_{luz}")
    azotea(o, rect(W, D), H, 1.6)
    helipuerto(o, W * .22, D * .1, H + 2, 8, f"neon_{luz}")
    _rotulos_calle(o, rect(W, D), H, 6)
    o.meta.update(base=(W, D + 6), alto=H + 5, rotulo=(H + .5, W, D))


ARQUETIPOS = {"neon": (bloque_neon, 4), "octogonal": (octogonal, 2), "pagoda": (pagoda, 1), "cubos": (cubos, 3), "hotel": (hotel, 2),
              "galeria": (galeria, 1)}
