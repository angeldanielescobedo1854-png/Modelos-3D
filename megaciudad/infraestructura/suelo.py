"""Terreno, aceras, marcas viales, río, canales y paseos fluviales."""
import math

import numpy as np

from .. import config as C
from ..nucleo.malla import Kit, con_z
from ..trazado import deforma, dist_rio, distrito

S = C.RIO_SEMIANCHO


def _losa(k, x0, y0, x1, y1, z, mat, paso, filtro=0.0):
    """Losa curvada con el callejero; `filtro` recorta lo que invade el río."""
    nx, ny = max(1, int(math.ceil((x1 - x0) / paso))), max(1, int(math.ceil((y1 - y0) / paso)))
    gx, gy = np.meshgrid(np.linspace(x0, x1, nx + 1), np.linspace(y0, y1, ny + 1), indexing="ij")
    X, Y = deforma(gx, gy)
    V = np.stack([X, Y, np.full_like(X, z)], -1).reshape(-1, 3)
    i, j = np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij")
    a = (i * (ny + 1) + j).ravel()
    f = np.stack([a, a + ny + 1, a + ny + 2, a + 1], -1)
    if filtro:
        c = V[f].mean(1)
        f = f[dist_rio(c[:, 0], c[:, 1]) > filtro]
        if len(f) == 0:
            return
    uv = np.stack([gx, gy], -1).reshape(-1, 2)[f]
    k.crudo(V, f, uv, mat)


def _borde(x0, y0, x1, y1, n=4):
    """Contorno antihorario de un rectángulo, ya deformado."""
    t = np.linspace(0, 1, n + 1)[:-1]
    x = np.concatenate([x0 + (x1 - x0) * t, x1 + 0 * t, x1 + (x0 - x1) * t, x0 + 0 * t])
    y = np.concatenate([y0 + 0 * t, y0 + (y1 - y0) * t, y1 + 0 * t, y1 + (y0 - y1) * t])
    return np.stack(deforma(x, y), -1)


def terreno(tz, col):
    k, ka = Kit(), Kit()
    R = np.random.default_rng(C.SEMILLA)
    for c in tz.celdas:
        r = math.hypot(c.X, c.Y)
        nucleo = r < C.RADIO_CIUDAD
        cerca = c.rio < S + 45
        x0, y0, x1, y1 = c.manzana()
        if c.dist == "acuatico":
            if min(x1 - x0, y1 - y0) < 12:
                continue
            P = _borde(x0, y0, x1, y1)
            if dist_rio(P[:, 0], P[:, 1]).min() < S + 4:
                continue
            _losa(ka, x0, y0, x1, y1, .25, "acera", 34)
            ka.loft([con_z(P, -9), con_z(P, .25)], "hormigon_osc")
            Q = np.roll(P, -1, 0)
            e = Q - P
            n = np.stack([e[:, 1], -e[:, 0], 0 * e[:, 0]], -1)
            ka.vigas(con_z(P, -1.0), con_z(Q, -1.0), .35, .25, n, "neon_" + ["cian", "turquesa", "cian", "azul", "naranja"][R.integers(5)])
            ka.vigas(con_z(P, .8), con_z(Q, .8), .12, .12, n, "metal_sucio")
            # pasarelas en arco sobre los canales, hacia el este y el norte
            for eje in (0, 1):
                L = 2 * (c.m[1] if eje == 0 else c.m[3])
                for q in ([.25, .75] if L > 30 else [.5]):
                    if R.random() < .45:
                        continue
                    t = np.linspace(-1.5, L + 1.5, 13)
                    if eje == 0:
                        ax, ay = x1 + t, np.full(13, y0 + (y1 - y0) * q)
                    else:
                        ax, ay = np.full(13, x0 + (x1 - x0) * q), y1 + t
                    X, Y = deforma(ax, ay)
                    if dist_rio(X, Y).min() < S + 6:
                        continue
                    z = .3 + math.sqrt(L) * .62 * np.clip(1 - ((t - L / 2) / (L / 2)) ** 2, 0, 1)
                    A = np.stack([X, Y, z], -1)
                    ka.vigas(A[:-1], A[1:], 4.2, .45, (0, 0, -1), "hormigon", tapas=True)
                    T = np.array([-(A[-1] - A[0])[1], (A[-1] - A[0])[0], 0])
                    T /= np.linalg.norm(T)
                    for s in (-1, 1):
                        B = A + T * s * 2.0
                        ka.vigas(B[:-1] + [0, 0, 1.0], B[1:] + [0, 0, 1.0], .12, .12, (0, 0, 1), "metal_sucio")
                        ka.vigas(B[:-1] - [0, 0, .3], B[1:] - [0, 0, .3], .22, .15, T * s, "neon_ambar" if L > 30 else "neon_magenta")
                        ka.cajas(B, (.08, .08, 1.0), "metal_sucio")
            continue
        _losa(k, c.x0, c.y0, c.x1, c.y1, 0, "asfalto", 9 if cerca else (45 if nucleo else 130), S + 8 if cerca else 0)
        if nucleo:
            _losa(k, x0, y0, x1, y1, .22, "acera", 9 if cerca else 45, S + 14 if cerca else 0)
            if not cerca:
                P = _borde(x0, y0, x1, y1, 3)
                k.loft([con_z(P, 0), con_z(P, .22)], "hormigon")
    k.a_objeto("Terreno_Calles", col)
    ka.a_objeto("Canales_Plataformas", col)


def marcas(tz, col):
    """Líneas de carril y pasos de peatones de las avenidas del núcleo."""
    k = Kit()
    lim = 2400
    P, Q, A = [], [], []
    for eje, L in ((0, tz.av_x), (1, tz.av_y)):
        for a in L:
            if abs(a) > lim:
                continue
            s = np.arange(-lim, lim, 11.0)
            for o in (-10.5, -7, -3.5, -.25, .25, 3.5, 7, 10.5):
                cont = abs(o) < 1 or abs(o) > 10
                x = np.full_like(s, a + o)
                l = 11.0 if cont else 4.0
                p0 = (x, s) if eje == 0 else (s, x)
                p1 = (x, s + l) if eje == 0 else (s + l, x)
                P.append(np.stack(deforma(*p0), -1)); Q.append(np.stack(deforma(*p1), -1))
    P, Q = np.concatenate(P), np.concatenate(Q)
    M = (P + Q) / 2
    ok = dist_rio(M[:, 0], M[:, 1]) > S + 34
    ok &= np.array([distrito(*m) != "acuatico" for m in M])
    P, Q = P[ok], Q[ok]
    k.vigas(con_z(P, .012), con_z(Q, .012), .16, .02, (0, 0, 1), "pintura")
    p, an = [], []
    for ax in tz.av_x:
        for ay in tz.av_y:
            if abs(ax) > lim or abs(ay) > lim:
                continue
            for sx, sy, e in ((0, 1, 0), (0, -1, 0), (1, 0, 1), (-1, 0, 1)):
                for q in np.arange(-11, 11.1, 1.1):
                    x, y = (ax + q, ay + sy * 18) if e == 0 else (ax + sx * 18, ay + q)
                    X, Y = deforma(x, y)
                    if dist_rio(X, Y) > S + 34 and distrito(X, Y) != "acuatico":
                        p.append((X, Y, .012)); an.append(math.pi / 2 if e == 0 else 0)
    k.cajas(p, (4.2, .55, .015), "pintura", np.array(an))
    k.a_objeto("Marcas_Viales", col)


def agua(col):
    k = Kit()
    L = C.RADIO_PERIFERIA + 1500
    k.cuad((-L, -L, C.NIVEL_AGUA), (L, -L, C.NIVEL_AGUA), (L, L, C.NIVEL_AGUA), (-L, L, C.NIVEL_AGUA), "agua",
           [[[0, 0], [1, 0], [1, 1], [0, 1]]])
    k.a_objeto("Agua", col)


def eje_rio(x0, x1, paso=18.0, sep=0.0):
    """Polilínea paralela al río a `sep` metros (positivo = orilla norte)."""
    x = np.arange(x0, x1 + paso, paso)
    p = (C.rio_y(x + 5) - C.rio_y(x - 5)) / 10
    n = np.stack([-p, np.ones_like(p)], -1) / np.sqrt(1 + p * p)[:, None]
    return np.stack([x, C.rio_y(x)], -1) + n * sep


def paseos(col):
    """Muelles escalonados con iluminación a ras de agua en ambas orillas."""
    k = Kit()
    L = C.RADIO_PERIFERIA - 200
    perfil = [(-2, -9), (0, -1.6), (7, -1.6), (7.2, .9), (36, .9), (38, -1.5)]
    for s in (1, -1):
        A = eje_rio(-L, L, 24.0, 0)
        B = eje_rio(-L, L, 24.0, s)
        n = B - A
        # la orilla sur se abre donde desembocan los canales
        ok = np.array([s > 0 or distrito(*(p + q * (S + 70))) != "acuatico" for p, q in zip(A, n)])
        i0 = 0
        while i0 < len(A):
            if not ok[i0]:
                i0 += 1
                continue
            i1 = i0
            while i1 < len(A) and ok[i1]:
                i1 += 1
            if i1 - i0 > 2:
                a, q = A[i0:i1], n[i0:i1]
                an = [con_z(a + q * (S + o), z) for o, z in perfil]
                G = np.stack(an, 1)
                k.loft(G if s < 0 else G[:, ::-1], "acera", cerrado=False)
                for o, z, m in ((-.3, -1.9, "neon_cian"), (7.0, .6, "neon_cian"), (9, 1.9, "metal_sucio")):
                    p = con_z(a + q * (S + o), z)
                    k.vigas(p[:-1], p[1:], .30, .22, con_z(-q[:-1], 0), m)
                p = con_z(a[::1] + q[::1] * (S + 14), .9)
                k.cajas(p, (.22, .22, 6.5), "metal_sucio")
                k.cajas(p + [0, 0, 6.5], (1.5, 1.5, .28), "neon_blanco", base=True)
            i0 = i1
    k.a_objeto("Paseo_Fluvial", col)
