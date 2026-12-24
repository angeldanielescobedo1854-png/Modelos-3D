"""Módulos arquitectónicos reutilizables.

Cada arquetipo recibe una `Obra` con el Kit donde construir, el nivel de
detalle y dos generadores aleatorios: `r` decide las masas (idéntico en todos
los LOD) y `d` los detalles (libre en cada LOD)."""
import math
import random

import numpy as np

from .. import config as C
from ..nucleo.malla import Kit, chaflan, con_z, girar, rect, regular  # noqa: F401

NEONES = ["cian", "turquesa", "azul", "violeta", "magenta", "naranja", "blanco"]


class Obra:
    def __init__(self, semilla, lod=0, neon=2):
        """neon: 2 = todo encendido, 1 = sin tiras dinámicas, 0 = arquitectura sobria."""
        self.k = Kit()
        if neon < 2:
            self.k.alias = {f"dinamico_{n}": "panel_medio" for n in C.NEON}
        if neon < 1:
            self.k.alias.update({f"neon_{n}": "panel_medio" for n in C.NEON if n not in ("ambar", "blanco")})
        self.lod = lod
        self.r = random.Random(semilla)
        self.d = random.Random(semilla * 31 + 7)
        self.meta = {}
        self._u = 0

    def u0(self):
        self._u += 53
        return self._u


# ---------------------------------------------------------------- fachadas
def piel(o, anillos, vidrio, marco="panel_oscuro", vano=4.0, piso=4.0, mont=(.35, .5, 1), forj=(.55, .35, 1),
         arista=None, caras=None, tapa="panel_oscuro"):
    """Envolvente acristalada sobre una pila de anillos [R, N, 3].

    Vale para torres rectas, cónicas o retorcidas. El vidrio queda al fondo y
    por delante se construyen montantes verticales y forjados reales, de modo
    que cada ventana es un hueco con profundidad.
        mont = (ancho, canto, cada cuántos vanos)
        forj = (alto, canto, cada cuántas plantas)
        arista = material para los lados estrechos (chaflanes)"""
    A = np.asarray(anillos, float)
    R, N, _ = A.shape
    k = o.k
    z = A[:, 0, 2]
    nf = max(1, int(round((z[-1] - z[0]) / piso)))
    vv = (z - z[0]) / (z[-1] - z[0]) * nf
    cm, cf = mont[2] if mont else 0, forj[2] if forj else 0
    if o.lod == 1:
        cm, cf = cm * 3, cf * 4
    elif o.lod == 2:
        cm, cf = 0, max(cf, int(math.ceil(nf / 5)))
    voff = o.u0() % 40
    for j in (range(N) if caras is None else caras):
        a, b = A[:, j], A[:, (j + 1) % N]
        L = np.linalg.norm(b - a, axis=1).max()
        if L < .05:
            continue
        i = np.arange(R - 1)
        V = np.concatenate([a, b])
        f = np.stack([i, i + R, i + R + 1, i + 1], -1)
        if arista and L < 6.5:
            U = np.stack([np.stack([i * 0, z[i]], -1), np.stack([i * 0 + L, z[i]], -1),
                          np.stack([i * 0 + L, z[i + 1]], -1), np.stack([i * 0, z[i + 1]], -1)], 1)
            k.crudo(V, f, U, arista)
            continue
        nb = max(1, int(round(L / vano)))
        u0 = o.u0()
        U = np.stack([np.stack([i * 0 + u0, vv[i] + voff], -1), np.stack([i * 0 + u0 + nb, vv[i] + voff], -1),
                      np.stack([i * 0 + u0 + nb, vv[i + 1] + voff], -1), np.stack([i * 0 + u0, vv[i + 1] + voff], -1)], 1)
        k.crudo(V, f, U, vidrio)
        if cm and mont:
            s = np.append(np.arange(0, nb, cm), nb) / nb
            P = a[:, None] + (b - a)[:, None] * s[None, :, None]
            n = np.cross(b[:-1] - a[:-1], a[1:] - a[:-1])
            k.vigas(P[:-1].reshape(-1, 3), P[1:].reshape(-1, 3), mont[0], mont[1], np.repeat(n, len(s), 0), marco)
        if cf and forj:
            t = np.append(np.arange(0, nf, cf), nf)
            pa = np.stack([np.interp(t, vv, a[:, q]) for q in range(3)], -1)
            pb = np.stack([np.interp(t, vv, b[:, q]) for q in range(3)], -1)
            e = pb - pa
            k.vigas(pa, pb, forj[0], forj[1], np.stack([e[:, 1], -e[:, 0], 0 * e[:, 0]], -1), marco)
    if tapa:
        k.tapa(A[-1], tapa)


def torre(o, poli, z0, z1, vidrio, **kw):
    piel(o, [con_z(poli, z0), con_z(poli, z1)], vidrio, **kw)


def aristas_xy(poli):
    P = np.asarray(poli, float)
    Q = np.roll(P, -1, 0)
    e = Q - P
    L = np.linalg.norm(e, axis=1)
    t = e / np.maximum(L, 1e-9)[:, None]
    return P, Q, L, t, np.stack([t[:, 1], -t[:, 0]], -1)


def banda(o, poli, z, alto, canto, mat, caras=None):
    """Cornisa / tira perimetral continua."""
    if mat[:4] in ("neon", "dina"):         # las líneas de luz son finas
        alto, canto = alto * .5, canto * .6
    P, Q, L, t, n = aristas_xy(poli)
    i = np.arange(len(P)) if caras is None else np.array(caras)
    a, b = P[i] - t[i] * canto * .5, Q[i] + t[i] * canto * .5
    o.k.vigas(con_z(a, z + alto / 2), con_z(b, z + alto / 2), alto, canto, con_z(n[i], 0), mat, tapas=True)


def esquinas(o, poli, z0, z1, ancho, canto, mat, cada=1):
    if mat[:4] in ("neon", "dina"):
        ancho, canto = ancho * .6, canto * .6
    P, Q, L, t, n = aristas_xy(poli)
    m = n + np.roll(n, 1, 0)
    i = np.arange(0, len(P), cada)
    o.k.vigas(con_z(P[i], z0), con_z(P[i], z1), ancho, canto, con_z(m[i], 0), mat, tapas=True)


def tiras(o, poli, z0, z1, mat, por_cara=2, ancho=.36, canto=.5, margen=.18):
    """Líneas de luz verticales repartidas por cada cara."""
    P, Q, L, t, n = aristas_xy(poli)
    for i in range(len(P)):
        if L[i] < 8:
            continue
        s = np.linspace(margen, 1 - margen, por_cara) if por_cara > 1 else np.array([.5])
        p = P[i] + (Q[i] - P[i]) * s[:, None]
        o.k.vigas(con_z(p, z0), con_z(p, z1), ancho, canto, (*n[i], 0), mat, tapas=True)


def salientes(o, poli, z0, z1, num, mats=("panel_oscuro", "panel_medio"), vano=4.0, piso=4.0, canto=(.6, 2.6), maxi=(4, 5)):
    """Módulos opacos encajados en la retícula: rompen la repetición."""
    if o.lod == 2:
        return
    num = int(num * (1 if o.lod == 0 else .35))
    P, Q, L, t, n = aristas_xy(poli)
    w = L / L.sum()
    grupos = {m: ([], [], []) for m in mats}
    for _ in range(num):
        i = o.d.choices(range(len(P)), w)[0]
        if L[i] < vano * 2:
            continue
        nb, nf = max(1, round(L[i] / vano)), max(1, round((z1 - z0) / piso))
        a = min(nb, o.d.randint(1, maxi[0]))
        h = min(nf, o.d.randint(1, maxi[1]))
        u, v = o.d.randint(0, nb - a), o.d.randint(0, nf - h)
        c = o.d.uniform(*canto)
        q = P[i] + t[i] * (u + a / 2) * L[i] / nb + n[i] * c / 2
        g = grupos[o.d.choice(mats)]
        g[0].append((q[0], q[1], z0 + v * (z1 - z0) / nf))
        g[1].append((a * L[i] / nb, c, h * (z1 - z0) / nf))
        g[2].append(math.atan2(t[i][1], t[i][0]))
    for m, (p, s, an) in grupos.items():
        if p:
            o.k.cajas(p, s, m, np.array(an), base=True)


def planta_tecnica(o, poli, z, alto=7.0, luz=None):
    """Planta de instalaciones con lamas y, opcionalmente, una línea de luz."""
    c = np.asarray(poli).mean(0)
    P = (np.asarray(poli) - c) * 1.025 + c
    o.k.loft([con_z(P, z), con_z(P, z + alto)], "panel_oscuro", tapa="panel_oscuro", base="panel_oscuro")
    if o.lod < 2:
        for q in np.arange(z + 1.0, z + alto - .6, 1.1 if o.lod == 0 else 2.6):
            banda(o, P, q, .35, .45, "negro")
    if luz:
        banda(o, P, z + alto - .3, .7, .9, luz)


# --------------------------------------------------------- piezas menores
def _mod_ac():
    k = Kit()
    k.caja(-.6, -.8, 0, .6, 0, .95, "panel_claro", base=True)
    k.vigas([[-.42, -.8, .47]], [[.42, -.8, .47]], .75, .06, (0, -1, 0), "negro")
    return k


def _mod_balcon(w=3.4, d=1.5):
    k = Kit()
    k.caja(-w / 2, -d, -.18, w / 2, 0, 0, "hormigon", base=True)
    k.caja(-w / 2, -d, .95, w / 2, -d + .08, 1.05, "metal_sucio", base=True)
    x = np.linspace(-w / 2 + .05, w / 2 - .05, 7)
    k.cajas(np.column_stack([x, x * 0 - d + .04, x * 0]), (.05, .05, .95), "metal_sucio")
    k.caja(-w / 2, -d, 0, -w / 2 + .06, 0, 1.0, "metal_sucio")
    k.caja(w / 2 - .06, -d, 0, w / 2, 0, 1.0, "metal_sucio")
    return k


AC, BALCON = _mod_ac(), _mod_balcon()


def en_fachada(o, modulo, poli, z0, z1, num, vano=4.0, piso=4.0, dz=0.0, esc=(1, 1), sal=0.0, caras=None):
    """Estampa un módulo (mirando a -Y) en celdas al azar de la fachada."""
    if o.lod:
        return
    P, Q, L, t, n = aristas_xy(poli)
    ii = list(range(len(P))) if caras is None else caras
    pos, an, es = [], [], []
    for _ in range(int(num)):
        i = o.d.choices(ii, [L[q] for q in ii])[0]
        nb, nf = max(1, round(L[i] / vano)), max(1, round((z1 - z0) / piso))
        q = P[i] + t[i] * (o.d.randint(0, nb - 1) + .5) * L[i] / nb + n[i] * sal
        pos.append((q[0], q[1], z0 + o.d.randint(0, nf - 1) * (z1 - z0) / nf + dz))
        an.append(math.atan2(t[i][1], t[i][0]))
        es.append(o.d.uniform(*esc))
    if pos:
        o.k.estampar(modulo, pos, np.array(an), np.array(es))


def celosia(o, p0, p1, lado, mat="metal_sucio", tramo=None, g=.18):
    """Viga de celosía de sección cuadrada entre dos puntos (grúas, mástiles, puentes)."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0
    L = np.linalg.norm(d)
    d /= L
    ref = np.array([0, 0, 1.0]) if abs(d[2]) < .9 else np.array([1.0, 0, 0])
    s = np.cross(d, ref)
    s /= np.linalg.norm(s)
    u = np.cross(s, d)
    h = lado / 2
    C = [p0 + s * x * h + u * y * h for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    o.k.vigas(C, [c + d * L for c in C], g, g, [s, u, -s, -u], mat)
    if o.lod == 2:
        return
    n = max(1, int(round(L / (tramo or lado * 1.4))))
    if o.lod == 1:
        n = max(1, n // 3)
    q = np.linspace(0, L, n + 1)
    A, B = [], []
    for c0, c1 in zip(C, C[1:] + C[:1]):
        A.append(c0 + d * q[:-1, None])
        B.append(c1 + d * q[1:, None])
        A.append(c0 + d * q[:, None])
        B.append(c1 + d * q[:, None])
    o.k.vigas(np.concatenate(A), np.concatenate(B), g * .7, g * .7, d + s * .01, mat)


def antena(o, x, y, z, h, base=1.6):
    k = o.k
    if o.lod == 2:
        k.cajas([[x, y, z]], (base * .4, base * .4, h), "negro")
    else:
        celosia(o, (x, y, z), (x, y, z + h * .6), base, tramo=base * 1.7, g=.16)
        k.cajas([[x, y, z + h * .6]], (.35, .35, h * .4), "metal_sucio")
        if o.lod == 0:
            for i in range(o.d.randint(2, 5)):
                q, a = z + h * o.d.uniform(.25, .58), o.d.uniform(0, 6.28)
                k.cilindro(x + math.cos(a) * base * .8, y + math.sin(a) * base * .8, q, q + 1.8, .28, "panel_claro", 6)
    k.cajas([[x, y, z + h]], (.9, .9, .9), "baliza")


def parabolica(o, x, y, z, r, ang=0.0):
    k = Kit()
    k.cilindro(0, 0, 0, r * .9, r * .12, "metal_sucio", 6)
    c = Kit()
    c.revolucion([(r * q, r * .42 * q * q) for q in (.02, .35, .7, 1)], "panel_claro", 14)
    c.revolucion([(r * q, r * .42 * q * q - .05) for q in (1, .7, .35, .02)], "panel_medio", 14)
    c.cilindro(0, 0, 0, r * .75, r * .03, "metal_sucio", 4)
    c.consolidar()
    v = c.V[0]
    e = math.radians(52)
    c.V[0] = np.stack([v[:, 0] * math.cos(e) + v[:, 2] * math.sin(e), v[:, 1], -v[:, 0] * math.sin(e) + v[:, 2] * math.cos(e) + r], -1)
    k.estampar(c, [[0, 0, 0]])
    o.k.estampar(k, [[x, y, z]], ang)


def deposito(o, x, y, z, r, h):
    k = o.k
    for a in range(4):
        q = a * math.pi / 2 + .78
        k.cajas([[x + math.cos(q) * r * .8, y + math.sin(q) * r * .8, z]], (.3, .3, 2.6), "metal_sucio")
    k.revolucion([(r, z + 2.6), (r, z + 2.6 + h), (.05, z + 2.6 + h * 1.28)], "chapa", 14, (x, y, 0), suave=False)


def helipuerto(o, x, y, z, r=9.0, luz="neon_cian"):
    k = o.k
    k.cilindro(x, y, z, z + 1.2, r * .5, "panel_oscuro", 8)
    k.revolucion([(r * .8, z + 1.2), (r, z + 1.8), (r, z + 2.2)], "panel_medio", 24, (x, y, 0), tapa="panel_oscuro", suave=False)
    k.toro((x, y, z + 2.25), r * .93, .16, luz, 28, 4)
    if o.lod == 0:
        k.toro((x, y, z + 2.22), r * .55, .12, "neon_ambar", 24, 4)
        k.cajas([[x - 1.8, y, z + 2.2], [x + 1.8, y, z + 2.2]], (.6, 5, .06), "neon_blanco")
        k.cajas([[x, y, z + 2.2]], (3.2, .6, .06), "neon_blanco")


def azotea(o, poli, z, dens=1.0, mastil=0.0, petos=True):
    """Cubierta poblada: peto, casetones, climatización, conductos, tanques..."""
    P = np.asarray(poli, float)
    c = P.mean(0)
    x0, y0 = (P.min(0) - c) * .74
    x1, y1 = (P.max(0) - c) * .74
    k, d = o.k, o.d
    if petos:
        banda(o, P, z - .2, 1.4, .3, "panel_medio")
    w, h = x1 - x0, y1 - y0
    cw, ch, cz = w * o.r.uniform(.3, .55), h * o.r.uniform(.3, .55), o.r.uniform(3, 8)
    k.cajas([[*c, z]], (cw, ch, cz), "panel_oscuro")
    o.meta["cubierta"] = z + cz
    if mastil:
        antena(o, c[0], c[1], z + cz, mastil, base=max(1.2, mastil * .05))
    if o.lod == 2:
        return
    n = int(dens * (4 + w * h / 90) * (1 if o.lod == 0 else .3))
    pos = [(c[0] + d.uniform(x0, x1), c[1] + d.uniform(y0, y1), z) for _ in range(n)]
    tam = [(d.uniform(1.2, 5), d.uniform(1.2, 4), d.uniform(.9, 3.4)) for _ in range(n)]
    m = n // 2
    if m:
        k.cajas(pos[:m], tam[:m], "panel_medio")
        k.cajas(pos[m:], tam[m:], "chapa")
    if o.lod:
        return
    for _ in range(d.randint(1, 3)):        # filas de climatizadoras
        q = d.randint(3, 8)
        px, py = c[0] + d.uniform(x0, x1 * .3), c[1] + d.uniform(y0, y1)
        k.estampar(AC, [[px + i * 1.9, py, z + .2] for i in range(q)], 0, 1.4)
    for _ in range(d.randint(1, 4)):        # conductos
        px, py = c[0] + d.uniform(x0, x1), c[1] + d.uniform(y0, y1)
        L = d.uniform(4, max(5, w * .5))
        k.tubo([(px, py, z), (px, py, z + 1.4), (px + L, py, z + 1.4), (px + L, py, z)], d.uniform(.25, .55), "metal_sucio", 6, suave=False)
    if d.random() < .55:
        deposito(o, c[0] + d.uniform(x0, x1) * .8, c[1] + d.uniform(y0, y1) * .8, z, d.uniform(1.6, 2.8), d.uniform(3, 5))
    if d.random() < .5:
        parabolica(o, c[0] + d.uniform(x0, x1), c[1] + d.uniform(y0, y1), z, d.uniform(1.2, 2.6), d.uniform(0, 6.28))
    for _ in range(d.randint(1, 4)):
        px, py, q = c[0] + d.uniform(x0, x1), c[1] + d.uniform(y0, y1), d.uniform(4, 13)
        k.cajas([[px, py, z]], (.14, .14, q), "metal_sucio")
        k.cajas([[px, py, z + q]], (.45, .45, .45), "baliza")
    p = [(c[0] + d.uniform(x0, x1), c[1] + d.uniform(y0, y1), z + 1.1) for _ in range(3)]
    k.cajas(p, (.5, .2, .3), "neon_ambar")


# ----------------------------------------------------- pantallas y rótulos
def pantalla(o, poli, cara, s, z, w, h, idx=None, mat="pantalla", sal=1.2, marco="negro", borde=None):
    """Pantalla LED apoyada en la cara `cara`, centrada en s (0..1)."""
    P, Q, L, t, n = aristas_xy(poli)
    c = P[cara] + (Q[cara] - P[cara]) * s
    tt, nn = t[cara], n[cara]
    an = math.atan2(tt[1], tt[0])
    q = c + nn * sal / 2
    o.k.cajas([[q[0], q[1], z - .5]], (w + 1.0, sal, h + 1.0), marco, an, base=True)
    f = c + nn * (sal + .06)
    i = o.r.randrange(960) if idx is None else idx
    p0, p1 = f - tt * w / 2, f + tt * w / 2
    o.k.cuad((*p0, z), (*p1, z), (*p1, z + h), (*p0, z + h), mat, [[[i, 0], [i + 1, 0], [i + 1, 1], [i, 1]]])
    if borde and o.lod < 2:
        g = c + nn * sal
        a, b = g - tt * (w / 2 + .4), g + tt * (w / 2 + .4)
        N = (*nn, 0)
        o.k.vigas([(*a, z - .4), (*a, z + h + .4)], [(*b, z - .4), (*b, z + h + .4)], .35, .3, N, borde, tapas=True)
        o.k.vigas([(*a, z - .4), (*b, z - .4)], [(*a, z + h + .4), (*b, z + h + .4)], .35, .3, N, borde, tapas=True)


def bandera(o, poli, cara, s, z, w, h, idx=None, luz=None):
    """Rótulo vertical en voladizo, perpendicular a la fachada."""
    P, Q, L, t, n = aristas_xy(poli)
    c = P[cara] + (Q[cara] - P[cara]) * s
    tt, nn = t[cara], n[cara]
    an = math.atan2(nn[1], nn[0])
    q = c + nn * (w / 2 + .9)
    e = max(.35, w * .16)
    o.k.cajas([[q[0], q[1], z - .15]], (w + .3, e, h + .3), "negro", an, base=True)
    i = o.r.randrange(32) if idx is None else idx
    for lado in (1, -1):
        g = q + tt * lado * (e / 2 + .03)
        a, b = g - nn * w / 2 * lado, g + nn * w / 2 * lado
        # orientación: u crece hacia la derecha de quien mira
        o.k.cuad((*b, z), (*a, z), (*a, z + h), (*b, z + h), "letrero_v", [[[i, 0], [i + 1, 0], [i + 1, 1], [i, 1]]])
    if o.lod == 0:
        for zz in (z + h * .12, z + h * .88):
            o.k.vigas([(*c, zz)], [(*(c + nn * 1.0), zz)], .2, .2, (0, 0, 1), "metal_sucio")
    if luz and o.lod < 2:
        g = q + nn * (w / 2 + .15)
        o.k.vigas([(*g, z)], [(*g, z + h)], e * .8, .14, (*nn, 0), luz, tapas=True)


def zocalo_tiendas(o, poli, z0=0.0, alto=6.2, ancho=6.0, caras=None):
    """Planta baja comercial: escaparates retranqueados, toldos, rótulos."""
    P, Q, L, t, n = aristas_xy(poli)
    k, d = o.k, o.d
    caras = range(len(P)) if caras is None else caras
    if o.lod == 2:
        for i in caras:
            if L[i] > 4:
                nb = max(1, round(L[i] / ancho))
                k.cuad((*P[i], z0), (*Q[i], z0), (*Q[i], z0 + alto), (*P[i], z0 + alto), "tienda",
                       [[[0, 0], [nb, 0], [nb, 1], [0, 1]]])
        return
    for i in caras:
        if L[i] < 4:
            k.cuad((*P[i], z0), (*Q[i], z0), (*Q[i], z0 + alto), (*P[i], z0 + alto), "hormigon_osc")
            continue
        nb = max(1, round(L[i] / ancho))
        w = L[i] / nb
        N, T = np.array([*n[i], 0]), np.array([*t[i], 0])
        an = math.atan2(t[i][1], t[i][0])
        prof = 1.5 if o.lod == 0 else .2
        s = np.arange(nb + 1) * w
        o0 = np.array([*P[i], z0])
        k.vigas(o0 + T * s[:, None] - N * prof, o0 + T * s[:, None] - N * prof + [0, 0, alto], .7, prof + .25, N, "panel_oscuro")
        k.vigas([o0 + [0, 0, alto - .3]], [o0 + T * L[i] + [0, 0, alto - .3]], .7, .8, N, "panel_medio", tapas=True)
        for b in range(nb):
            c = o0 + T * (b + .5) * w
            a0, a1 = c - T * w / 2 - N * prof, c + T * w / 2 - N * prof
            q = d.random()
            if q < .14:         # persiana cerrada
                k.cuad(a0, a1, a1 + [0, 0, 4.4], a0 + [0, 0, 4.4], "chapa", np.array([[[0, 0], [w, 0], [w, 4.4], [0, 4.4]]]))
            else:
                g = d.randrange(16)
                k.cuad(a0, a1, a1 + [0, 0, 4.4], a0 + [0, 0, 4.4], "tienda", [[[g, 0], [g + 1, 0], [g + 1, 1], [g, 1]]])
                if o.lod == 0:
                    x = np.linspace(.0, w, 5)[1:-1]
                    k.vigas(a0 + T * x[:, None], a0 + T * x[:, None] + [0, 0, 4.4], .10, .14, N, "negro")
                    k.vigas([a0 + [0, 0, .25], a0 + [0, 0, 3.1]], [a1 + [0, 0, .25], a1 + [0, 0, 3.1]], [[.5], [.10]], .16, N, "negro")
            if d.random() < .85:       # rótulo horizontal
                g = d.randrange(32)
                h = d.uniform(.95, 1.45)
                sw = min(w * .94, h * d.uniform(3.4, 4.4))
                e = N * d.uniform(.35, .8)
                b0, b1 = c - T * sw / 2 + e + [0, 0, 4.5], c + T * sw / 2 + e + [0, 0, 4.5]
                k.cajas([c + e * .5 + [0, 0, 4.42]], (sw + .16, float(np.linalg.norm(e)) - .04, h + .16), "negro", an, base=True)
                k.cuad(b0, b1, b1 + [0, 0, h], b0 + [0, 0, h], "letrero_h", [[[g, 0], [g + 1, 0], [g + 1, 1], [g, 1]]])
            if o.lod == 0:
                k.cuad(a0 + [0, 0, 4.4], a1 + [0, 0, 4.4], a1 + N * prof + [0, 0, 4.4], a0 + N * prof + [0, 0, 4.4], "panel_oscuro")
                k.vigas([a0 + N * .3 + [0, 0, 4.32]], [a1 + N * .3 + [0, 0, 4.32]], .12, .12, (0, 0, -1),
                        "neon_" + d.choice(["cian", "magenta", "ambar", "blanco", "violeta"]))
                if d.random() < .4:    # toldo inclinado
                    m = d.choice(["chapa_roja", "chapa", "panel_medio"])
                    f0, f1 = a0 + N * (prof + .3) + [0, 0, 3.9], a1 + N * (prof + .3) + [0, 0, 3.9]
                    k.cuad(f0 + N * 1.6 - [0, 0, .8], f1 + N * 1.6 - [0, 0, .8], f1, f0, m, np.array([[[0, 0], [w, 0], [w, 2], [0, 2]]]))
                    k.cuad(f0 + N * 1.6 - [0, 0, 1.1], f1 + N * 1.6 - [0, 0, 1.1], f1 + N * 1.6 - [0, 0, .8], f0 + N * 1.6 - [0, 0, .8], m)
                if d.random() < .3:    # farolillos
                    for g in range(d.randint(2, 4)):
                        p = c + T * d.uniform(-.4, .4) * w + N * .7 + [0, 0, 3.1]
                        k.esfera(p, .32, "neon_" + d.choice(["naranja", "rojo", "ambar"]), 8, achat=1.25)


def plataforma(o, x, y, z, w, d, ang=0.0, luz="neon_cian", grua=False):
    """Muelle suspendido para naves (referencia 1): losa, vigas y balizas."""
    k = Kit()
    k.caja(-w / 2, -d / 2, -1.6, w / 2, d / 2, 0, "panel_oscuro", base=True)
    if o.lod < 2:
        x_ = np.linspace(-w / 2 + 1, w / 2 - 1, max(3, int(w / 6)))
        k.vigas(np.column_stack([x_, x_ * 0 - d / 2, x_ * 0 - 1.6]), np.column_stack([x_, x_ * 0 + d / 2, x_ * 0 - 1.6]), .5, 1.1, (0, 0, -1), "metal_sucio", tapas=True)
        k.vigas([[-w / 2, -d / 2, .2], [w / 2, d / 2, .2]], [[w / 2, -d / 2, .2], [-w / 2, d / 2, .2]], .35, .35, [[0, -1, 0], [0, 1, 0]], luz, tapas=True)
    k.cajas([[sx * (w / 2 - .6), sy * (d / 2 - .6), 0] for sx in (-1, 1) for sy in (-1, 1)], (.5, .5, 1.1), "baliza")
    if o.lod == 0:
        n = int(w * d / 60)
        k.cajas([[o.d.uniform(-.42, .42) * w, o.d.uniform(-.42, .42) * d, 0] for _ in range(n)],
                [(o.d.uniform(1.5, 6), o.d.uniform(1.5, 3), o.d.uniform(1, 3)) for _ in range(n)], "chapa")
    if grua:
        q = Obra(1, o.lod)
        celosia(q, (0, 0, 0), (0, 0, 14), 1.8)
        celosia(q, (-9, 0, 14), (w * .7, 0, 14.5), 1.4)
        q.k.cajas([[w * .7, 0, 14]], (.8, .8, .8), "baliza")
        k.estampar(q.k, [[0, 0, 0]], o.d.uniform(-.8, .8))
    o.k.estampar(k, [[x, y, z]], ang)
