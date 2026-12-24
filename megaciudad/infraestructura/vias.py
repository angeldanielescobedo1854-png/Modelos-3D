"""Autopistas elevadas multinivel, puentes atirantados, monorraíl y estaciones."""
import math

import numpy as np

from .. import config as C
from ..edificios.comun import Obra, banda, celosia, pantalla, torre
from ..nucleo.malla import Kit, chaflan, con_z, girar, rect
from ..trazado import deforma, dist_rio, distrito
from .suelo import eje_rio

S = C.RIO_SEMIANCHO


def cercana(lista, v):
    return min(lista, key=lambda a: abs(a - v))


def polilinea(eje, a, t0, t1, z, paso=24.0, lado=0.0):
    """Trayectoria a lo largo de una avenida (eje 0: x constante)."""
    t = np.arange(t0, t1 + 1, paso)
    q = np.full_like(t, a + lado)
    X, Y = deforma(q, t) if eje == 0 else deforma(t, q)
    return np.stack([X, Y, np.full_like(X, z) if np.isscalar(z) else z], -1)


def _lateral(P):
    T = np.gradient(P[:, :2], axis=0)
    T /= np.linalg.norm(T, axis=1, keepdims=True)
    return np.stack([T[:, 1], -T[:, 0]], -1)      # a la derecha del avance


def barrido(k, P, perfil, mat, uv_calzada=False):
    """Extruye un perfil abierto [(lateral, z)] a lo largo de P."""
    N = _lateral(P)
    G = np.stack([np.column_stack([P[:, :2] + N * o, P[:, 2] + z]) for o, z in perfil], 1)
    if not uv_calzada:
        k.loft(G, mat, cerrado=False)
        return
    r = len(P)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    i = np.arange(r - 1)
    f = np.stack([i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2], -1)
    U = np.stack([np.stack([0 * i, s[i]], -1), np.stack([0 * i + 1, s[i]], -1), np.stack([0 * i + 1, s[i + 1]], -1), np.stack([0 * i, s[i + 1]], -1)], 1)
    k.crudo(G.reshape(-1, 3), f, U, mat)


def autopista(k, P, ancho=25.0, luz="cian", pilares=True, paso_pilar=2):
    w = ancho / 2
    barrido(k, P, [(-w, 0), (w, 0)], "calzada", True)
    barrido(k, P, [(w + .6, 1.1), (w + .6, -1.2), (w * .55, -2.8), (-w * .55, -2.8), (-w - .6, -1.2), (-w - .6, 1.1)], "hormigon_osc")
    barrido(k, P, [(w, 0), (w, 1.1), (w + .6, 1.1)], "hormigon_osc")
    barrido(k, P, [(-w - .6, 1.1), (-w, 1.1), (-w, 0)], "hormigon_osc")
    N = _lateral(P)
    for s in (-1, 1):
        q = np.column_stack([P[:, :2] + N * s * (w + .62), P[:, 2] - .1])
        k.vigas(q[:-1], q[1:], .5, .18, con_z(N[:-1] * s, 0), f"neon_{luz}")
    if pilares:
        i = np.arange(1, len(P) - 1, paso_pilar)
        an = np.arctan2(N[i, 1], N[i, 0])
        z0 = np.where(dist_rio(P[i, 0], P[i, 1]) < S + 8, -9.0, 0.0)
        for j, a, b in zip(i, an, z0):
            h = P[j, 2] - 2.8 - b
            k.cajas([[P[j, 0], P[j, 1], b]], (3.6, 2.4, h), "hormigon_osc", a)
            k.cajas([[P[j, 0], P[j, 1], b + h - 2.2]], (ancho * .72, 2.8, 2.2), "hormigon", a, base=True)
        k.cajas(np.column_stack([P[i, :2], P[i, 2] - 3.6]), (1.8, 2.9, .5), f"neon_{luz}", an, base=True)
    # pórticos de señalización
    for j in range(6, len(P) - 4, 17):
        a = math.atan2(N[j, 1], N[j, 0])
        c, n = P[j], N[j]
        for s in (-1, 1):
            k.cajas([[*(c[:2] + n * s * (w + .3)), c[2]]], (.5, .5, 8.5), "metal_sucio", a)
        k.cajas([[*c[:2], c[2] + 7.6]], (ancho + 1, .8, .9), "metal_sucio", a, base=True)
        t = np.array([-n[1], n[0]])
        for q in (-1, 1):
            p = c[:2] + n * q * w * .5
            u = n * w * .42
            g = (j * 5 + q) % 32
            for lado in (1, -1):
                b = p - t * lado * .5
                k.cuad((*(b - u * lado), c[2] + 5.2), (*(b + u * lado), c[2] + 5.2), (*(b + u * lado), c[2] + 7.9), (*(b - u * lado), c[2] + 7.9), "letrero_h",
                       [[[g, 0], [g + 1, 0], [g + 1, 1], [g, 1]]])


# trazado de la red: (eje, coordenada de avenida, desde, hasta, altura, ancho, color)
RED = [
    (0, 0, -3100, 3100, 27, 26, "cian"), (0, 1017, -3000, 3000, 24, 24, "naranja"), (0, -1821, -3000, 3000, 30, 24, "violeta"),
    (0, 1962, -2700, 2700, 38, 22, "ambar"), (0, -2906, -2400, 2600, 26, 22, "cian"),
    (1, 0, -3100, 3100, 48, 26, "magenta"), (1, 1073, -3000, 3000, 42, 24, "cian"), (1, 1935, -2700, 2700, 34, 22, "turquesa"),
    (1, -2137, -2700, -1100, 36, 22, "violeta"), (1, -2137, 900, 2700, 36, 22, "naranja"),
    (1, 0, -1500, 2000, 66, 18, "cian"),       # segundo tablero, tercer nivel de la ciudad
]


def red_autopistas(tz, col):
    k = Kit()
    carriles = {"rapido": [], "aereo": []}
    puentes = []
    for eje, a, t0, t1, z, w, luz in RED:
        av = cercana(tz.av_x if eje == 0 else tz.av_y, a)
        P = polilinea(eje, av, t0, t1, z)
        P[:, 2] += 4.0 * np.sin(np.arange(len(P)) * .045)
        autopista(k, P, w, luz)
        N = _lateral(P)
        for o in (-.36, -.22, .22, .36):
            q = P + con_z(N * o * w, .75)
            carriles["rapido"].append(q if o > 0 else q[::-1])
        if eje == 0:
            d = dist_rio(P[:, 0], P[:, 1])
            j = int(np.argmin(d))
            if d[j] < 40 and 6 < j < len(P) - 6:
                puentes.append((P, j, w, luz))
    # vías rápidas fluviales a ambas orillas
    for s, z, luz in ((1, 17, "cian"), (-1, 21, "turquesa")):
        E = eje_rio(-3200, 3200, 24, s * (S + 22))
        P = con_z(E, z)
        P[:, 2] += 3 * np.sin(np.arange(len(P)) * .06)
        if s < 0:       # interrumpida sobre la desembocadura de los canales: allí vuela más alto
            bajo = np.array([distrito(p[0], p[1] - 60) == "acuatico" for p in P])
            P[:, 2] += np.convolve(np.pad(bajo * 9.0, 6, mode="edge"), np.ones(13) / 13, "valid")
        autopista(k, P, 17, luz)
        N = _lateral(P)
        for o in (-.27, .27):
            q = P + con_z(N * o * 17, .75)
            carriles["rapido"].append(q if o > 0 else q[::-1])
    for P, j, w, luz in puentes:
        atirantado(k, P, j, w, luz)
    k.a_objeto("Autopistas_Elevadas", col)
    return carriles


def atirantado(k, P, j, w, luz):
    """Puente atirantado con pilonos en A sobre el cruce del río."""
    n = 5
    T = P[j + 1, :2] - P[j - 1, :2]
    T /= np.linalg.norm(T)
    N = np.array([T[1], -T[0]])
    a = math.atan2(N[1], N[0])
    z = P[j, 2]
    H = 118
    for s in (-1, 1):
        c = P[j, :2] + T * s * 62
        q = Kit()
        for l in (-1, 1):
            q.vigas([[l * (w / 2 + 6), -2.5, C.NIVEL_AGUA - 4]], [[l * (w / 2 + 3.5), -2.5, z + 8]], 4.4, 5, (0, 1, 0), "panel_claro", tapas=True)
            q.vigas([[l * (w / 2 + 3.5), -2.2, z + 8]], [[l * 1.4, -2.2, z + H]], 3.6, 4.4, (0, 1, 0), "panel_claro", tapas=True)
            q.vigas([[l * (w / 2 + 5.4), -.2, z + 8]], [[l * 3.4, -.2, z + H]], .6, .5, (l, 0, 0), f"neon_{luz}", tapas=True)
        q.caja(-w / 2 - 6, -2.6, z - 5, w / 2 + 6, 2.6, z - 2.8, "panel_claro", base=True)
        q.cajas([[0, 0, z + H]], (3, 3, 14), "metal_sucio")
        q.cajas([[0, 0, z + H + 14]], 1.4, "baliza")
        q.cajas([[0, 0, z + H * .78]], (12, 5, 3), "panel_oscuro", base=True)
        for g in range(1, n * 2 + 1):       # tirantes
            for l in (-1, 1):
                for v in (-1, 1):
                    q.vigas([[l * 1.2, 0, z + H * (.55 + .042 * g)]], [[l * (w / 2 + .3), v * g * 9.5, z + .6]], .22, .22, (1, 0, 0), "metal_pulido" if g % 3 else f"neon_{luz}")
        k.estampar(q, [[*c, 0]], a)


# ----------------------------------------------------------- monorraíl
LINEAS = [(1, 561, -2600, 2500, 74), (0, -609, -2300, 2700, 88), (0, 1474, -450, 2700, 80)]


def monorrail(tz, col):
    k = Kit()
    vias = []
    est = Kit()
    for li, (eje, a, t0, t1, z) in enumerate(LINEAS):
        av = cercana(tz.av_x if eje == 0 else tz.av_y, a)
        P = polilinea(eje, av, t0, t1, z)
        N = _lateral(P)
        for s in (-1, 1):
            Q = P + con_z(N * s * 5.2, 0)
            barrido(k, Q, [(-1.1, 0), (1.1, 0), (1.1, 2.4), (-1.1, 2.4), (-1.1, 0)][::-1], "panel_medio")
            q = Q + con_z(N * s * 1.12, 1.6)
            k.vigas(q[:-1], q[1:], .35, .15, con_z(N[:-1] * s, 0), "neon_" + ["cian", "magenta", "turquesa"][li])
            vias.append((Q - [0, 0, .2]) if s > 0 else (Q - [0, 0, .2])[::-1])
        i = np.arange(1, len(P) - 1, 3)
        an = np.arctan2(N[i, 1], N[i, 0])
        for j, g in zip(i, an):
            b = -9.0 if dist_rio(P[j, 0], P[j, 1]) < S + 8 else 0.0
            c = Kit()
            for s in (-1, 1):       # soporte en Y
                c.vigas([[s * 11, -1.3, b]], [[s * 10, -1.3, z + 5]], 2.4, 2.6, (0, 1, 0), "panel_oscuro", tapas=True)
            c.caja(-11.4, -1.5, z + 2.4, 11.4, 1.5, z + 5.4, "panel_oscuro", base=True)
            c.caja(-10.2, -1.6, z + 5.4, 10.2, 1.6, z + 5.8, "neon_blanco" if j % 2 else "panel_medio")
            k.estampar(c, [[P[j, 0], P[j, 1], 0]], g)
        # estaciones suspendidas
        for t in np.arange(t0 + 330, t1 - 200, 560.0):
            x, y = (av, t) if eje == 0 else (t, av)
            X, Y = map(float, deforma(x, y))
            if dist_rio(X, Y) < S + 60:
                continue
            X2, Y2 = map(float, deforma(x, y + 5) if eje == 0 else deforma(x + 5, y))
            estacion(est, X, Y, z, math.atan2(Y2 - Y, X2 - X), len(vias) + int(t))
    k.a_objeto("Monorrail_Vias", col)
    est.a_objeto("Monorrail_Estaciones", col)
    return vias


def estacion(k, X, Y, z, ang, sem):
    """Estación colgada entre cuatro mástiles, con vestíbulo de vidrio."""
    o = Obra(sem, 0)
    q = o.k
    L, W = 84, 31
    for s in (-1, 1):
        q.caja(-L / 2, s * 8.2 if s > 0 else -W / 2, z - 5.2, L / 2, W / 2 if s > 0 else -8.2, z - 4.2, "panel_medio", base=True)
        q.vigas([[-L / 2, s * 8.0, z - 4.2]], [[L / 2, s * 8.0, z - 4.2]], .5, .16, (0, 0, 1), "neon_ambar")
        q.vigas([[-L / 2, s * W / 2, z - 4.7]], [[L / 2, s * W / 2, z - 4.7]], .8, .3, (0, s, 0), "neon_cian")
        P = rect(L * .92, .8, 0, s * (W / 2 - .6))
        torre(o, P, z - 4.2, z + 5.8, "vidrio_cian", marco="panel_claro", vano=4, piso=5, caras=[0 if s < 0 else 2], tapa=None)
        for x in (-L / 2 + 5, L / 2 - 5):
            q.cajas([[x, s * (W / 2 + 2), -4]], (3.2, 3.2, z + 52), "panel_oscuro")
            q.cajas([[x, s * (W / 2 + 2), z + 48]], 1.2, "baliza")
            q.vigas([[x, s * (W / 2 + 3.7), 8]], [[x, s * (W / 2 + 3.7), z + 46]], .6, .3, (0, s, 0), "neon_cian")
            for d in (-1, 1):
                q.vigas([[x, s * (W / 2 + 2), z + 44]], [[x + d * (18 if d * x < 0 else 5), s * W / 2, z + 6]], .3, .3, (0, 1, 0), "metal_pulido")
        for x in np.linspace(-L * .4, L * .4, 5):
            q.cajas([[x, s * 11.6, z - 4.2]], (3, .8, .9), "panel_claro")
            q.cajas([[x + 5, s * 11.0, z - 1.2]], (4.6, .3, 1.5), "negro", base=True)
            i = o.r.randrange(32)
            y = s * 11.0 - s * .17
            a, b = (x + 2.8, y), (x + 7.2, y)
            if s < 0:
                a, b = b, a
            q.cuad((*a, z - 1.1), (*b, z - 1.1), (*b, z + .2), (*a, z + .2), "letrero_h", [[[i, 0], [i + 1, 0], [i + 1, 1], [i, 1]]])
    # cubierta en ala de gaviota con lucernario
    y = np.linspace(-1, 1, 9)
    A = [np.array([[x, v * W * .56, z + 6.2 + 3.4 * abs(v) ** 1.6 + (1.5 if abs(x) > L * .4 else 0)] for v in y]) for x in (-L * .54, -L * .3, L * .3, L * .54)]
    q.loft(A[::-1], "panel_claro", cerrado=False)
    q.loft([a - [0, 0, .5] for a in A], "panel_medio", cerrado=False)
    q.vigas([[-L * .5, 0, z + 5.9]], [[L * .5, 0, z + 5.9]], 1.4, .25, (0, 0, -1), "neon_blanco")
    for s in (-1, 1):
        pantalla(o, rect(L, W + 1.4), 0 if s < 0 else 2, .5, z + 9.5, 30, 15, borde="neon_cian")
    # torre de ascensores hasta la calle
    P = chaflan(9, 9, 2, L / 2 + 7, 0)
    torre(o, P, 0, z + 9, "vidrio_cian", marco="panel_oscuro", vano=3, piso=4)
    q.caja(L / 2 - 1, -4, z - 5, L / 2 + 4, 4, z - 4.2, "panel_medio", base=True)
    k.estampar(q, [[X, Y, 0]], ang)


# ----------------------------------------------------------- pasarelas
def pasarelas(edif, col, maximo=300):
    """Puentes y plataformas entre rascacielos próximos, evitando colisiones.

    edif: lista de dicts con x, y, w, d, ang, alto (caja orientada)."""
    import random
    R = random.Random(C.SEMILLA + 5)
    X = np.array([[e["x"], e["y"]] for e in edif])
    H = np.array([e["alto"] for e in edif])
    WD = np.array([[e["w"] / 2, e["d"] / 2] for e in edif])
    CS = np.array([[math.cos(e["ang"]), math.sin(e["ang"])] for e in edif])

    def dentro(p, idx, m=2.0):
        d = p[:, None] - X[idx][None]
        u = d[..., 0] * CS[idx, 0] + d[..., 1] * CS[idx, 1]
        v = -d[..., 0] * CS[idx, 1] + d[..., 1] * CS[idx, 0]
        return (np.abs(u) < WD[idx, 0] + m) & (np.abs(v) < WD[idx, 1] + m)

    alt = np.where(H > 95)[0]
    pares = []
    for n, i in enumerate(alt):
        d = np.linalg.norm(X[alt[n + 1:]] - X[i], axis=1)
        for q in np.where((d > 58) & (d < 185))[0]:
            pares.append((i, alt[n + 1 + q], d[q]))
    R.shuffle(pares)
    pares.sort(key=lambda p: -min(H[p[0]], H[p[1]]) * (1 if R.random() < .5 else .35))
    obra = [Obra(77 + i, 0) for i in range(3)]
    hechos, usos, centros = 0, {}, []
    for i, j, d in pares:
        if hechos >= maximo:
            break
        if usos.get(i, 0) > 2 or usos.get(j, 0) > 2:
            continue
        a, b = X[i], X[j]
        t = np.linspace(0, 1, 60)[:, None]
        p = a + (b - a) * t
        fuera = ~(dentro(p, np.array([i]), 0)[:, 0] | dentro(p, np.array([j]), 0)[:, 0])
        L = fuera.sum() / 60 * d
        if L < 9 or L > 105:
            continue
        cerca = np.where((np.linalg.norm(X - (a + b) / 2, axis=1) < d) & (np.arange(len(X)) != i) & (np.arange(len(X)) != j))[0]
        z = R.uniform(.22, .74) * min(H[i], H[j])
        z = max(z, 42)
        if len(cerca):
            m = dentro(p[fuera], cerca, 6).any(0)
            if (H[cerca][m] > z - 14).any():
                continue
        if any(abs(z - q[2]) < 16 and math.hypot(q[0] - (a + b)[0] / 2, q[1] - (a + b)[1] / 2) < 60 for q in centros):
            continue
        o = obra[hechos % 3]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        s = p[fuera]
        c, L = (s[0] + s[-1]) / 2, L + 9
        _puente(o, c, z, L, ang, R)
        centros.append((*c, z))
        usos[i], usos[j] = usos.get(i, 0) + 1, usos.get(j, 0) + 1
        hechos += 1
    for i, o in enumerate(obra):
        o.k.a_objeto(f"Pasarelas_{i:02d}", col)
    return centros


def _puente(o, c, z, L, ang, R):
    q = Obra(R.randrange(9999), 0)
    k = q.k
    t = R.random()
    luz = R.choice(["cian", "magenta", "naranja", "turquesa", "violeta", "blanco"])
    z4 = 4 * round(z / 4)
    if t < .45:         # tubo acristalado
        w = R.uniform(6, 9)
        k.caja(-L / 2, -w / 2, z4 - 1.4, L / 2, w / 2, z4, "panel_oscuro", base=True)
        torre(q, rect(L, w * .92), z4, z4 + 5, R.choice(["vidrio_cian", "vidrio_oficina", "vidrio_naranja"]), marco="panel_claro", vano=3, piso=5, caras=[0, 2], tapa=None)
        k.caja(-L / 2, -w / 2, z4 + 5, L / 2, w / 2, z4 + 6, "panel_medio", base=True)
        for s in (-1, 1):
            k.vigas([[-L / 2, s * w / 2, z4 - .7]], [[L / 2, s * w / 2, z4 - .7]], .5, .2, (0, s, 0), f"neon_{luz}")
    elif t < .75:       # celosía industrial con doble cubierta
        w = 9
        celosia(q, (-L / 2, 0, z4 + 2), (L / 2, 0, z4 + 2), w, "metal_sucio", g=.6)
        k.caja(-L / 2, -w / 2 + .6, z4 - 2.2, L / 2, w / 2 - .6, z4 - 1.6, "panel_oscuro", base=True)
        k.caja(-L / 2, -w / 2 + .8, z4 + 1.6, L / 2, w / 2 - .8, z4 + 2.0, "panel_oscuro", base=True)
        x = np.arange(-L / 2 + 3, L / 2, 7)
        k.cajas(np.column_stack([x, 0 * x, 0 * x + z4 + 1.2]), (2.4, .5, .3), f"neon_{luz}", base=True)
        k.cajas(np.column_stack([x, 0 * x, 0 * x + z4 + 5.6]), (2.4, .5, .3), "neon_ambar", base=True)
    else:               # terraza ancha con plataforma central
        w = 12
        k.caja(-L / 2, -w / 2, z4 - 2, L / 2, w / 2, z4, "panel_medio", base=True)
        P = chaflan(min(30, L * .7), 26, 6)
        k.loft([con_z(P * .8, z4 - 4), con_z(P, z4 - 1), con_z(P, z4 + .2)], "panel_oscuro", tapa="acera", base="panel_oscuro")
        banda(q, P, z4 - .8, .6, .3, f"neon_{luz}")
        banda(q, P, z4 + .8, .15, .12, "metal_sucio")
        for _ in range(5):
            s = R.uniform(1.2, 2.2)
            k.esfera((R.uniform(-.4, .4) * min(30, L * .7), R.uniform(-9, 9), z4 + s * .7), s, "follaje", 8)
        k.cajas([[0, 0, z4 + .2]], (8, 6, 3.6), "tienda")
        k.cajas([[0, 0, z4 + 3.8]], (10, 8, .5), f"neon_{luz}", base=True)
        for s in (-1, 1):
            k.vigas([[-L / 2, s * w / 2, z4 - 1]], [[L / 2, s * w / 2, z4 - 1]], .6, .2, (0, s, 0), f"neon_{luz}")
    o.k.estampar(k, [[*c, 0]], ang)
