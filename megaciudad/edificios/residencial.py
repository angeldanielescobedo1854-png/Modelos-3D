"""Distrito residencial: vivienda vertical de altísima densidad."""
import math

import numpy as np

from ..nucleo.malla import Kit, chaflan, con_z, girar, rect, regular
from .comun import (AC, BALCON, antena, azotea, banda, bandera, deposito, en_fachada, esquinas, pantalla, piel, planta_tecnica, salientes,
                    tiras, torre, zocalo_tiendas, NEONES)


def panal(o):
    """Losa de viviendas: balcones, climatizadoras y ropa tendida."""
    r = o.r
    W, D = 54, 24
    H = 3.4 * round(r.uniform(90, 210) / 3.4) + 6.2
    P = rect(W, D)
    zocalo_tiendas(o, P)
    torre(o, P, 6.2, H, "vidrio_residencial", marco="hormigon", vano=3.6, piso=3.4, mont=(.7, .5, 2), forj=(.7, .7, 1))
    n = int(W * H / 40)
    en_fachada(o, BALCON, P, 6.2, H, n * .7, vano=3.6, piso=3.4, dz=.2, caras=[0, 2])
    en_fachada(o, AC, P, 6.2, H, n * .6, vano=3.6, piso=3.4, dz=1.0, esc=(.9, 1.2))
    for s in (-1, 1):       # torres de escalera
        Q = rect(7, 8, s * (W / 2 + 2.5), 0)
        torre(o, Q, 0, H + 7, "vidrio_oscuro", marco="hormigon_osc", vano=3.5, piso=3.4, mont=(.8, .5, 1), tapa="hormigon_osc")
        o.k.vigas([[s * (W / 2 + 6), 0, 8]], [[s * (W / 2 + 6), 0, H]], .5, .4, (s, 0, 0), "neon_" + r.choice(["ambar", "cian", "naranja"]))
    if o.lod == 0:
        q = 40
        x = [(o.d.uniform(-.45, .45) * W, o.d.choice([-1, 1]) * (D / 2 + 1.3), 6.2 + 3.4 * o.d.randint(1, int(H / 3.4) - 3) + 1.4) for _ in range(q)]
        o.k.cajas(x, [(o.d.uniform(.5, 1.0), .05, o.d.uniform(.6, 1.1)) for _ in range(q)], "ropa")
    azotea(o, P, H, 2.0, mastil=r.choice([0, 14]))
    if r.random() < .5:
        pantalla(o, P, r.choice([0, 2]), .5, H * .7, 20, 10)
    o.meta.update(base=(W + 13, D + 4), alto=H + 6)


def capsulas(o):
    """Núcleos con cápsulas enchufadas de forma irregular."""
    r = o.r
    W = 34
    H = 4 * round(r.uniform(110, 260) / 4)
    zocalo_tiendas(o, rect(W, W))
    o.k.caja(-W / 2, -W / 2, 6.2, W / 2, W / 2, 7, "panel_oscuro")
    N = rect(16, 16)
    torre(o, N, 6.2, H, "vidrio_oscuro", marco="hormigon_osc", vano=4, tapa="hormigon_osc")
    m = Kit()       # cápsula mirando a -Y
    m.k = m
    m.caja(-2.2, -7.5, .15, 2.2, 0, 3.6, "panel_claro", base=True)
    m.vigas([[-1.6, -7.5, 1.9]], [[1.6, -7.5, 1.9]], 2.2, .15, (0, -1, 0), "panel_oscuro")
    m2 = Kit()
    m2.cuad((-1.3, -7.68, 1.0), (1.3, -7.68, 1.0), (1.3, -7.68, 2.8), (-1.3, -7.68, 2.8), "vidrio_residencial")
    esc = o.lod
    pos, an, es, win = [], [], [], []
    paso = 4.6 if esc < 2 else 14
    for z in np.arange(9, H - 6, 4.0 if esc < 2 else 12):
        for c in range(4):
            for q in np.arange(-W / 2 + 3, W / 2 - 2, paso):
                if o.d.random() < .74:
                    L = o.d.uniform(.75, 1.35)
                    a = c * math.pi / 2
                    x, y = q, -8.0
                    if abs(q) > 9:
                        L *= .7
                    p = (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), z + o.d.uniform(-.3, .3))
                    e = 1 if esc < 2 else 3
                    pos.append(p); an.append(a); es.append((e, L, e))
                    win.append(o.d.randrange(400))
    if pos:
        o.k.estampar(m, pos, np.array(an), np.array(es))
        # ventana de cada cápsula con su propia celda
        u = np.array(win, float)
        V, P2 = m2.V[0], np.array(pos)
        E = np.array(es)
        loc = V[None] * E[:, None]
        c, s = np.cos(an)[:, None], np.sin(an)[:, None]
        v = np.stack([loc[..., 0] * c - loc[..., 1] * s, loc[..., 0] * s + loc[..., 1] * c, loc[..., 2]], -1) + P2[:, None]
        f = np.array([[0, 1, 2, 3]])[None] + (np.arange(len(u)) * 4)[:, None, None]
        uv = np.stack([np.stack([u + .1, u * 0 + .2], -1), np.stack([u + .9, u * 0 + .2], -1), np.stack([u + .9, u * 0 + .85], -1), np.stack([u + .1, u * 0 + .85], -1)], 1)
        uv[..., 1] += (u * 7 % 50).astype(int)[:, None]
        o.k.crudo(v.reshape(-1, 3), f.reshape(-1, 4), uv, "vidrio_residencial")
    for s in (-1, 1):
        o.k.vigas([[s * 8.3, -8.3, 8]], [[s * 8.3, -8.3, H + 4]], .7, .6, (s, -1, 0), f"dinamico_{r.choice(['cian', 'turquesa', 'violeta'])}")
    planta_tecnica(o, rect(20, 20), H, 6, "neon_cian")
    azotea(o, rect(20, 20), H + 6, 1.4, mastil=26)
    o.meta.update(base=(W + 2, W + 2), alto=H + 6)


def torre_cruz(o):
    """Torre de planta en cruz al estilo de Hong Kong."""
    r = o.r
    W, b = 46, 17
    H = 3.4 * round(r.uniform(140, 330) / 3.4) + 6.2
    h = W / 2
    q = b / 2
    zocalo_tiendas(o, rect(W, W))
    o.k.caja(-h, -h, 6.2, h, h, 8, "hormigon_osc")
    luz = r.choice(["ambar", "cian", "violeta", "naranja"])
    mr = r.choice(["hormigon", "panel_medio", "hormigon_osc"])
    for a in range(4):
        B = girar(rect(b, h - q, 0, -(h + q) / 2), a * math.pi / 2)
        torre(o, B, 8, H, "vidrio_residencial", marco=mr, vano=3.4, piso=3.4, mont=(.8, .7, 1), forj=(.6, .5, 1), caras=[0, 1, 3], tapa=mr)
        en_fachada(o, AC, B, 8, H, H * .8, vano=3.4, piso=3.4, dz=.9, caras=[0, 1, 3])
        en_fachada(o, BALCON, B, 8, H, H * .35, vano=3.4, piso=3.4, dz=.2, caras=[0])
        c = girar(np.array([[-q, -h], [q, -h]]), a * math.pi / 2)
        o.k.vigas(con_z(c, 8), con_z(c, H), .7, .5, con_z(c, 0), mr)
        if a % 2 == 0:
            m = girar(np.array([[0, -h]]), a * math.pi / 2)
            o.k.vigas(con_z(m, 12), con_z(m, H + 3), .6, 1.0, con_z(m, 0), f"dinamico_{luz}")
    o.k.tapa(con_z(rect(b, b), H), mr)
    planta_tecnica(o, rect(b * 1.2, b * 1.2), H, 7, f"neon_{luz}")
    azotea(o, rect(b * 1.2, b * 1.2), H + 7, 1.6, mastil=r.choice([16, 30]))
    if o.lod < 2:
        for a in range(4):
            c = girar(np.array([0, -h + 5]), a * math.pi / 2)
            o.k.cajas([[*c, H]], (5, 5, o.d.uniform(2, 5)), "panel_oscuro")
    o.meta.update(base=(W, W), alto=H + 7)


def kowloon(o):
    """Aglomerado de torres estrechas de alturas dispares soldadas entre sí."""
    r = o.r
    W, D = 58, 42
    nx, ny = 4, 3
    w, d = W / nx, D / ny
    zocalo_tiendas(o, rect(W, D))
    base = r.uniform(50, 120)
    G = [[3.4 * round(base * r.uniform(.55, 1.45) / 3.4) + 6.2 for _ in range(ny)] for _ in range(nx)]
    for i in range(nx):
        for j in range(ny):
            H = G[i][j]
            P = rect(w, d, -W / 2 + (i + .5) * w, -D / 2 + (j + .5) * d)
            mr = r.choice(["hormigon", "hormigon_osc", "chapa", "panel_medio"])
            vec = [(i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j)]
            for c, (a, b) in enumerate(vec):
                z0 = G[a][b] if 0 <= a < nx and 0 <= b < ny else 6.2
                if H - z0 > 3:
                    torre(o, P, z0, H, "vidrio_residencial", marco=mr, vano=3.4, piso=3.4, mont=(.9, .4, 1), forj=(.8, .5, 1), caras=[c], tapa=None)
                    en_fachada(o, AC, P, z0, H, (H - z0) * .45, vano=3.4, piso=3.4, dz=.9, caras=[c])
                    en_fachada(o, BALCON, P, z0, H, (H - z0) * .28, vano=3.4, piso=3.4, dz=.2, caras=[c])
            o.k.tapa(con_z(P, H), mr)
            azotea(o, P, H, 1.6, mastil=r.choice([0, 0, 12]))
    P = rect(W, D)
    for _ in range(12):
        hh = r.uniform(6, 15)
        bandera(o, P, r.randrange(4), r.uniform(.05, .95), r.uniform(7, 34), hh / 4, hh, luz="neon_" + r.choice(NEONES) if r.random() < .4 else None)
    if o.lod == 0:      # bajantes
        for _ in range(16):
            c = o.d.choice([(-1, 0), (1, 0), (0, 1), (0, -1)])
            x = c[0] * (W / 2 + .5) if c[0] else o.d.uniform(-.48, .48) * W
            y = c[1] * (D / 2 + .5) if c[1] else o.d.uniform(-.48, .48) * D
            o.k.tubo([(x, y, 6), (x, y, base * .8)], .18, "metal_sucio", 5)
    o.meta.update(base=(W, D), alto=max(map(max, G)) + 4)


def terrazas(o):
    """Bloque escalonado con jardines colgantes."""
    r = o.r
    W, D = 50, 44
    z = 6.2
    zocalo_tiendas(o, rect(W, D))
    H = r.uniform(90, 170)
    ex, ey = 1.0, 1.0
    luz = r.choice(["turquesa", "ambar", "cian"])
    while z < H:
        h = 3.4 * r.randint(4, 7)
        P = chaflan(W * ex, D * ey, 4, (1 - ex) * W * .3, 0)
        torre(o, P, z, z + h, "vidrio_residencial", marco="panel_medio", vano=3.6, piso=3.4, mont=(.4, .6, 1), forj=(.7, 1.1, 1))
        en_fachada(o, BALCON, P, z, z + h, 26, vano=3.6, piso=3.4, dz=.2)
        en_fachada(o, AC, P, z, z + h, 20, vano=3.6, piso=3.4, dz=.9)
        z += h
        banda(o, P, z - .3, .5, 1.3, f"neon_{luz}")
        banda(o, P, z + .2, 1.1, .6, "hormigon")
        if o.lod < 2:
            n = 26 if o.lod == 0 else 8
            a = np.array([o.d.uniform(0, 6.283) for _ in range(n)])
            q = np.stack([np.clip(np.cos(a) * .8, -.47, .47) * W * ex + (1 - ex) * W * .3, np.clip(np.sin(a) * .8, -.46, .46) * D * ey], -1)
            for p in q:
                s = o.d.uniform(.8, 1.9)
                o.k.esfera((*p, z + s * .5), s, "follaje", 6, achat=.9)
        ex *= r.uniform(.80, .93)
        ey *= r.uniform(.84, .95)
    azotea(o, P * .8, z, 1.2, mastil=16)
    o.meta.update(base=(W, D), alto=z)


ARQUETIPOS = {"panal": (panal, 3), "capsulas": (capsulas, 2), "cruz": (torre_cruz, 4), "kowloon": (kowloon, 3), "terrazas": (terrazas, 2)}
