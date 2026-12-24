"""Vehículos voladores, camiones, dirigibles, drones y barcos (miran a +Y)."""
import math

import numpy as np

from ..nucleo.malla import Kit, con_z, rect, regular


def casco(k, secs, mat, tapas=None):
    """Carrocería por secciones octogonales: (y, semiancho, z0, z1, bisel)."""
    A = []
    for y, w, z0, z1, b in secs:
        c = min(b, w * .9, (z1 - z0) * .49)
        A.append(np.array([[-w + c, y, z0], [w - c, y, z0], [w, y, z0 + c], [w, y, z1 - c], [w - c, y, z1], [-w + c, y, z1], [-w, y, z1 - c], [-w, y, z0 + c]]))
    k.loft(A[::-1], mat)
    f = [[0, 1, 2, 3], [0, 3, 4, 7], [4, 5, 6, 7]]
    for a, r in ((A[0], 1), (A[-1], -1)):
        g = np.array([q[::r] for q in f])
        k.crudo(a, g, a[g][..., [0, 2]], tapas or mat)


def _tobera(k, x, y, z, r, L, luz):
    s = np.array([[r * .8, 0], [r, .25], [r, .8], [r * .75, 1]])
    a = np.arange(10) / 10 * 2 * math.pi
    an = [np.column_stack([x + np.cos(a) * q, np.full(10, y - L / 2 + t * L), z + np.sin(a) * q]) for q, t in s]
    k.loft(an[::-1], "panel_oscuro", suave=True)
    p = np.column_stack([x + np.cos(a) * r * .72, np.full(10, y - L / 2 + .02), z + np.sin(a) * r * .72])
    f = np.array([[0, i, i + 1, i + 2] for i in range(1, 8, 2)])
    k.crudo(p, f, np.zeros((4, 4, 2)), luz)


def spinner(pint="carroceria", extra=None, luz="neon_cian"):
    k = Kit()
    casco(k, [(-2.7, .80, .35, .85, .12), (-2.4, 1.02, .22, 1.02, .2), (-.6, 1.10, .15, .98, .22), (1.0, 1.02, .15, .80, .22), (2.3, .72, .20, .58, .15), (2.8, .40, .26, .46, .08)], pint)
    casco(k, [(-1.7, .55, .85, 1.02, .08), (-.9, .72, .85, 1.42, .28), (.2, .72, .80, 1.38, .30), (1.35, .50, .70, .80, .05)], "cristal")
    for s in (-1, 1):
        casco(k, [(-2.5, .30, .10, .62, .12), (-1.0, .38, .05, .70, .15), (.1, .20, .15, .50, .08)], "panel_medio")
        _tobera(k, s * 1.28, -1.9, .42, .36, 1.6, luz)
        _tobera(k, s * 1.14, 1.55, .30, .24, .9, luz)
        k.cajas([[s * .52, 2.52, .30]], (.42, .26, .12), "neon_blanco", base=True)
        k.cajas([[s * .52, -2.72, .58]], (.46, .06, .12), "neon_rojo", base=True)
        k.cuad((s * 1.0, -2.6, 1.0), (s * 1.45, -2.9, 1.5), (s * 1.45, -2.35, 1.5), (s * 1.0, -1.7, 1.0), pint)
        k.cuad((s * 1.0, -1.7, .99), (s * 1.45, -2.35, 1.49), (s * 1.45, -2.9, 1.49), (s * 1.0, -2.6, .99), pint)
    k.cajas([[0, -.4, .10]], (1.0, 2.8, .05), luz, base=True)
    if extra == "taxi":
        k.cajas([[0, -.5, 1.42]], (1.0, .3, .26), "neon_ambar", base=True)
    elif extra == "policia":
        k.cajas([[-.35, -.4, 1.42]], (.55, .25, .16), "neon_rojo", base=True)
        k.cajas([[.35, -.4, 1.42]], (.55, .25, .16), "neon_azul", base=True)
    return k


def furgon(idx=3):
    k = Kit()
    casco(k, [(-3.8, 1.30, .3, 3.0, .2), (1.4, 1.30, .3, 3.0, .2), (1.7, 1.25, .3, 2.7, .2), (3.0, 1.15, .3, 1.7, .25), (3.6, 1.0, .35, 1.0, .2)], "carroceria_clara")
    k.cuad((-1.05, 1.82, 2.55), (-.98, 3.02, 1.72), (.98, 3.02, 1.72), (1.05, 1.82, 2.55), "cristal")
    for s in (-1, 1):
        x = s * 1.33
        a, b = (x, -3.4), (x, .9)
        if s < 0:
            a, b = b, a
        k.cuad((*a, 1.0), (*b, 1.0), (*b, 2.6), (*a, 2.6), "letrero_h", [[[idx, 0], [idx + 1, 0], [idx + 1, 1], [idx, 1]]])
        for y in (-2.8, 2.0):
            _tobera(k, s * 1.55, y, .45, .42, 1.5, "neon_cian")
        k.cajas([[s * .75, 3.5, .62]], (.4, .2, .16), "neon_blanco", base=True)
        k.cajas([[s * 1.0, -3.84, .9]], (.3, .06, .7), "neon_rojo", base=True)
    return k


def autobus():
    k = Kit()
    casco(k, [(-8, 1.3, .6, 3.0, .3), (-7.4, 1.55, .3, 3.4, .4), (6.4, 1.55, .3, 3.4, .4), (7.6, 1.35, .4, 2.6, .4), (8.2, 1.0, .6, 1.6, .3)], "carroceria_clara")
    for s in (-1, 1):
        x = s * 1.58
        a, b = (x, -6.8), (x, 6.2)
        if s < 0:
            a, b = b, a
        k.cuad((*a, 1.6), (*b, 1.6), (*b, 2.7), (*a, 2.7), "tienda", [[[1, .5], [2, .5], [2, .9], [1, .9]]])
        k.vigas([[x, -7, 1.2]], [[x, 6.4, 1.2]], .16, .06, (s, 0, 0), "neon_turquesa")
        for y in (-6, 0, 5.4):
            _tobera(k, s * 1.8, y, .6, .5, 1.8, "neon_cian")
        k.cajas([[s * .7, 8.12, .9]], (.5, .2, .2), "neon_blanco", base=True)
        k.cajas([[s * .9, -8.02, 1.2]], (.4, .06, .8), "neon_rojo", base=True)
    k.cajas([[0, 7.5, 2.75]], (1.9, .5, .45), "neon_ambar", base=True)
    return k


def carguero():
    k = Kit()
    casco(k, [(-19, 3.4, 0, 5, .8), (-14, 4.2, -.4, 5.4, 1), (-13.5, 3.0, -.2, 1.8, .5), (11, 3.0, -.2, 1.8, .5), (11.5, 3.6, -.3, 4.6, .9), (16, 3.0, 0, 3.8, .9), (19.5, 1.2, .8, 2.2, .4)], "panel_medio")
    k.cuad((-2.6, 14.2, 4.35), (-2.2, 16.3, 3.6), (2.2, 16.3, 3.6), (2.6, 14.2, 4.35), "cristal")
    cs = ["chapa_roja", "chapa", "panel_claro", "carroceria"]
    for i in range(4):
        for j in (-1, 1):
            for z in (0, 1):
                k.cajas([[j * 1.5, -10 + i * 6.3, 1.8 + z * 2.5]], (2.8, 6, 2.4), cs[(i * 2 + (j > 0) + z * 3) % 4])
    for s in (-1, 1):
        for y in (-16, 12.5):
            _tobera(k, s * 5.2, y, 1.6, 1.7, 6, "neon_naranja" if y < 0 else "neon_cian")
            k.cajas([[s * 3.9, y, 1.3]], (1.6, 2, .6), "panel_oscuro")
        k.cajas([[s * 1.0, 19.1, 1.2]], (.7, .4, .4), "neon_blanco", base=True)
        k.vigas([[s * 3.02, -13, .6]], [[s * 3.02, 11, .6]], .25, .1, (s, 0, 0), "neon_ambar")
    k.cajas([[0, -17, 5.3]], .7, "baliza")
    return k


def dirigible():
    """Aeronave publicitaria de 96 m con pantallas a ambos costados."""
    k = Kit()
    t = np.linspace(0, 1, 17)
    r = 11.5 * np.sqrt(np.clip(1 - np.abs(2 * t - 1) ** 2.6, .0005, 1))
    a = np.arange(16) / 16 * 2 * math.pi
    an = [np.column_stack([np.cos(a) * q * 1.12, np.full(16, -48 + 96 * p), np.sin(a) * q]) for q, p in zip(r, t)]
    k.loft(an[::-1], "panel_medio", suave=True)
    for i in range(2, 15, 3):
        k.toro((0, -48 + 96 * t[i], 0), r[i] * 1.06, .3, "panel_claro", 24, 4, eje="y")
    for s in (-1, 1):
        x = s * 13.4
        p, q = (x, -21), (x, 21)
        if s < 0:
            p, q = q, p
        k.caja(min(x, x - s * 3), -22, -10.7, max(x - s * .1, x - s * 3), 22, 11, "negro", base=True)
        k.cuad((*p, -10.2), (*q, -10.2), (*q, 10.6), (*p, 10.6), "pantalla")
        k.vigas([[x, -22, -10.9], [x, -22, 11]], [[x, 22, -10.9], [x, 22, 11]], .5, .5, (s, 0, 0), "neon_cian")
        _tobera(k, s * 9, -30, -9, 2.4, 9, "neon_cian")
        _tobera(k, s * 9, 26, -9, 2.0, 7, "neon_cian")
        k.cuad((s * 5, -45, 0), (s * 17, -50, 0), (s * 17, -42, 0), (s * 8, -32, 0), "panel_claro")
        k.cuad((s * 8, -32, -.1), (s * 17, -42, -.1), (s * 17, -50, -.1), (s * 5, -45, -.1), "panel_claro")
    for z in (1, -1):
        k.cuad((0, -45, z * 5), (0, -50, z * 17), (0, -42, z * 17), (0, -32, z * 8), "panel_claro")
        k.cuad((.1, -32, z * 8), (.1, -42, z * 17), (.1, -50, z * 17), (.1, -45, z * 5), "panel_claro")
        k.cajas([[0, -47, z * 17]], .9, "baliza")
    casco(k, [(-8, 1.6, -14.5, -11, .6), (-6, 2.4, -15.2, -11, .8), (8, 2.4, -15.2, -11, .8), (12, 1.2, -14, -11.4, .5)], "carroceria_clara")
    k.vigas([[-2.45, -6, -13], [2.45, -6, -13]], [[-2.45, 8, -13], [2.45, 8, -13]], .9, .06, [[-1, 0, 0], [1, 0, 0]], "neon_ambar")
    return k


def tren():
    """Convoy colgante de monorraíl, 62 m."""
    k = Kit()
    for i in range(4):
        y = -23.5 + i * 15.6
        p, q = (y - 7.4, y + 7.4)
        a, b = (.7 if i == 0 else 1), (.45 if i == 3 else 1)
        casco(k, [(p, 1.55 * a, -4.6, -1.3, .5), (p + 1, 1.7, -4.8, -1.1, .6), (q - 1.8, 1.7, -4.8, -1.1, .6), (q, 1.7 * b, -4.6, -1.1 - (1 - b) * 2, .6)], "carroceria_clara")
        k.cajas([[0, y - 4, -1.2], [0, y + 4, -1.2]], (1.2, 2.4, 1.2), "panel_oscuro")
        for s in (-1, 1):
            u, v = (s * 1.73, p + 1.2), (s * 1.73, q - 2)
            if s < 0:
                u, v = v, u
            k.cuad((*u, -3.3), (*v, -3.3), (*v, -2.0), (*u, -2.0), "tienda", [[[5, .45], [6, .45], [6, .95], [5, .95]]])
            k.vigas([[s * 1.72, p + 1, -3.8]], [[s * 1.72, q - 1.8, -3.8]], .18, .05, (s, 0, 0), "neon_cian")
    k.cajas([[-.7, 30.7, -4.0], [.7, 30.7, -4.0]], (.5, .3, .25), "neon_blanco", base=True)
    k.cajas([[0, -31.0, -3.9]], (1.8, .1, .25), "neon_rojo", base=True)
    return k


def dron(tipo=0):
    k = Kit()
    if tipo == 0:
        casco(k, [(-.5, .18, -.1, .1, .05), (0, .32, -.14, .16, .08), (.6, .14, -.06, .08, .04)], "panel_medio")
        for x in (-1, 1):
            for y in (-1, 1):
                k.vigas([[0, 0, .02]], [[x * .8, y * .8, .1]], .07, .07, (0, 0, 1), "negro")
                k.toro((x * .8, y * .8, .14), .42, .035, "panel_claro", 12, 4)
                k.cajas([[x * .8, y * .8, .02]], .09, "neon_rojo" if y < 0 else "neon_turquesa", base=True)
        k.cajas([[0, .5, -.16]], .16, "neon_blanco", base=True)
    else:           # dron de reparto con caja
        k.cajas([[0, 0, 0]], (.9, 1.3, .3), "panel_claro", base=True)
        k.cajas([[0, 0, -.8]], (.75, .9, .75), "chapa_roja", base=True)
        for a in range(6):
            t = a * math.pi / 3
            c, s = math.cos(t), math.sin(t)
            k.vigas([[0, 0, .2]], [[c * 1.3, s * 1.3, .3]], .09, .09, (0, 0, 1), "negro")
            k.toro((c * 1.3, s * 1.3, .36), .5, .04, "panel_medio", 12, 4)
        k.toro((0, 0, .1), .72, .06, "neon_ambar", 16, 4)
    return k


def barco(tipo=0):
    """Embarcaciones: flotación en z=0."""
    k = Kit()
    if tipo == 0:       # ferri
        casco(k, [(-15, 3.4, -.8, 2.0, .3), (6, 3.8, -.8, 2.1, .3), (12, 2.4, -.4, 2.5, .3), (16, .3, .8, 2.9, .1)], "carroceria_clara")
        for z, a, b in ((2.1, -13, 5), (5.0, -11, 1)):
            for s in (-1, 1):
                p, q = (s * 3.0, a), (s * 3.0, b)
                if s < 0:
                    p, q = q, p
                k.cuad((*p, z), (*q, z), (*q, z + 2.6), (*p, z + 2.6), "tienda", [[[1, .1], [2, .1], [2, .95], [1, .95]]])
            k.caja(-3.4, a - .4, z + 2.6, 3.4, b + .6, z + 2.9, "panel_claro", base=True)
            k.cuad((3, b, z), (-3, b, z), (-3, b, z + 2.6), (3, b, z + 2.6), "cristal")
            k.vigas([[-3.45, a, z + 2.75], [3.45, a, z + 2.75]], [[-3.45, b, z + 2.75], [3.45, b, z + 2.75]], .22, .1, [[-1, 0, 0], [1, 0, 0]], "neon_cian")
        k.cajas([[0, -4, 7.9]], (.3, .3, 4), "metal_sucio")
        k.cajas([[0, -4, 11.9]], .5, "baliza")
    elif tipo == 1:     # sampán con farolillos
        casco(k, [(-5, .7, .2, 1.0, .1), (-2, 1.2, -.3, .8, .2), (2, 1.2, -.3, .8, .2), (5.2, .4, .4, 1.3, .1)], "chapa")
        s = np.linspace(-1, 1, 6)
        k.loft([np.array([[q * 1.15, y, .8 + 1.5 * (1 - q * q)] for q in s]) for y in (1.8, -2.4)], "chapa_roja", cerrado=False)
        for y in (-3.4, 0, 2.8):
            k.esfera((0, y, 2.6), .28, "neon_naranja", 8, achat=1.3)
    else:               # barcaza
        casco(k, [(-24, 4.6, -1, 2, .3), (18, 4.8, -1, 2, .3), (24, 3.2, .2, 2.4, .3)], "panel_oscuro")
        for i in range(5):
            for j in (-1, 0, 1):
                for z in range(1 + (i * 7 + j * 3) % 3):
                    k.cajas([[j * 2.7, -12 + i * 6.4, 2 + z * 2.6]], (2.5, 6.1, 2.5), ["chapa_roja", "chapa", "panel_claro", "panel_medio"][(i + j + z) % 4])
        k.cajas([[0, -20, 2]], (6, 5, 6.5), "panel_claro")
        k.cajas([[0, -20, 7]], (6.2, 5.2, .9), "neon_ambar", base=True)
        k.vigas([[-4.7, -23, 1.6], [4.7, -23, 1.6]], [[-4.8, 18, 1.6], [4.8, 18, 1.6]], .25, .1, [[-1, 0, 0], [1, 0, 0]], "neon_naranja")
    return k


def coleccion(nombre, piezas, raiz):
    """Biblioteca oculta: colección de prototipos ordenados por nombre."""
    import bpy
    c = bpy.data.collections.new(nombre)
    raiz.children.link(c)
    for i, (n, k) in enumerate(piezas):
        k.a_objeto(f"{nombre}_{i:02d}_{n}", c)
    return c


def bibliotecas(raiz):
    sp = [("spinner_a", spinner()), ("spinner_b", spinner(luz="neon_violeta")), ("spinner_c", spinner(luz="neon_turquesa")),
          ("taxi", spinner("chapa_roja", "taxi", "neon_ambar")), ("policia", spinner("carroceria_policia", "policia")), ("furgon", furgon())]
    return {
        "autos": coleccion("BIB_Autos", sp, raiz),
        "pesados": coleccion("BIB_Pesados", [("autobus", autobus()), ("carguero", carguero()), ("furgon", furgon(14))], raiz),
        "dirigibles": coleccion("BIB_Dirigibles", [("dirigible", dirigible())], raiz),
        "trenes": coleccion("BIB_Trenes", [("tren", tren())], raiz),
        "drones": coleccion("BIB_Drones", [("cuadri", dron(0)), ("reparto", dron(1))], raiz),
        "barcos": coleccion("BIB_Barcos", [("ferri", barco(0)), ("sampan", barco(1)), ("sampan_b", barco(1)), ("barcaza", barco(2))], raiz),
    }
