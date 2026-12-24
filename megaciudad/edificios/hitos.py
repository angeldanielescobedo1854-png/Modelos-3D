"""Piezas únicas de la ciudad."""
import math

import numpy as np

from ..nucleo.malla import Kit, chaflan, con_z, girar, rect, regular
from .comun import (Obra, antena, azotea, banda, celosia, esquinas, helipuerto, pantalla, piel, planta_tecnica, plataforma, salientes, tiras,
                    torre, zocalo_tiendas)


def aguja_nexo(lod=0, H=1180):
    """Hipertorre central: núcleo ahusado, tres aletas y anillos habitados (1 450 m con mástil)."""
    o = Obra(9001, lod)
    k = o.k
    luz = "cian"
    zocalo_tiendas(o, regular(12, 74), 0, 18, 10)
    k.tapa(con_z(regular(12, 74), 18), "panel_oscuro")
    f = lambda q: 1 - .74 * q ** .8
    niv = np.linspace(0, 1, 19)
    an = [con_z(regular(12, 44 * f(q), .13), 18 + q * H) for q in niv]
    piel(o, an, "vidrio_micro", vano=3.4, piso=4, mont=(.5, 1.1, 1), forj=(.7, .5, 1))
    for a in range(3):
        t = a * 2 * math.pi / 3 + .3
        c = np.array([math.cos(t), math.sin(t)])
        h = [1.0, .84, .68][a]
        A = [con_z(girar(rect(46 * f(q) + 4, 15 * f(q) + 2), t) + c * 50 * f(q), 18 + q * H * h) for q in niv]
        piel(o, A, "vidrio_oficina", vano=3.4, piso=4, mont=(.5, 1.0, 1), forj=(.7, .5, 1))
        p = np.array([[*(c * (73 * f(q) + 2.4)), 18 + q * H * h] for q in niv])
        k.vigas(p[:-1], p[1:], 1.4, 1.2, (*c, .1), f"dinamico_{luz}")
        for s in (-1, 1):
            n = np.array([-c[1], c[0]]) * s
            p = np.array([[*(c * 66 * f(q) + n * (7.5 * f(q) + 1.2)), 18 + q * H * h] for q in niv])
            k.vigas(p[:-1], p[1:], .30, .5, (*n, 0), "neon_blanco")
        q = 18 + H * h
        k.loft([con_z(girar(rect(18, 7), t) + c * 13, q), con_z(girar(rect(3, 2), t) + c * 6, q + 70)], "panel_medio", tapa="panel_medio")
        antena(o, *(c * 8), q + 60, 60, 3)
    for i, (q, R) in enumerate(((.16, 88), (.36, 78), (.56, 66), (.76, 50), (.92, 34))):
        z = 18 + q * H
        n = 60 if lod == 0 else 24
        k.revolucion([(R - 9, z - 5), (R, z - 2), (R + 1, z), (R + 1, z + 1)], "panel_claro", n, suave=False)
        piel(o, [con_z(regular(n, R - .5), z + 1), con_z(regular(n, R - 1.5), z + 10)], "vidrio_cian", marco="panel_claro", vano=3, piso=4.5, mont=(.3, .4, 1), tapa=None)
        k.revolucion([(R, z + 10), (R - 3, z + 12), (R - 14, z + 13)], "panel_medio", n, suave=False)
        k.toro((0, 0, z - 1.8), R + 1.2, .8, f"neon_{luz}", n, 4)
        k.toro((0, 0, z + 11), R + .4, .45, "neon_blanco", n, 4)
        for a in range(6):
            t = a * math.pi / 3 + i * .3
            c = np.array([math.cos(t), math.sin(t), 0])
            celosia(o, c * 20 * f(q) + [0, 0, z + 4], c * (R - 4) + [0, 0, z + 4], 5, g=.5)
            if i in (1, 3):
                plataforma(o, *(c[:2] * (R + 13)), z + 2, 26, 15, t, "neon_naranja", grua=a % 2 == 0)
    z = 18 + H
    k.revolucion([(11.5, z), (14, z + 10), (9, z + 24), (3, z + 60)], "vidrio_cian", 24, suave=False)
    k.toro((0, 0, z + 10), 14.6, .8, f"neon_{luz}", 32, 4)
    antena(o, 0, 0, z + 56, 210, 6)
    for a in range(3):
        t = a * 2 * math.pi / 3 + .3 + math.pi / 3
        P = girar(rect(60, 60), t)
        pantalla(o, regular(12, 74), int(a * 4 + 1), .5, 30, 34, 17, borde="neon_cian")
    return k


def catedral(lod=0):
    """Catedral gótica superviviente, rodeada de neón (referencia 2)."""
    o = Obra(9002, lod)
    k = o.k
    m, mo = "hormigon_osc", "hormigon"

    def aguja(x, y, z0, w, h1, h2):
        P = rect(w, w, x, y)
        k.loft([con_z(P, z0), con_z(P, z0 + h1)], m)
        k.loft([con_z(chaflan(w * 1.06, w * 1.06, w * .22, x, y), z0 + h1), con_z(chaflan(w * .05, w * .05, .01, x, y), z0 + h1 + h2)], m)
        for sx in (-1, 1):
            for sy in (-1, 1):
                q = w * .5
                k.loft([con_z(rect(w * .2, w * .2, x + sx * q, y + sy * q), z0 + h1 * .7), con_z(rect(w * .2, w * .2, x + sx * q, y + sy * q), z0 + h1 * 1.06), con_z(rect(.1, .1, x + sx * q, y + sy * q), z0 + h1 * 1.06 + w * .9)], mo)
        for c in range(4):
            a = c * math.pi / 2
            for zz in (.18, .45, .72):
                p = np.array([x, y]) + girar(np.array([0, -w / 2 - .06]), a)
                t = girar(np.array([w * .16, 0]), a)
                b, e = z0 + h1 * zz, h1 * .17
                k.cuad((*(p - t), b), (*(p + t), b), (*(p + t), b + e), (*(p - t), b + e), "neon_ambar" if zz < .3 else "vidrio_naranja")
        # relieve gótico: contrafuertes, impostas, tracería y florones de la flecha
        for c in range(4):
            a = c * math.pi / 2
            n, t = girar(np.array([0, -1.0]), a), girar(np.array([1.0, 0]), a)
            cara = np.array([x, y]) + n * w / 2
            for s in (-.5, -.27, .27, .5):
                p = cara + t * w * s
                k.vigas([(*p, z0)], [(*p, z0 + h1 * (1.0 if abs(s) > .3 else .93))], w * .07, w * .07, (*n, 0), mo, tapas=True)
            for zz in (.15, .41, .67, .93):
                k.vigas([(*(cara - t * w * .53), z0 + h1 * zz)], [(*(cara + t * w * .53), z0 + h1 * zz)], w * .05, w * .10, (*n, 0), mo, tapas=True)
            for zz in (.18, .45, .72):          # arco apuntado y parteluz de cada vano
                b, e = z0 + h1 * zz, h1 * .17
                q = [(*(cara + t * w * u), b + e * v) for u, v in ((-.19, 0), (-.19, .8), (0, 1.32), (.19, .8), (.19, 0))]
                k.vigas(q[:-1], q[1:], w * .035, w * .06, (*n, 0), mo, tapas=True)
                k.vigas([q[0]], [q[4]], w * .04, w * .09, (*n, 0), mo, tapas=True)
                k.vigas([(*cara, b)], [(*cara, b + e * 1.25)], w * .02, w * .05, (*n, 0), mo)
        base, punta = chaflan(w * 1.06, w * 1.06, w * .22, x, y), chaflan(w * .05, w * .05, .01, x, y)
        for i in range(8):
            f = np.linspace(.05, .94, 13)
            pp = [(*(base[i] * (1 - q) + punta[i] * q), z0 + h1 + h2 * q) for q in f]
            k.vigas(pp[:-1], pp[1:], w * .025, w * .03, (*(base[i] - [x, y]) / np.linalg.norm(base[i] - [x, y]), 0), mo)
            k.cajas(pp, [(w * .055 * (1.15 - q),) * 3 for q in f], mo)
        k.cajas([[x, y, z0 + h1 + h2 - .5]], (.35, .35, 5), "metal_sucio")
        k.cajas([[x, y, z0 + h1 + h2 + 2.6]], (2.2, .35, .4), "metal_sucio", base=True)

    W, L = 17, 62
    for s in (-1, 1):
        aguja(s * 11, -L / 2, 0, 11, 46, 44)
        k.loft([con_z(rect(8, L, s * 12.5, 4), 0), con_z(rect(8, L, s * 12.5, 4), 15), con_z(rect(4, L, s * 10.5, 4), 20)], m)
        for i in range(8):          # arbotantes, pináculos y vidrieras
            y = -L / 2 + 12 + i * 7
            k.cajas([[s * 19, y, 0]], (2.4, 1.8, 20), mo)
            k.loft([con_z(rect(2.0, 1.6, s * 19, y), 20), con_z(rect(.1, .1, s * 19, y), 30)], mo)
            k.tubo([(s * 18.5, y, 19), (s * 15, y, 24), (s * 11, y, 27), (s * 8.5, y, 28)], .6, mo, 4)
            k.cuad(*[(s * 16.56, y + q * 1.6 * s + 3.5, z) for q, z in ((-1, 3), (1, 3), (1, 12), (-1, 12))], "neon_violeta" if i % 3 == 1 else "vidrio_naranja")
            k.cuad(*[(s * 8.56, y + q * 1.5 * s + 3.5, z) for q, z in ((-1, 21), (1, 21), (1, 30), (-1, 30))], "vidrio_naranja")
    k.loft([con_z(rect(W, L, 0, 4), 0), con_z(rect(W, L, 0, 4), 32), con_z(rect(.4, L, 0, 4), 45)], m)
    k.loft([con_z(rect(12, 4, 0, -L / 2 + 2), 0), con_z(rect(12, 4, 0, -L / 2 + 2), 36), con_z(rect(.4, 4, 0, -L / 2 + 2), 46)], mo)
    y = -L / 2 - .15
    k.cuad((-3, y, 0), (3, y, 0), (3, y, 9), (-3, y, 9), "vidrio_naranja")
    for i, w in enumerate((3.2, 3.9, 4.6)):     # portada: arquivoltas apuntadas y gablete
        q = [(u * w, y - .3 * i, v) for u, v in ((-1, 0), (-1, 8 + i * .5), (-.55, 11.5 + i * .8), (0, 13.5 + i), (.55, 11.5 + i * .8), (1, 8 + i * .5), (1, 0))]
        k.vigas(q[:-1], q[1:], .55, .55 + .3 * (2 - i), (0, -1, 0), mo, tapas=True)
    k.vigas([(-5.6, y - .8, 11), (0, y - .8, 19)], [(0, y - .8, 19), (5.6, y - .8, 11)], .5, .6, (0, -1, 0), mo, tapas=True)
    k.cajas([(q * .95 - 5.7, y - .5, 33.2) for q in range(13)], (.35, .5, 3.0), mo)       # galería de los reyes
    k.vigas([(-6, y, 33), (-6, y, 36.4)], [(6, y, 33), (6, y, 36.4)], .5, .9, (0, -1, 0), mo, tapas=True)
    t = np.linspace(0, 2 * math.pi, 25)
    q = [(math.cos(v) * 4.9, y, 24 + math.sin(v) * 4.9) for v in t]
    k.vigas(q[:-1], q[1:], .7, .7, (0, -1, 0), mo)
    a = np.arange(24) / 24 * 2 * math.pi         # rosetón
    for r, c in ((4.4, "neon_violeta"), (3.0, "neon_magenta"), (1.5, "neon_ambar")):
        an = np.column_stack([np.cos(a) * r, np.full(24, y - .05 * (5 - r)), 24 + np.sin(a) * r])
        f = np.array([[0, i, i + 1, i + 2] for i in range(1, 22, 2)])
        k.crudo(an, f, np.zeros((len(f), 4, 2)), c)
    for i in range(12):
        t = i * math.pi / 6
        k.vigas([[0, y - .2, 24]], [[math.cos(t) * 4.6, y - .2, 24 + math.sin(t) * 4.6]], .22, .25, (0, -1, 0), mo)
    # escalinata
    for i in range(5):
        k.caja(-24 - i, -L / 2 - 8 - i, 0, 24 + i, L / 2 + 6 + i, 1.5 - i * .3, "acera")
    aguja(0, L * .18, 34, 7, 18, 46)
    return k


def nudo(z0, z1, R=62):
    """Intercambiador helicoidal entre dos niveles de autopista."""
    from ..infraestructura.vias import autopista
    k = Kit()
    n = 90
    a = np.linspace(0, 2 * math.pi * 1.5, n)
    for f in (0, math.pi):
        P = np.column_stack([np.cos(a + f) * R, np.sin(a + f) * R, z0 + (z1 - z0) * np.linspace(0, 1, n)])
        autopista(k, P, 10, "blanco" if f else "magenta", pilares=True, paso_pilar=9)
    o = Obra(9003, 0)
    P = regular(8, 14, .39)
    torre(o, P, 0, z1 + 60, "vidrio_cian", vano=3)
    for z in np.arange(12, z1 + 60, 12):
        banda(o, P, z, .7, 1.0, "neon_magenta")
    helipuerto(o, 0, 0, z1 + 60, 17, "neon_magenta")
    k.estampar(o.k, [[0, 0, 0]])
    return k


def panel_cenital(L=170, W=120, haz=620):
    """Megaestructura suspendida con plafón luminoso y su columna de luz (referencia 1)."""
    o = Obra(9004, 0)
    k = o.k
    P = chaflan(L, W, 18)
    k.loft([con_z(P * .94, 0), con_z(P, 6), con_z(P, 26), con_z(P * .9, 34)], "panel_oscuro", tapa="panel_oscuro")
    salientes(o, P, 6, 26, 70, canto=(1, 6), maxi=(7, 3))
    Q = rect(L * .72, W * .66)
    k.tapa(con_z(P * .94, 0), "panel_oscuro", True)
    k.tapa(con_z(Q, -.6), "plafon", True)
    for i in np.linspace(-.5, .5, 9):
        k.vigas([[i * L * .72, -W * .33, -.6]], [[i * L * .72, W * .33, -.6]], 1.2, 1.6, (0, 0, -1), "negro", tapas=True)
    for i in np.linspace(-.5, .5, 6):
        k.vigas([[-L * .36, i * W * .66, -.6]], [[L * .36, i * W * .66, -.6]], 1.2, 1.6, (0, 0, -1), "negro", tapas=True)
    banda(o, P, 14, 1.6, 1.0, "neon_cian")
    azotea(o, P * .85, 34, 2.4, mastil=60)
    for s in (-1, 1):
        for t in (-1, 1):
            k.tubo([(s * L * .43, t * W * .40, -9), (s * L * .43, t * W * .40, 4)], 9, "panel_medio", 14, suave=False)
            a = np.arange(14) / 14 * 2 * math.pi
            k.tapa(np.column_stack([s * L * .43 + np.cos(a) * 7.6, t * W * .40 + np.sin(a) * 7.6, a * 0 - 9.1]), "neon_cian", True)
    A = rect(L * .72, W * .66)
    k.loft([con_z(A * 1.55, -haz), con_z(A, -2)][::-1], "haz_turquesa", uv="01")
    return k


def muelle_mirador():
    """Proa técnica en primer plano para la cámara cinematográfica (referencia 1)."""
    o = Obra(9005, 0)
    k, d = o.k, o.d
    P = np.array([(-34, -70), (34, -70), (34, -22), (15, 32), (-15, 32), (-34, -22)], float)
    k.loft([con_z(P * .8, -16), con_z(P, -9), con_z(P, 0)], "panel_oscuro", tapa="panel_oscuro")
    ancho = lambda y: 33.5 if y < -22 else 33.5 - (y + 22) / 54 * 19

    def fin(x):
        return 31.0 if abs(x) < 14.5 else -22 + (33.5 - abs(x)) / 19 * 54
    for x in np.arange(-31.5, 32, 3.5):         # nervaduras longitudinales
        k.vigas([[x, -70, 0]], [[x, fin(x), 0]], .45, .5, (0, 0, 1), "metal_sucio", tapas=True)
    for y in np.arange(-66, 32, 9.0):
        k.vigas([[-ancho(y), y, .1]], [[ancho(y), y, .1]], .5, .5, (0, 0, 1), "panel_medio", tapas=True)
    # tiras de luz encastradas
    for x, y0, y1, w in ((-13, -26, 10, 1.5), (4.6, -33, -22, .9), (9.2, -31, -25, .6), (20, -40, -14, .8), (-24, -44, -34, .6)):
        k.vigas([[x, y0, .3]], [[x, y1, .3]], w, .5, (0, 0, 1), "tira_tecnica", tapas=True)
        for s in (-1, 1):
            k.vigas([[x + s * w, y0 - .5, .2]], [[x + s * w, y1 + .5, .2]], .6, .9, (0, 0, 1), "panel_oscuro", tapas=True)
    k.vigas([[-10, 13.5, 2.2]], [[-1, 13.5, 2.2]], .35, .35, (0, 0, 1), "neon_cian", tapas=True)
    # casetones, escotillas y conductos
    p = [(d.uniform(-32, 32), d.uniform(-46, 28), 0) for _ in range(120)]
    p = [q for q in p if abs(q[0]) < ancho(q[1]) - 4 and abs(q[0] + 13) > 6 and abs(q[0] - 6) > 6][:46]
    k.cajas(p, [(d.uniform(1.2, 6), d.uniform(1.5, 8), d.uniform(.5, 2.2)) for _ in p], "panel_oscuro")
    k.caja(-3, 14, 0, 8, 26, 2.4, "panel_oscuro")
    k.caja(-1.5, 16, 2.4, 6, 24, 3.4, "panel_medio")
    for x in (-28.5, 28.5):
        k.tubo([(x, -70, 1.1), (x, -24, 1.1)], .7, "metal_sucio", 10)
        k.tubo([(x * .94, -70, .9), (x * .94, -26, .9)], .4, "metal_sucio", 8)
    q = [(d.uniform(-32, 32), d.uniform(-46, 30), .5) for _ in range(60)]
    k.cajas([a for a in q if abs(a[0]) < ancho(a[1])][:30], .24, "baliza")
    k.cajas([(s * ancho(y), y, 0) for y in range(-68, 32, 6) for s in (-1, 1)], (.16, .16, 1.3), "metal_sucio")
    k.cajas([(s * ancho(y), y, 1.3) for y in range(-68, 32, 12) for s in (-1, 1)], .26, "neon_naranja")
    # módulos laterales, más bajos que la vista
    k.caja(-84, -38, -14, -40, 22, 9, "panel_oscuro")
    salientes(o, rect(44, 60, -62, -8), -14, 9, 90, canto=(.5, 2))
    azotea(o, rect(44, 60, -62, -8), 9, 1.2, mastil=16)
    k.vigas([[-39.7, -20, 3]], [[-39.7, 4, 3]], .8, .3, (1, 0, 0), "neon_cian", tapas=True)
    k.vigas([[-72, 22.3, 2]], [[-54, 22.3, 2]], .8, .3, (0, 1, 0), "neon_cian", tapas=True)
    k.caja(-40, -30, -8, -33, -10, -2, "panel_medio")
    k.caja(42, -60, -22, 78, -12, -5, "panel_oscuro")
    salientes(o, rect(36, 48, 60, -36), -22, -5, 60, canto=(.5, 2))
    azotea(o, rect(36, 48, 60, -36), -5, 1.0)
    k.caja(33, -50, -14, 43, -30, -8, "panel_medio")
    # naves posadas y tripulación
    from ..vida.calle import persona
    from ..vida.vehiculos import spinner
    k.estampar(spinner("carroceria_policia", "policia"), [[-21, -29, .9]], .35, 1.1)
    k.estampar(spinner(luz="neon_naranja"), [[16, -4, .9]], -.5, 1.1)
    for i, (x, y, a) in enumerate(((-4.5, 28.5, 3.1), (-3.2, 29.2, 2.7), (10.5, 27.5, 3.4), (1.5, -8, .8), (10.5, -9, 4.4))):
        k.estampar(persona(i), [[x, y, .5]], a, 1.05)
    for x in (-22, 22):
        celosia(o, (x, -34, -14), (x, -34, -366), 9, g=.9)
    celosia(o, (0, 4, -14), (0, 4, -366), 9, g=.9)
    return k


def monolito(H=352):
    """Torre negra cuya cubierta queda a la altura de los ojos: ancla la perspectiva."""
    o = Obra(9006, 0)
    P = rect(46, 46)
    zocalo_tiendas(o, P, 0, 12, 8)
    torre(o, P, 12, H, "vidrio_oscuro", vano=2.9, piso=4, mont=(.7, 1.1, 1), forj=(.8, .4, 1))
    for z in range(72, H - 20, 60):
        banda(o, P, z, 5, 1.2, "panel_oscuro")
    esquinas(o, P, 12, H, 2.6, 1.4, "panel_oscuro")
    salientes(o, P, 40, H - 8, 120, vano=2.9)
    planta_tecnica(o, P, H, 6)
    azotea(o, P, H + 6, 1.3, mastil=26)
    c = P * 1.02
    o.k.cajas([(*q, H + 6) for q in c], .7, "baliza")
    o.k.cajas([(*((c[0] * (1 - t) + c[1] * t)), H + 6.4) for t in np.linspace(.1, .9, 7)], .35, "neon_naranja")
    pantalla(o, P, 0, .62, 250, 9, 5, borde=None)
    return o.k


def torre_astilleros(H=620):
    """Torre-puerto de ventanas ámbar con espigones de atraque a varias alturas."""
    o = Obra(9007, 0)
    k, d = o.k, o.d
    P = chaflan(78, 78, 9)
    zocalo_tiendas(o, P, 0, 14, 9)
    z = 14
    for i, h in enumerate((112, 96, 104, 88, 92, 80)):
        s = (1, .97, 1.0, .94, .97, .86)[i]
        torre(o, P * s, z, z + h, "vidrio_naranja" if i % 3 else "vidrio_oficina", vano=3, piso=4, mont=(.45, .8, 1), forj=(.7, .5, 1))
        salientes(o, P * s, z + 6, z + h - 6, 110, vano=3)
        z += h
        planta_tecnica(o, P * s, z, 8, "neon_naranja" if i % 2 else None)
        z += 8
    azotea(o, P * .84, z, 1.4, mastil=70)
    # espigones: vigas en celosía con pasarela, naves y balizas
    for i, (cara, zz, L) in enumerate(((-1, 210, 74), (-1, 292, 96), (-1, 338, 70), (-1, 402, 84), (-1, 470, 60), (1, 250, 70), (1, 420, 80), (0, 318, 62), (0, 452, 54))):
        g = {-1: math.pi, 1: 0.0, 0: -math.pi / 2}[cara]
        u = np.array([math.cos(g), math.sin(g), 0])
        v = np.array([-u[1], u[0], 0])
        a0, a1 = u * 36 + [0, 0, zz], u * (39 + L) + [0, 0, zz]
        for s in (-6, 6):
            celosia(o, a0 + v * s, a1 + v * s, 3.2, "metal_sucio", g=.5)
        k.vigas([a0 + [0, 0, 2]], [a1 + [0, 0, 2]], 15, .7, (0, 0, 1), "panel_oscuro", tapas=True)
        k.vigas([a0 + v * 7.4 + [0, 0, 2.2]], [a1 + v * 7.4 + [0, 0, 2.2]], .22, .3, (0, 0, 1), "neon_naranja", tapas=True)
        k.vigas([a0 - v * 7.4 + [0, 0, 2.2]], [a1 - v * 7.4 + [0, 0, 2.2]], .22, .3, (0, 0, 1), "neon_rojo", tapas=True)
        k.vigas([a0 - [0, 0, 24]], [u * (39 + L * .55) + [0, 0, zz - 1]], 2.2, 2.2, (0, 0, 1), "metal_sucio", tapas=True)
        plataforma(o, *(u[:2] * (39 + L + 9)), zz + 2, 22, 26, g, "neon_naranja", grua=i % 2 == 0)
        n = int(L / 9)
        k.cajas([u * (42 + q * 9 + d.uniform(-2, 2)) + v * d.uniform(-4, 4) + [0, 0, zz + 2.7] for q in range(n)],
                [(d.uniform(2, 6), d.uniform(2, 5), d.uniform(1.5, 5)) for _ in range(n)], "panel_medio")
        k.cajas([u * (40 + q * 6) + v * 7.6 + [0, 0, zz + 2.7] for q in range(int(L / 6))], .4, "baliza")
    pantalla(o, P, 6, .5, 505, 44, 26, borde="neon_naranja")
    pantalla(o, P, 0, .5, 560, 40, 22, borde="neon_naranja")
    pantalla(o, P, 0, .4, 372, 22, 30, borde="neon_rojo")
    return k


# ---------------------------------------------------------------- rótulos 3D
ROTULOS = [("HOTEL MARINA", "TiltNeon.ttf", "cian"), ("NEXO", "Audiowide-Regular.ttf", "blanco"), ("未来都市", "DelaGothicOne-Regular.ttf", "magenta"),
           ("KURO-9", "Audiowide-Regular.ttf", "rojo"), ("HOTEL AURORA", "Monoton-Regular.ttf", "naranja"), ("OMNIVIA", "BebasNeue-Regular.ttf", "turquesa"),
           ("電脳街", "DelaGothicOne-Regular.ttf", "cian"), ("Tsuki", "Pacifico-Regular.ttf", "violeta"), ("ZENITH", "Audiowide-Regular.ttf", "azul"),
           ("SAKURA", "TiltNeon.ttf", "magenta"), ("夢", "DelaGothicOne-Regular.ttf", "rojo"), ("BAHÍA NEÓN", "Monoton-Regular.ttf", "turquesa")]


def rotulos_3d():
    """Letras corpóreas de neón (10 m de alto) con bastidor. -> [(mesh, ancho)]"""
    import os
    import bpy
    from .. import config as C
    from ..materiales.biblioteca import material
    sal = []
    for i, (txt, fu, luz) in enumerate(ROTULOS):
        cu = bpy.data.curves.new(f"_txt{i}", "FONT")
        cu.body = txt
        cu.font = bpy.data.fonts.load(os.path.join(C.RECURSOS, "fuentes", fu), check_existing=True)
        cu.align_x = "CENTER"
        cu.size, cu.extrude, cu.resolution_u = 11, .35, 3
        ob = bpy.data.objects.new(f"_txt{i}", cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = bpy.data.meshes.new_from_object(ob.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)
        n = len(me.vertices)
        v = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", v)
        v = v.reshape(-1, 3)[:, [0, 2, 1]] * (1, -1, 1)       # vertical, mirando a -Y
        me.vertices.foreach_set("co", v.astype(np.float32).ravel())
        me.materials.clear()
        me.materials.append(material(f"neon_{luz}"))
        me.name = f"ROTULO_{i:02d}_{txt}"
        me.update()
        x0, x1, h = v[:, 0].min(), v[:, 0].max(), v[:, 2].max()
        k = Kit()
        for z in (-.6, h * .45):
            k.vigas([[x0 - 1, .7, z]], [[x1 + 1, .7, z]], .4, .4, (0, 1, 0), "metal_sucio", tapas=True)
        xs = np.arange(x0, x1 + 1, 4.0)
        k.vigas(np.column_stack([xs, xs * 0 + .9, xs * 0 - 3]), np.column_stack([xs, xs * 0 + .9, xs * 0 + h * .8]), .3, .3, (0, 1, 0), "metal_sucio")
        k.vigas(np.column_stack([xs, xs * 0 + 4.5, xs * 0 - 3]), np.column_stack([xs, xs * 0 + 1.2, xs * 0 + h * .7]), .25, .25, (0, 1, 0), "metal_sucio")
        sal.append((me, k.a_mesh(f"BASTIDOR_{i:02d}"), float(x1 - x0)))
    return sal
