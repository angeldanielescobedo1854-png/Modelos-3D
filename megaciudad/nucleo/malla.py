"""Kit: constructor de mallas modular y vectorizado con numpy.

Un `Kit` acumula piezas (cajas, prismas, vigas, tubos, revoluciones, otros
kits estampados N veces...) y al final se vuelca de una vez a un Mesh de
Blender. Todo son cuadriláteros reales con UV y material por cara.

Convenios
    * 1 unidad = 1 metro, Z hacia arriba.
    * Los polígonos de planta van en sentido antihorario (normal hacia fuera).
    * UV de vidrio  -> unidades de CELDA (u = nº de vano, v = nº de planta).
    * UV de pantalla/letrero -> parte entera de u = casilla del atlas.
    * UV del resto  -> metros.
"""
import math

import numpy as np

_CUBO_V = np.array([[-.5, -.5, 0], [.5, -.5, 0], [.5, .5, 0], [-.5, .5, 0],
                    [-.5, -.5, 1], [.5, -.5, 1], [.5, .5, 1], [-.5, .5, 1]], float)
_CUBO_F = np.array([[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7], [4, 5, 6, 7], [3, 2, 1, 0]])
_UV01 = np.array([[0, 0], [1, 0], [1, 1], [0, 1]], float)


def _filas(x, n, d):
    a = np.asarray(x, float)
    if a.ndim == 0:
        return np.full((n, d), float(a))
    if a.ndim == 1:
        return np.broadcast_to(a, (n, d)) if len(a) == d else np.broadcast_to(a[:, None], (n, d))
    return a


def _unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


class Kit:
    def __init__(self):
        self.V, self.F, self.U, self.M, self.S = [], [], [], [], []
        self.n = 0
        self.mats = []          # nombres de material, índice = slot
        self.alias = {}         # sustituciones de material (p. ej. neón -> panel)

    # ------------------------------------------------------------- básicos
    def mat(self, nombre):
        nombre = self.alias.get(nombre, nombre)
        if nombre not in self.mats:
            self.mats.append(nombre)
        return self.mats.index(nombre)

    @property
    def caras(self):
        return sum(len(f) for f in self.F)

    def crudo(self, v, f, uv, mat, suave=False):
        """Añade vértices Nx3, caras Mx4 y UV Mx4x2 con un único material."""
        v, f = np.asarray(v, float), np.asarray(f, np.int64)
        if len(f) == 0:
            return
        self.V.append(v)
        self.F.append(f + self.n)
        self.U.append(np.asarray(uv, float).reshape(-1, 4, 2))
        self.M.append(np.full(len(f), self.mat(mat), np.int32))
        self.S.append(np.full(len(f), suave, bool))
        self.n += len(v)

    def cuad(self, p0, p1, p2, p3, mat, uv=None):
        self.crudo([p0, p1, p2, p3], [[0, 1, 2, 3]], _UV01 if uv is None else uv, mat)

    # --------------------------------------------------------------- cajas
    def cajas(self, pos, tam, mat, ang=0.0, base=False):
        """N cajas: `pos` = centro de la base, `tam` = (x, y, z), giro en Z."""
        pos = np.atleast_2d(np.asarray(pos, float))
        n = len(pos)
        if n == 0:
            return
        tam = _filas(tam, n, 3)
        ang = np.broadcast_to(np.asarray(ang, float), (n,))
        loc = _CUBO_V[None] * tam[:, None]
        c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
        v = np.stack([loc[..., 0] * c - loc[..., 1] * s, loc[..., 0] * s + loc[..., 1] * c, loc[..., 2]], -1) + pos[:, None]
        nf = 6 if base else 5
        f = _CUBO_F[None, :nf] + (np.arange(n) * 8)[:, None, None]
        x, y, z = tam[:, 0], tam[:, 1], tam[:, 2]
        dims = np.stack([np.stack([x, z], -1), np.stack([y, z], -1), np.stack([x, z], -1),
                         np.stack([y, z], -1), np.stack([x, y], -1), np.stack([x, y], -1)], 1)[:, :nf]
        des = np.stack([pos[:, 0] * .37 + pos[:, 1] * .61, pos[:, 2] + pos[:, 0] * .13], -1)[:, None, None]
        uv = _UV01[None, None] * dims[:, :, None] + des
        self.crudo(v.reshape(-1, 3), f.reshape(-1, 4), uv, mat)

    def caja(self, x0, y0, z0, x1, y1, z1, mat, base=False):
        self.cajas([[(x0 + x1) / 2, (y0 + y1) / 2, z0]], [abs(x1 - x0), abs(y1 - y0), z1 - z0], mat, base=base)

    # --------------------------------------------------------------- vigas
    def vigas(self, p0, p1, ancho, canto, normal, mat, tapas=False):
        """Barras de sección rectangular apoyadas en p0→p1 que sobresalen
        `canto` metros en la dirección `normal` (montantes, forjados, tiras)."""
        p0, p1 = np.atleast_2d(np.asarray(p0, float)), np.atleast_2d(np.asarray(p1, float))
        n = max(len(p0), len(p1))
        if n == 0:
            return
        p0, p1 = np.broadcast_to(p0, (n, 3)), np.broadcast_to(p1, (n, 3))
        N = _unit(_filas(normal, n, 3))
        d = p1 - p0
        L = np.linalg.norm(d, axis=1)
        s = _unit(np.cross(d, N)) * _filas(ancho, n, 1) / 2
        o = N * _filas(canto, n, 1)
        v = np.stack([p0 - s, p0 + s, p0 + s + o, p0 - s + o, p1 - s, p1 + s, p1 + s + o, p1 - s + o], 1)
        f = [[1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        if tapas:
            f += [[4, 5, 6, 7], [3, 2, 1, 0]]
        f = np.array(f)[None] + (np.arange(n) * 8)[:, None, None]
        w = np.broadcast_to(_filas(ancho, n, 1)[:, 0], (n,))
        uv = np.zeros((n, f.shape[1], 4, 2))
        des = (p0[:, 0] * .37 + p0[:, 1] * .61 + p0[:, 2] * .13)[:, None]
        uv[:, :3, 1, 0] = uv[:, :3, 2, 0] = w[:, None]
        uv[:, :3, 2, 1] = uv[:, :3, 3, 1] = L[:, None]
        uv[..., 1] += des[..., None]
        self.crudo(v.reshape(-1, 3), f.reshape(-1, 4), uv, mat)

    # --------------------------------------------------- prismas y lofts
    def tapa(self, anillo, mat, abajo=False):
        """Cierra un contorno convexo con número PAR de vértices."""
        a = np.asarray(anillo, float)
        n = len(a)
        f = [[0, i, i + 1, i + 2] for i in range(1, n - 2, 2)]
        if abajo:
            f = [q[::-1] for q in f]
        f = np.array(f)
        self.crudo(a, f, a[f][..., :2], mat)

    def loft(self, anillos, mat, tapa=None, base=None, suave=False, uv="m", cerrado=True):
        """Une R anillos de N puntos. uv: 'm' metros, '01' normalizado."""
        A = np.asarray(anillos, float)
        r, n, _ = A.shape
        m = n if cerrado else n - 1
        i, j = np.meshgrid(np.arange(r - 1), np.arange(m), indexing="ij")
        i, j = i.ravel(), j.ravel()
        k = (j + 1) % n
        f = np.stack([i * n + j, i * n + k, (i + 1) * n + k, (i + 1) * n + j], -1)
        if uv == "01":
            U = np.stack([np.stack([j / m, i / (r - 1)], -1), np.stack([(j + 1) / m, i / (r - 1)], -1),
                          np.stack([(j + 1) / m, (i + 1) / (r - 1)], -1), np.stack([j / m, (i + 1) / (r - 1)], -1)], 1)
        else:
            seg = np.linalg.norm(np.roll(A, -1, 1) - A, axis=2).max(0)
            us = np.concatenate([[0], np.cumsum(seg)])
            vs = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=2).max(1))])
            U = np.stack([np.stack([us[j], vs[i]], -1), np.stack([us[j + 1], vs[i]], -1),
                          np.stack([us[j + 1], vs[i + 1]], -1), np.stack([us[j], vs[i + 1]], -1)], 1)
        self.crudo(A.reshape(-1, 3), f, U, mat, suave)
        if tapa:
            self.tapa(A[-1], tapa)
        if base:
            self.tapa(A[0], base, True)

    def prisma(self, poli, z0, z1, mat, tapa=None, escala=1.0, giro=0.0):
        P = np.asarray(poli, float)
        c = P.mean(0)
        Q = girar((P - c) * escala, giro) + c
        self.loft([con_z(P, z0), con_z(Q, z1)], mat, tapa=tapa)

    def revolucion(self, perfil, mat, lados=16, centro=(0, 0, 0), tapa=None, suave=True, uv="m"):
        """perfil = [(radio, z), ...]"""
        a = np.arange(lados) / lados * 2 * math.pi
        an = np.stack([np.cos(a), np.sin(a)], -1)
        c = np.asarray(centro, float)
        self.loft([np.column_stack([an * max(r, 1e-3), np.full(lados, z)]) + c for r, z in perfil], mat, tapa=tapa,
                  suave=suave, uv=uv)

    def cilindro(self, x, y, z0, z1, r, mat, lados=12, r1=None, tapa=None):
        self.revolucion([(r, z0), (r if r1 is None else r1, z1)], mat, lados, (x, y, 0), tapa=tapa or mat)

    def esfera(self, c, r, mat, lados=16, mitad=False, achat=1.0):
        t = np.linspace(0 if mitad else -math.pi / 2, math.pi / 2, max(4, lados // 2))
        self.revolucion([(math.cos(k) * r, math.sin(k) * r * achat) for k in t], mat, lados, c)

    def toro(self, c, R, r, mat, lados=32, sec=6, eje="z"):
        a = np.arange(lados + 1) / lados * 2 * math.pi
        b = np.arange(sec) / sec * 2 * math.pi
        an = []
        for t in a:
            rr = R + np.cos(b) * r
            q = np.stack([rr * math.cos(t), rr * math.sin(t), np.sin(b) * r], -1)
            if eje == "x":
                q = q[:, [2, 0, 1]]
            elif eje == "y":
                q = q[:, [1, 2, 0]]
            an.append(q + np.asarray(c, float))
        self.loft(an[::-1], mat, suave=True)

    def tubo(self, puntos, r, mat, lados=6, suave=True, uv="m"):
        """Tubo a lo largo de una polilínea. `r` escalar o por punto."""
        P = np.asarray(puntos, float)
        n = len(P)
        T = _unit(np.gradient(P, axis=0))
        ref = np.array([0, 0, 1.0]) if abs(T[0][2]) < .9 else np.array([1.0, 0, 0])
        N = _unit(np.cross(T[0], ref))
        b = np.arange(lados) / lados * 2 * math.pi
        rr = np.broadcast_to(np.asarray(r, float), (n,))
        an = []
        for i in range(n):
            N = _unit(N - T[i] * np.dot(N, T[i]))
            B = np.cross(T[i], N)
            an.append(P[i] + rr[i] * (np.cos(b)[:, None] * N + np.sin(b)[:, None] * B))
        self.loft(an, mat, suave=suave, uv=uv)

    # ------------------------------------------------------------ módulos
    def consolidar(self):
        if len(self.V) > 1:
            self.V, self.F, self.U = [np.concatenate(self.V)], [np.concatenate(self.F)], [np.concatenate(self.U)]
            self.M, self.S = [np.concatenate(self.M)], [np.concatenate(self.S)]
        return self

    def estampar(self, otro, pos, ang=0.0, esc=1.0):
        """Copia `otro` en N posiciones (con giro Z y escala): modelado modular."""
        pos = np.atleast_2d(np.asarray(pos, float))
        n = len(pos)
        if n == 0 or not otro.V:
            return
        otro.consolidar()
        V, F, U, M, S = otro.V[0], otro.F[0], otro.U[0], otro.M[0], otro.S[0]
        ang = np.broadcast_to(np.asarray(ang, float), (n,))
        esc = _filas(esc, n, 3)
        loc = V[None] * esc[:, None]
        c, s = np.cos(ang)[:, None], np.sin(ang)[:, None]
        v = np.stack([loc[..., 0] * c - loc[..., 1] * s, loc[..., 0] * s + loc[..., 1] * c, loc[..., 2]], -1) + pos[:, None]
        remap = np.array([self.mat(m) for m in otro.mats], np.int32)
        self.V.append(v.reshape(-1, 3))
        self.F.append((F[None] + (np.arange(n) * len(V))[:, None, None]).reshape(-1, 4) + self.n)
        self.U.append(np.tile(U, (n, 1, 1)))
        self.M.append(np.tile(remap[M], n))
        self.S.append(np.tile(S, n))
        self.n += n * len(V)

    # ------------------------------------------------------------- salida
    def a_mesh(self, nombre):
        import bpy
        from ..materiales.biblioteca import material
        me = bpy.data.meshes.new(nombre)
        if not self.V:
            return me
        self.consolidar()
        V, F, U, M, S = self.V[0], self.F[0], self.U[0], self.M[0], self.S[0]
        me.vertices.add(len(V))
        me.vertices.foreach_set("co", V.astype(np.float32).ravel())
        me.loops.add(len(F) * 4)
        me.loops.foreach_set("vertex_index", F.astype(np.int32).ravel())
        me.polygons.add(len(F))
        me.polygons.foreach_set("loop_start", (np.arange(len(F)) * 4).astype(np.int32))
        me.polygons.foreach_set("material_index", M)
        me.polygons.foreach_set("use_smooth", S)
        uv = me.uv_layers.new(name="UVMap", do_init=False)
        uv.data.foreach_set("uv", U.astype(np.float32).ravel())
        for m in self.mats:
            me.materials.append(material(m))
        me.update(calc_edges=True)
        return me

    def a_objeto(self, nombre, coleccion=None, loc=(0, 0, 0)):
        import bpy
        ob = bpy.data.objects.new(nombre, self.a_mesh(nombre))
        ob.location = loc
        if coleccion is not None:
            coleccion.objects.link(ob)
        return ob


# ------------------------------------------------------------ polígonos 2D
def girar(P, a):
    P = np.asarray(P, float)
    c, s = math.cos(a), math.sin(a)
    return np.stack([P[..., 0] * c - P[..., 1] * s, P[..., 0] * s + P[..., 1] * c], -1)


def con_z(P, z):
    P = np.asarray(P, float)
    return np.column_stack([P, np.full(len(P), float(z))])


def rect(w, d, cx=0.0, cy=0.0):
    return np.array([[cx - w / 2, cy - d / 2], [cx + w / 2, cy - d / 2], [cx + w / 2, cy + d / 2], [cx - w / 2, cy + d / 2]])


def chaflan(w, d, c, cx=0.0, cy=0.0):
    """Rectángulo con esquinas achaflanadas (8 vértices)."""
    x, y = w / 2, d / 2
    return np.array([[-x + c, -y], [x - c, -y], [x, -y + c], [x, y - c], [x - c, y], [-x + c, y], [-x, y - c], [-x, -y + c]]) + (cx, cy)


def regular(n, r, fase=0.0, cx=0.0, cy=0.0):
    a = np.arange(n) / n * 2 * math.pi + fase
    return np.stack([np.cos(a) * r + cx, np.sin(a) * r + cy], -1)
