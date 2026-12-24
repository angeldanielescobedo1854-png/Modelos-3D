"""Trazado urbano: distritos, callejero deformado, río, manzanas y parcelas.

El callejero se genera como una partición recursiva en coordenadas rectas y
después se curva con `deforma`, lo que da avenidas sinuosas y una ciudad
continua, sin costuras entre distritos."""
import math
import random

import numpy as np

from . import config as C

(_A1, _L1, _F1), (_A2, _L2, _F2) = C.DEFORMACION


def deforma(x, y):
    """Coordenadas rectas -> mundo."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    return (x + _A1 * np.sin(2 * np.pi * y / _L1 + _F1) - _A1 * math.sin(_F1),
            y + _A2 * np.sin(2 * np.pi * x / _L2 + _F2) - _A2 * math.sin(_F2))


def giro(x, y):
    """Orientación local media de la trama deformada."""
    ax = _A2 * 2 * math.pi / _L2 * math.cos(2 * math.pi * x / _L2 + _F2)     # dy/dx
    ay = _A1 * 2 * math.pi / _L1 * math.cos(2 * math.pi * y / _L1 + _F1)     # dx/dy
    return (math.atan(ax) - math.atan(ay)) / 2


def dist_rio(X, Y):
    """Distancia aproximada al eje del río (mundo)."""
    X, Y = np.asarray(X, float), np.asarray(Y, float)
    p = (C.rio_y(X + 5) - C.rio_y(X - 5)) / 10
    return np.abs(Y - C.rio_y(X)) / np.sqrt(1 + p * p)


def _ruido(X, Y):
    return math.sin(X * .0031 + 1.3) * math.cos(Y * .0027 - .4) + .5 * math.sin(X * .0073 - Y * .0061)


def distrito(X, Y):
    """Distrito al que pertenece un punto (bordes irregulares)."""
    n = _ruido(X, Y) * .10
    mejor, val = "residencial", 1.12
    for k, d in C.DISTRITOS.items():
        q = math.hypot(X - d["centro"][0], Y - d["centro"][1]) / d["radio"] + n
        if k == "acuatico" and Y > C.rio_y(X):
            continue
        if q < val:
            mejor, val = k, q
    return mejor


# focos secundarios de altura en la periferia (skyline en profundidad)
FOCOS = [(-3500, 2700, 700, 520), (3800, 2500, 800, 620), (-4000, -1500, 700, 480), (3700, -3300, 800, 420), (300, 4300, 900, 680),
         (-1900, -3900, 700, 380)]


def corredor(X, Y):
    """Altura máxima si el punto cae en un corredor visual; si no, None."""
    for (x0, y0), (x1, y1), a, b, h in C.CORREDORES:
        dx, dy = x1 - x0, y1 - y0
        L2 = dx * dx + dy * dy
        t = ((X - x0) * dx + (Y - y0) * dy) / L2
        if -.12 < t < 1 and abs((X - x0) * dy - (Y - y0) * dx) / math.sqrt(L2) < a + (b - a) * max(t, 0):
            return h
    return None


def altura_objetivo(dist, X, Y, R):
    d = C.DISTRITOS[dist]
    r = math.hypot(X, Y)
    a, b = d["alt"]
    if r > C.RADIO_CIUDAD * .95:
        h = R.uniform(50, 190)
        for fx, fy, fr, fh in FOCOS:
            h += fh * math.exp(-((X - fx) ** 2 + (Y - fy) ** 2) / fr ** 2) * R.uniform(.45, 1.1)
        return h
    q = math.hypot(X - d["centro"][0], Y - d["centro"][1]) / d["radio"]
    c = math.exp(-(q * 1.05) ** 2)
    h = a + (b - a) * (.20 + .80 * c) * R.random() ** (1.25 - .55 * c)
    if dist == "residencial" and r < 1700:      # colchón urbano junto al centro
        h *= 1.15
    return h


class Celda:
    """Rectángulo del callejero con el semiancho de calle de cada lado."""
    __slots__ = ("x0", "y0", "x1", "y1", "m", "dist", "X", "Y", "rio")

    def __init__(self, x0, y0, x1, y1, m):
        self.x0, self.y0, self.x1, self.y1, self.m = x0, y0, x1, y1, m
        X, Y = deforma((x0 + x1) / 2, (y0 + y1) / 2)
        self.X, self.Y = float(X), float(Y)

    def manzana(self):
        l, r, b, t = self.m
        return self.x0 + l, self.y0 + b, self.x1 - r, self.y1 - t


class Parcela:
    __slots__ = ("x", "y", "w", "d", "ang", "dist", "alt", "r", "celda")


class Trazado:
    def __init__(self, reservas=()):
        self.R = random.Random(C.SEMILLA)
        self.reservas = list(reservas)      # (X, Y, radio) sin edificar
        self.celdas, self.parcelas = [], []
        lim = C.RADIO_PERIFERIA + 300
        self.av_x, self.av_y = self._avenidas(lim), self._avenidas(lim)
        for x0, x1 in zip(self.av_x[:-1], self.av_x[1:]):
            for y0, y1 in zip(self.av_y[:-1], self.av_y[1:]):
                self._parte(x0, y0, x1, y1, [C.AVENIDA / 2] * 4, 0)
        for c in self.celdas:
            self._parcela(c)

    def _avenidas(self, lim):
        a = [0.0]
        while a[-1] < lim:
            a.append(a[-1] + self.R.uniform(*C.PASO_AVENIDA))
        b = [0.0]
        while b[-1] > -lim:
            b.append(b[-1] - self.R.uniform(*C.PASO_AVENIDA))
        return sorted(set(a + b))

    def _parte(self, x0, y0, x1, y1, m, nivel):
        X, Y = deforma((x0 + x1) / 2, (y0 + y1) / 2)
        r = math.hypot(X, Y)
        if r > C.RADIO_PERIFERIA + 350:
            return
        dist = distrito(X, Y)
        mn, mx = C.DISTRITOS[dist]["manzana"]
        if r > C.RADIO_CIUDAD:
            mx *= 1.7
        w, d = x1 - x0 - m[0] - m[1], y1 - y0 - m[2] - m[3]
        if max(w, d) <= mx * 1.12:
            c = Celda(x0, y0, x1, y1, m)
            c.dist = dist
            hx, hy = np.meshgrid([x0, (x0 + x1) / 2, x1], [y0, (y0 + y1) / 2, y1])
            c.rio = float(dist_rio(*deforma(hx, hy)).min())
            self.celdas.append(c)
            return
        s = C.CALLES[min(nivel // 2, len(C.CALLES) - 1)] / 2
        t = self.R.uniform(.38, .62)
        if w > d:
            q = x0 + m[0] + w * t
            self._parte(x0, y0, q, y1, [m[0], s, m[2], m[3]], nivel + 1)
            self._parte(q, y0, x1, y1, [s, m[1], m[2], m[3]], nivel + 1)
        else:
            q = y0 + m[2] + d * t
            self._parte(x0, y0, x1, q, [m[0], m[1], m[2], s], nivel + 1)
            self._parte(x0, q, x1, y1, [m[0], m[1], s, m[3]], nivel + 1)

    # ------------------------------------------------------------ parcelas
    LOTE = {"financiero": 98, "comercial": 62, "residencial": 66, "industrial": 118, "tecnologico": 104, "acuatico": 70}

    def _parcela(self, c):
        x0, y0, x1, y1 = c.manzana()
        r = math.hypot(c.X, c.Y)
        ac = 3.5 if r < C.RADIO_CIUDAD else 1.0       # acera
        x0, y0, x1, y1 = x0 + ac, y0 + ac, x1 - ac, y1 - ac
        w, d = x1 - x0, y1 - y0
        if min(w, d) < 16:
            return
        lim = self.LOTE[c.dist] * (1.35 if r > C.RADIO_CIUDAD else 1)
        # algunas manzanas financieras se reservan enteras para colosos
        if c.dist == "financiero" and min(w, d) > 100 and self.R.random() < .30:
            lim = 400
        if c.dist == "tecnologico" and min(w, d) > 112 and self.R.random() < .35:
            lim = 400
        self._lotes(c, x0, y0, x1, y1, lim, r)

    def _lotes(self, c, x0, y0, x1, y1, lim, r):
        w, d = x1 - x0, y1 - y0
        if max(w, d) > lim and max(w, d) > 44:
            g = self.R.choice([1.0, 2.0, 3.0, 5.0])
            t = self.R.uniform(.40, .60)
            if w > d:
                q = x0 + w * t
                self._lotes(c, x0, y0, q - g / 2, y1, lim, r)
                self._lotes(c, q + g / 2, y0, x1, y1, lim, r)
            else:
                q = y0 + d * t
                self._lotes(c, x0, y0, x1, q - g / 2, lim, r)
                self._lotes(c, x0, q + g / 2, x1, y1, lim, r)
            return
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        X, Y = map(float, deforma(cx, cy))
        if dist_rio(X, Y) < C.RIO_SEMIANCHO + 26 + math.hypot(w, d) * .42:
            return
        for rx, ry, rr in self.reservas:
            if math.hypot(X - rx, Y - ry) < rr + max(w, d) * .45:
                return
        if r > C.RADIO_CIUDAD and self.R.random() < .22 * (r - C.RADIO_CIUDAD) / (C.RADIO_PERIFERIA - C.RADIO_CIUDAD):
            return
        p = Parcela()
        p.x, p.y, p.w, p.d, p.ang, p.dist, p.r, p.celda = X, Y, w, d, giro(cx, cy), c.dist, math.hypot(X, Y), c
        p.alt = altura_objetivo(c.dist, X, Y, self.R)
        h = corredor(X, Y)
        if h:       # bajo el eje visual: tejido comercial de media altura
            p.alt, p.dist = min(p.alt, h * self.R.uniform(.45, 1)), "comercial"
        self.parcelas.append(p)


# ------------------------------------------------------ elección de edificio
def elegir(cat, p, R):
    """Prototipo, giro y escala para una parcela."""
    if p.r > C.RADIO_CIUDAD:
        gr = [("residencial", 1.0), ("comercial", .35), ("financiero", 1.1 if p.alt > 240 else .15)]
        if p.dist in ("industrial", "tecnologico"):
            gr = [(p.dist, 1.0), ("residencial", .6), ("financiero", .8 if p.alt > 240 else .1)]
    else:
        gr = [(p.dist, 1.0)]
        if p.dist == "comercial":
            gr += [("residencial", .22), ("financiero", .12)]
        elif p.dist == "residencial":
            gr += [("comercial", .30), ("financiero", .10)]
        elif p.dist == "acuatico":
            gr += [("comercial", .10)]
        elif p.dist == "tecnologico":
            gr += [("financiero", .20)]
        elif p.dist == "industrial":
            gr += [("residencial", .10)]
    op, pe = [], []
    for d, g in gr:
        for q in cat[d]:
            for rot in (0, 1):
                bw, bd = q.base if not rot else q.base[::-1]
                sx, sy = p.w / bw, p.d / bd
                m = min(sx, sy)
                if m < .62:
                    continue
                sx, sy = min(sx, m * 1.3, 1.45), min(sy, m * 1.3, 1.45)
                cubre = sx * bw * sy * bd / (p.w * p.d)
                e = math.log(max(q.alto, 10) / max(p.alt, 10)) / .55
                op.append((q, rot, sx, sy))
                pe.append(g * q.peso * cubre ** 2.5 * math.exp(-e * e) + 1e-9 * cubre)
    if not op:
        return None
    q, rot, sx, sy = R.choices(op, pe)[0]
    sz = min(1.35, max(.72, p.alt / max(q.alto, 1))) * R.uniform(.94, 1.06)
    if rot:
        sx, sy = sy, sx         # la escala se aplica en ejes del prototipo
    return q, p.ang + (math.pi / 2 if rot else 0) + (math.pi if R.random() < .5 else 0), (sx, sy, sz)
