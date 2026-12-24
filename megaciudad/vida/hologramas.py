"""Hologramas volumétricos: medusas, carpas, dragón, planeta, anuncios y haces."""
import math
import random

import numpy as np

from ..nucleo.malla import Kit


def medusa(mat="holo_cian", semilla=1):
    """Medusa de 1 m de radio (referencia 3): campana, velo y tentáculos."""
    k = Kit()
    R = random.Random(semilla)
    t = np.linspace(0, 1, 14)
    ext = [(math.sin(q * math.pi * .56) * 1.0, math.cos(q * math.pi * .56) * .92) for q in t]
    k.revolucion(ext[::-1], mat, 28)
    k.revolucion([(r * .72, z * .74 - .02) for r, z in ext][::-1], mat, 24)
    n = 32          # borde ondulado
    a = np.arange(n) / n * 2 * math.pi
    r0, z0 = ext[-1]
    A = [np.column_stack([np.cos(a) * r0 * e, np.sin(a) * r0 * e, z0 - d + np.sin(a * 8) * .05 * e]) for e, d in ((1, 0), (.96, .14), (.86, .24))]
    k.loft(A[::-1], mat, suave=True)
    for i in range(16):     # tentáculos finos
        a0, L = i / 16 * 2 * math.pi, R.uniform(1.6, 3.4)
        f, g = R.uniform(0, 6), R.uniform(.08, .22)
        s = np.linspace(0, 1, 13)
        P = np.column_stack([np.cos(a0) * .86 * (1 - .35 * s) + np.sin(s * 7 + f) * g * s, np.sin(a0) * .86 * (1 - .35 * s) + np.cos(s * 6 + f) * g * s, z0 - .2 - s * L])
        k.tubo(P, .018 * (1 - s * .7), mat, 4)
    for i in range(6):      # brazos orales: cintas onduladas
        a0 = i / 6 * 2 * math.pi + .3
        s = np.linspace(0, 1, 15)
        L = R.uniform(1.6, 2.5)
        c = np.column_stack([np.cos(a0) * .24 * (1 + s * .5) + np.sin(s * 9 + i) * .10, np.sin(a0) * .24 * (1 + s * .5) + np.cos(s * 8 + i) * .10, .25 - s * L])
        w = .16 * np.sin(np.clip(s * 1.1 + .15, 0, 1) * math.pi)[:, None] + .015
        d = np.column_stack([np.cos(a0 + s * 5), np.sin(a0 + s * 5), s * 0])
        k.loft([np.array([p - q, p + q]) for p, q in zip(c, d * w)], mat, cerrado=False, suave=True)
    return k


def carpa(mat="holo_naranja"):
    """Carpa koi de 1 m de semieje, nadando hacia +Y."""
    k = Kit()
    s = np.linspace(0, 1, 18)
    a = np.arange(14) / 14 * 2 * math.pi
    x0 = np.sin(s * 4.2 + .4) * .16 * s
    r = .27 * np.sin(np.clip(s * .93 + .07, 0, 1) * math.pi) ** .62 * (1 - s * .35)
    A = [np.column_stack([c + np.cos(a) * q * .72, np.full(14, 1 - 2 * p), np.sin(a) * q]) for c, q, p in zip(x0, r, s)]
    k.loft(A, mat, suave=True)

    def aleta(b, puntas, n=6):
        for i in range(n):
            u, v = i / n, (i + 1) / n
            p = [np.array(b[0]) + (np.array(b[1]) - b[0]) * q for q in (u, v)]
            f = [np.array(puntas[0]) + (np.array(puntas[1]) - puntas[0]) * q + np.array([0, -.10 * math.sin(q * math.pi * 3), 0]) for q in (u, v)]
            k.cuad(p[0], p[1], f[1], f[0], mat)

    xc = x0[-1]
    aleta(((xc, -.94, -.03), (xc, -.94, .05)), ((xc - .22, -1.62, -.52), (xc + .1, -1.70, .56)), 10)
    aleta(((.02, .35, .24), (-.08, -.40, .20)), ((-.02, .05, .52), (-.12, -.62, .38)), 8)
    for q in (-1, 1):
        aleta(((q * .16, .50, -.08), (q * .15, .30, -.10)), ((q * .58, .30, -.26), (q * .42, -.06, -.22)), 6)
        aleta(((q * .10, -.25, -.12), (q * .08, -.42, -.10)), ((q * .32, -.42, -.28), (q * .22, -.64, -.22)), 5)
        k.tubo([(q * .07, .97, -.05), (q * .16, 1.08, -.12), (q * .22, 1.10, -.22)], .010, mat, 4)
        k.esfera((q * .125, .80, .05), .035, "neon_blanco", 8)
    return k


def dragon(puntos, mat="holo_turquesa", r=7.0):
    """Dragón serpenteante a lo largo de una trayectoria (cabeza al final)."""
    k = Kit()
    P = np.asarray(puntos, float)
    n = len(P)
    s = np.linspace(0, 1, n)
    rad = r * (.10 + .90 * np.sin(np.clip(s * .80 + .02, 0, 1) * math.pi) ** .6)
    rad[-1] = r * .62
    k.tubo(P, rad, mat, 10)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    up = np.array([0, 0, 1.0])
    L = np.cross(T, up)
    L /= np.linalg.norm(L, axis=1, keepdims=True)
    U = np.cross(L, T)
    for i in range(2, n - 3, 2):            # cresta
        b0, b1 = P[i] + U[i] * rad[i] * .9, P[i + 1] + U[i + 1] * rad[i + 1] * .9
        t = P[i] + U[i] * rad[i] * 1.9 - T[i] * r * .7
        k.cuad(b0, b1, t + T[i] * .2, t, mat)
    H, t, l, u = P[-1], T[-1], L[-1], U[-1]
    for zz, w, a in ((.30, .62, 1.0), (-.34, .50, .72)):     # mandíbulas
        S = []
        for q, e in ((0, 1.25), (.5, 1.05), (1.0, .62), (1.5, .28)):
            c = H + t * r * q * a * 1.25 + u * r * (zz + (.10 * q if zz > 0 else -.22 * q))
            S.append(np.array([c + l * r * w * e, c + u * r * .30 * e, c - l * r * w * e, c - u * r * .16 * e]))
        k.loft(S, mat, tapa=mat)
    for q in (-1, 1):
        k.tubo([H + l * q * r * .4 + u * r * .6, H - t * r * 1.0 + l * q * r * .9 + u * r * 1.5, H - t * r * 2.2 + l * q * r * 1.0 + u * r * 2.1], [r * .14, r * .09, r * .02], mat, 5)
        k.tubo([H + t * r * 1.5 + l * q * r * .3, H + t * r * 1.8 + l * q * r * 1.5 - u * r * .3, H + t * r * .4 + l * q * r * 2.7 - u * r * .9, H - t * r * 1.2 + l * q * r * 3.0 - u * r * .2], [r * .05, r * .045, r * .03, r * .01], mat, 4)
        k.esfera(H + t * r * .42 + l * q * r * .62 + u * r * .50, r * .16, "neon_ambar", 8)
    for i in (int(n * .42), int(n * .70)):  # garras
        for q in (-1, 1):
            b = P[i] + L[i] * q * rad[i] * .8
            m = b + L[i] * q * r * 1.1 - U[i] * r * 1.0 - T[i] * r * .4
            k.tubo([b, m, m + T[i] * r * 1.1 - U[i] * r * .4], [r * .22, r * .14, r * .10], mat, 5)
            for g in (-1, 0, 1):
                e = m + T[i] * r * 1.1 - U[i] * r * .4
                k.tubo([e, e + T[i] * r * .55 + L[i] * g * r * .35 - U[i] * r * .15], [r * .07, r * .01], mat, 4)
    return k


def planeta(mat="holo_violeta"):
    k = Kit()
    k.esfera((0, 0, 0), 1, mat, 28)
    k.esfera((0, 0, 0), .55, mat, 16)
    for q in range(5):
        a = np.arange(49) / 48 * 2 * math.pi
        r = 1.38 + q * .11
        i = .38
        k.tubo(np.column_stack([np.cos(a) * r, np.sin(a) * r * math.cos(i), np.sin(a) * r * math.sin(i)]), .012 + .012 * (q % 2), mat, 4)
    for i in range(1, 8):
        z = math.sin(i / 8 * math.pi - math.pi / 2)
        k.toro((0, 0, z), math.sqrt(1 - z * z) * 1.002, .005, mat, 28, 4)
    return k


def anuncio(idx, w, h, luz="cian", vertical=True):
    """Anuncio flotante: lámina holográfica + emisor + haz de proyección."""
    k = Kit()
    uv = [[[idx, 0], [idx + 1, 0], [idx + 1, 1], [idx, 1]]]
    mat = "holograma" if vertical else "pantalla"
    for s in (1, -1):
        a, b = (-w / 2 * s, -.2 * s), (w / 2 * s, -.2 * s)
        k.cuad((*a, 0), (*b, 0), (*b, h), (*a, h), mat, uv)
    for x in (-w / 2 - .4, w / 2 + .4):
        k.vigas([[x, 0, -.4], [x, 0, h + .4]], [[x, 0, h * .12], [x, 0, h * .88]], .25, .25, (1, 0, 0), f"neon_{luz}", tapas=True)
    k.cajas([[0, 0, -h * .16]], (w * .5, 1.6, 1.0), "panel_oscuro", base=True)
    k.cajas([[0, 0, -h * .16 + 1.0]], (w * .44, .9, .2), f"neon_{luz}", base=True)
    if vertical:
        P0 = np.array([[-w * .22, -.4], [w * .22, -.4], [w * .22, .4], [-w * .22, .4]])
        P1 = np.array([[-w * .5, -.5], [w * .5, -.5], [w * .5, .5], [-w * .5, .5]])
        z = -h * .16 + 1.2
        k.loft([np.column_stack([P0, [z] * 4]), np.column_stack([P1, [h * .5] * 4])], "haz_cian" if luz in ("cian", "azul", "turquesa") else "haz_violeta", uv="01")
    return k


def foco(luz="cian", largo=900.0, r1=34.0):
    """Cañón de luz antiaéreo: haz volumétrico inclinado."""
    k = Kit()
    k.cilindro(0, 0, 0, 3, 2.6, "panel_oscuro", 12)
    a = np.arange(20) / 20 * 2 * math.pi
    d = np.array([.20, .10, 1.0]) / np.linalg.norm([.20, .10, 1.0])
    e = np.cross(d, [0, 1, 0]); e /= np.linalg.norm(e)
    f = np.cross(d, e)
    an = [d * L + 0 + (np.cos(a)[:, None] * e + np.sin(a)[:, None] * -f) * q + [0, 0, 3] for L, q in ((0, 2.0), (largo * .35, r1 * .4), (largo, r1))]
    k.loft(an, f"haz_{luz}", uv="01", suave=True)
    return k
