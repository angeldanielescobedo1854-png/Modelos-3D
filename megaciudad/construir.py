"""Orquestador: monta la megaciudad completa en la escena activa."""
import math
import random
import time

import bpy
import numpy as np
from mathutils import Vector

from . import config as C
from .edificios import catalogo, hitos
from .escena import ambiente, camaras, lod
from .infraestructura import suelo, vias
from .materiales import grupos
from .nucleo.geonodos import dispersar, trafico
from .nucleo.malla import Kit
from .trazado import Trazado, deforma, dist_rio, distrito, elegir, giro
from .vida import calle, hologramas, vehiculos

S = C.RIO_SEMIANCHO


class Reloj:
    def __init__(self):
        self.t0 = self.t = time.time()

    def __call__(self, txt):
        t = time.time()
        print(f"[megaciudad] {txt:<46s} {t - self.t:6.1f} s")
        self.t = t


def _coleccion(nombre, padre):
    c = bpy.data.collections.new(nombre)
    padre.children.link(c)
    return c


# hitos en coordenadas de mundo: (x, y, radio reservado)
def reservas():
    d = lambda x, y: tuple(map(float, deforma(x, y)))
    return {"nexo": (*d(215, 285), 92), "nudo": (*d(0, 0), 84), "catedral": (*d(-1214, -78), 50), "muelle": (*C.MUELLE[:2], 74), "monolito": (-23, -335, 36), "astilleros": (52, -482, 62), "planeta": (*d(-609, 0), 40)}


def construir(calidad="media", gente=True):
    q = C.CALIDAD[calidad]
    reloj = Reloj()
    esc = bpy.context.scene
    raiz = _coleccion("MEGACIUDAD", esc.collection)
    cols = {n: _coleccion(n, raiz) for n in ("01_Edificios", "02_Infraestructura", "03_Hitos", "04_Trafico", "05_Calle", "06_Hologramas", "07_Luces",
                                            "08_Camaras", "99_Biblioteca")}
    grupos.crear()
    ambiente.cielo(esc)
    ambiente.luna(esc, cols["07_Luces"])
    ambiente.motor(esc, calidad)
    ambiente.compositor(esc)
    cams = camaras.crear(esc, cols["08_Camaras"])
    _, ruta = camaras.recorrido(esc, cols["08_Camaras"])
    _, ruta2 = camaras.recorrido(esc, cols["08_Camaras"], 1, 960, "CAM_9_Recorrido", camaras.puntos_ciudad(), .5)
    focos = [tuple(c.location) for c in cams.values()] + ruta + ruta2
    reloj("atmósfera, render y cámaras")

    rv = reservas()
    tz = Trazado(rv.values())
    reloj(f"trazado: {len(tz.celdas)} manzanas, {len(tz.parcelas)} parcelas")
    cat = catalogo.construir(q["variantes"])
    reloj(f"catálogo: {sum(map(len, cat.values()))} prototipos")

    edif = edificios(tz, cat, cols, focos)
    reloj(f"edificios: {len(edif)} en el núcleo + periferia")

    suelo.terreno(tz, cols["02_Infraestructura"])
    suelo.marcas(tz, cols["02_Infraestructura"])
    suelo.agua(cols["02_Infraestructura"])
    suelo.paseos(cols["02_Infraestructura"])
    reloj("suelo, río y canales")
    carr = vias.red_autopistas(tz, cols["02_Infraestructura"])
    vagones = vias.monorrail(tz, cols["02_Infraestructura"])
    centros = vias.pasarelas(edif, cols["02_Infraestructura"])
    reloj(f"autopistas, monorraíl y {len(centros)} pasarelas")

    _hitos(cols, rv, edif)
    reloj("hitos y rótulos 3D")

    bib = {**vehiculos.bibliotecas(cols["99_Biblioteca"]), **calle.bibliotecas(cols["99_Biblioteca"])}
    _trafico(tz, bib, cols["04_Trafico"], carr, vagones, q["trafico"])
    reloj("tráfico terrestre, aéreo, ferroviario y fluvial")
    _calle(tz, bib, cols["05_Calle"], q["gente"] if gente else 0)
    reloj("mobiliario, peatones y vapor")
    _hologramas(tz, cols, edif)
    reloj("hologramas y haces")

    vl = bpy.context.view_layer.layer_collection.children["MEGACIUDAD"].children
    vl["99_Biblioteca"].exclude = True
    informe(cat, edif)
    print(f"[megaciudad] TOTAL {time.time() - reloj.t0:.1f} s")
    return cams


# ---------------------------------------------------------------- edificios
def edificios(tz, cat, cols, focos):
    R = random.Random(C.SEMILLA + 1)
    sub = {d: _coleccion(f"Distrito_{d.capitalize()}", cols["01_Edificios"]) for d in C.DISTRITOS}
    nuc, per = [], []
    for p in tz.parcelas:
        s = elegir(cat, p, R)
        if s is None:
            continue
        (nuc if p.r < C.RADIO_CIUDAD else per).append((p, *s))
    P = np.array([(p.x, p.y, pr.alto * e[2] * .45) for p, pr, a, e in nuc])
    N = lod.niveles(P, focos)
    edif = []
    for i, ((p, pr, a, e), l) in enumerate(zip(nuc, N)):
        l = int(l)
        ob = bpy.data.objects.new(f"{pr.tipo}_{i:05d}", pr.malla(l))
        z = .25 if p.dist == "acuatico" else .22
        ob.location, ob.rotation_euler, ob.scale = (p.x, p.y, z), (0, 0, a), e
        ob["prototipo"], ob["alto"] = pr.nombre, float(pr.alto * e[2])
        sub[p.dist].objects.link(ob)
        edif.append(dict(x=p.x, y=p.y, w=pr.base[0] * e[0], d=pr.base[1] * e[1], ang=a, alto=pr.alto * e[2], tipo=pr.tipo, dist=p.dist, r=p.r,
                         rotulo=pr.rotulo, esc=e, lod=l))
    # periferia: nube de puntos con instancias LOD2 (miles de torres, un objeto)
    bib = _coleccion("BIB_Periferia", cols["99_Biblioteca"])
    usados = sorted({pr.nombre: pr for _, pr, _, _ in per}.values(), key=lambda x: x.nombre)
    for pr in usados:
        bib.objects.link(bpy.data.objects.new(f"PER_{pr.nombre}", pr.malla(2)))
    ix = {pr.nombre: i for i, pr in enumerate(usados)}
    if per:
        dispersar("Periferia", [(p.x, p.y, 0) for p, *_ in per], bib, cols["01_Edificios"], [a for _, _, a, _ in per], [e for *_, e in per],
                  [ix[pr.nombre] for _, pr, _, _ in per])
    print(f"[megaciudad]   LOD0={int((N == 0).sum())} LOD1={int((N == 1).sum())} LOD2={int((N == 2).sum())} periferia={len(per)}")
    return edif


def _hitos(cols, rv, edif):
    c = cols["03_Hitos"]
    x, y, _ = rv["nexo"]
    hitos.aguja_nexo().a_objeto("Aguja_Nexo", c, (x, y, .2))
    x, y, _ = rv["catedral"]
    ob = hitos.catedral().a_objeto("Catedral", c, (x, y, .1))
    ob.rotation_euler[2] = g = giro(-1214, -78)
    # proyectores arquitectónicos al pie de la fachada y en los flancos
    for i, (dx, dy, tx, ty, tz_, luz, w) in enumerate(((-17, -58, -11, -31, 48, (.62, .16, 1.0), 5.5e5), (17, -58, 11, -31, 48, (.62, .16, 1.0), 5.5e5), (0, -52, 0, -31, 30, (1.0, .22, .55), 2.2e5),
                                                       (-46, -20, -14, 0, 34, (.08, .62, 1.0), 3.2e5), (46, -20, 14, 0, 34, (.08, .62, 1.0), 3.2e5))):
        L = bpy.data.lights.new(f"Proyector_Catedral_{i}", "SPOT")
        L.color, L.energy, L.spot_size, L.spot_blend, L.shadow_soft_size = luz, w, 1.05, .6, .5
        p = bpy.data.objects.new(L.name, L)
        rot = lambda a, b: (x + a * math.cos(g) - b * math.sin(g), y + a * math.sin(g) + b * math.cos(g))
        p.location = (*rot(dx, dy), 2.5)
        p.rotation_euler = (Vector((*rot(tx, ty), tz_)) - p.location).to_track_quat("-Z", "Y").to_euler()
        cols["07_Luces"].objects.link(p)
    x, y, _ = rv["nudo"]
    hitos.nudo(27, 48).a_objeto("Nudo_Helicoidal", c, (x, y, 0))
    ob = hitos.panel_cenital().a_objeto("Panel_Cenital", c, (84, -131, 590))
    ob.rotation_euler[2] = C.MUELLE[3]
    ob = hitos.muelle_mirador().a_objeto("Muelle_Mirador", c, C.MUELLE[:3])
    ob.rotation_euler[2] = C.MUELLE[3]
    for n, f, g in (("monolito", hitos.monolito, .12), ("astilleros", hitos.torre_astilleros, C.MUELLE[3] + .25)):
        x, y, _ = rv[n]
        f().a_objeto(n.capitalize(), c, (x, y, .2)).rotation_euler[2] = g
    # rótulos corpóreos sobre cubiertas comerciales
    R = random.Random(C.SEMILLA + 3)
    rot = hitos.rotulos_3d()
    n = 0
    for e in edif:
        if not e["rotulo"] or R.random() > .30 or e["r"] > 2700:
            continue
        me, ba, w = rot[n % len(rot)]
        z, W, D = e["rotulo"]
        f = min(1.6, W * e["esc"][0] * .86 / w)
        a = e["ang"]
        dy = -D * e["esc"][1] / 2 + 1.2
        for m, s in ((me, ""), (ba, "_bastidor")):
            ob = bpy.data.objects.new(f"Rotulo_{n:03d}{s}", m)
            ob.location = (e["x"] - math.sin(a) * dy, e["y"] + math.cos(a) * dy, z * e["esc"][2] + 3.2 * f)
            ob.rotation_euler, ob.scale = (0, 0, a), (f, f, f)
            c.objects.link(ob)
        n += 1


# ------------------------------------------------------------------ tráfico
def _tramos(P, ok, minimo=6):
    """Divide una polilínea en los tramos donde `ok` es cierto."""
    sal, i = [], 0
    while i < len(P):
        if ok[i]:
            j = i
            while j < len(P) and ok[j]:
                j += 1
            if j - i >= minimo:
                sal.append(P[i:j])
            i = j
        i += 1
    return sal


def _trafico(tz, bib, col, carr, vagones, f):
    R = random.Random(C.SEMILLA + 9)
    suelo_, aire, alto, canal, bajo = [], [], [], [], []
    for eje, L in ((0, tz.av_x), (1, tz.av_y)):
        for a in L:
            if abs(a) > 2700:
                continue
            for lado in (-8.7, -5.2, 5.2, 8.7):
                P = vias.polilinea(eje, a, -2700, 2700, .05, 24, lado)
                di = np.array([distrito(*p[:2]) for p in P])
                rio = dist_rio(P[:, 0], P[:, 1])
                ok = (di != "acuatico") & (rio > S + 45)
                if eje == 0 and abs(a - vias.cercana(tz.av_x, -1214)) < 1:
                    t = np.arange(len(P)) * 24 - 2700
                    ok &= (t < -145) | (t > 60)
                if abs(a) < 1:
                    ok &= np.hypot(P[:, 0], P[:, 1]) > 100
                for T in _tramos(P, ok):
                    suelo_.append(T if lado * (1 if eje == 0 else -1) > 0 else T[::-1])
                if abs(lado) < 6:
                    for T in _tramos(P, (di == "acuatico") & (rio > S), 5):
                        T = T.copy()
                        T[:, 2] = C.NIVEL_AGUA
                        canal.append(T if lado > 0 else T[::-1])
            zs = R.sample([148, 178, 212, 250, 296, 350, 420], 3)
            for z in zs:
                for s in (-1, 1):
                    P = vias.polilinea(eje, a, -3100, 3100, z + s * 5, 40, s * 9)
                    P[:, 2] += 14 * np.sin(np.arange(len(P)) * .11 + z)
                    aire.append(P if s > 0 else P[::-1])
    for s, z in ((-40, 52), (40, 66), (-10, 112), (25, 150)):
        E = suelo.eje_rio(-3000, 3000, 40, s)
        P = np.column_stack([E, z + 8 * np.sin(np.arange(len(E)) * .1)])
        aire.append(P if s > 0 else P[::-1])
    for i in range(9):          # rutas altas que cruzan la ciudad
        a = R.uniform(0, math.pi)
        o = R.uniform(-1500, 1500)
        t = np.linspace(-3400, 3400, 60)
        P = np.column_stack([np.cos(a) * t - np.sin(a) * o, np.sin(a) * t + np.cos(a) * o + 180 * np.sin(t / 900), 1010 + i * 34 + 0 * t])
        alto.append(P if i % 2 else P[::-1])
    # carril bajo sobre la avenida comercial que remonta por encima de la catedral
    a = vias.cercana(tz.av_x, -1214)
    for s in (-1, 1):
        for z in (17, 27, 39):
            P = vias.polilinea(0, a, -900, 700, z, 20, s * (5 + z * .12))
            t = np.arange(len(P)) * 20 - 900
            P[:, 2] += 105 * np.cos(np.clip((t + 60) / 420, -1, 1) * math.pi / 2) ** 2
            bajo.append(P if s > 0 else P[::-1])
    T = trafico
    T("Trafico_Bajo", bajo, bib["autos"], col, 150, 16, 1.5, 2, (1.0, 1.15), 14)
    T("Trafico_Calles", suelo_, bib["autos"], col, 5200 * f, 13, .3, 0, (.95, 1.0), 1)
    T("Trafico_Autopistas", carr["rapido"], bib["autos"], col, 5200 * f, 34, .3, 0, (1.0, 1.1), 2)
    T("Trafico_Autopistas_Pesado", carr["rapido"], bib["pesados"], col, 260 * f, 26, .2, 0, (.55, .6), 3)
    T("Trafico_Aereo", aire, bib["autos"], col, 5200 * f, 38, 7, 8, (1.3, 2.1), 4)
    T("Trafico_Aereo_Pesado", aire, bib["pesados"], col, 620 * f, 24, 6, 8, (1.0, 1.6), 5)
    T("Trafico_Alta_Cota", alto, bib["pesados"], col, 70 * f, 30, 60, 26, (.9, 1.5), 6)
    T("Trenes", vagones, bib["trenes"], col, 34, 32, 0, 0, (1, 1), 7)
    k = [np.column_stack([np.cos(t) * r + x, np.sin(t) * r + y, 0 * t + z]) for x, y, r, z in ((-1300, 150, 420, 400), (60, -780, 520, 300), (1250, 700, 480, 520),
                                                                                    (-350, -1650, 420, 260), (120, 420, 760, 640)) for t in [np.linspace(0, 2 * math.pi, 80)]]
    T("Dirigibles", k, bib["dirigibles"], col, 9, 7, 0, 20, (.75, 1.1), 12)
    E = [np.column_stack([suelo.eje_rio(-3000, 3000, 30, s), np.full(201, C.NIVEL_AGUA)]) for s in (-62, -30, 34, 66)]
    T("Barcos_Rio", [e if i % 2 else e[::-1] for i, e in enumerate(E)], bib["barcos"], col, 92 * f, 6, 9, 0, (1, 1.25), 8)
    if canal:
        T("Barcos_Canales", canal, bib["barcos"], col, 110 * f, 3, 2, 0, (.75, .9), 15)
    dr = [P + [0, 0, -30] for P in aire[::3]]
    T("Drones", dr, bib["drones"], col, 2600 * f, 11, 17, 34, (.9, 2.2), 10)
    c0 = deforma(-1206, -210)
    t = np.linspace(0, 2 * math.pi, 40)
    T("Drones_Calle", [np.column_stack([c0[0] + np.cos(t) * 9 + 1, c0[1] + 42 + np.sin(t) * 55, 9 + 4 * np.sin(t * 2 + q)]) for q in range(3)], bib["drones"], col, 26, 4, 3, 5, (.8, 1.3), 11)


# -------------------------------------------------------------------- calle
def _calle(tz, bib, col, f):
    R = np.random.default_rng(C.SEMILLA + 4)
    far, gen, mob, sem, vap = [], [], [], [], []
    for c in tz.celdas:
        r = math.hypot(c.X, c.Y)
        if r > 2700 or c.rio < S + 50:
            continue
        x0, y0, x1, y1 = c.manzana()
        L = [x1 - x0, y1 - y0, x1 - x0, y1 - y0]
        a0 = giro((x0 + x1) / 2, (y0 + y1) / 2)
        z = .25 if c.dist == "acuatico" else .22
        act = {"comercial": 1.0, "financiero": .65, "acuatico": .5, "tecnologico": .35, "residencial": .28, "industrial": .10}[c.dist]
        heroe = math.hypot(c.x0 + 1214, c.y0 + 150) < 330

        def borde(lado, s, d):
            """Punto a `d` metros hacia dentro del bordillo."""
            if lado == 0: return x0 + s, y0 + d
            if lado == 1: return x1 - d, y0 + s
            if lado == 2: return x1 - s, y1 - d
            return x0 + d, y1 - s

        for l in range(4):
            for s in np.arange(9, L[l] - 6, 30.0):
                X, Y = deforma(*borde(l, s, .55))
                far.append((X, Y, z, a0 + l * math.pi / 2, 1.0, int(c.dist in ("acuatico", "tecnologico"))))
            n = R.poisson(L[l] * act * (.42 if heroe else .15) * f)
            for s, d in zip(R.uniform(1, L[l] - 1, n), R.uniform(.9, 3.0, n)):
                X, Y = deforma(*borde(l, s, d))
                gen.append((X, Y, z, a0 + l * math.pi / 2 + R.choice([-1, 1]) * math.pi / 2 + R.normal(0, .35), R.uniform(.92, 1.08), R.integers(6)))
            n = R.poisson(L[l] * act * (.075 if heroe else .04))
            for s in R.uniform(4, L[l] - 4, n):
                X, Y = deforma(*borde(l, s, 1.3))
                t = int(R.choice([0, 2, 3, 4, 5, 6, 7, 8], p=[.22, .12, .12, .14, .12, .10, .09, .09]))
                g = a0 + l * math.pi / 2 + (0 if t in (0, 4, 5) else math.pi if t in (2, 3) else math.pi / 2)
                mob.append((X, Y, z, g, 1.0, t))
            if act > .5:
                for s in np.arange(3, L[l] - 2, 3.4 if heroe else 6.0):
                    X, Y = deforma(*borde(l, s, .25))
                    mob.append((X, Y, z, 0, 1.0, 1))
            if R.random() < act * .5:
                X, Y = deforma(*borde(l, R.uniform(5, L[l] - 5), -4))
                vap.append((X, Y, 0, R.uniform(0, 3), R.uniform(.5, 1.0), 0))
    # figurantes en primer término de la cámara de calle
    for dx, y, g, t in ((-3.4, -260.5, 2.9, 1), (-6.2, -256.5, 3.3, 3), (-4.6, -250, 0.2, 2), (1.6, -254, 3.0, 4), (-9.5, -249, 1.6, 0), (-12, -246, 1.4, 3),
                        (-15, -240, 4.6, 5), (.2, -243, .3, 3), (3.4, -246, 2.8, 2), (-20, -247, 1.5, 1)):
        X, Y = deforma(-1200 + dx, y)
        gen.append((X, Y, .02 if dx < 1 else .22, g, 1.0, t))
    for ax in tz.av_x:
        for ay in tz.av_y:
            if max(abs(ax), abs(ay)) < 2600:
                X, Y = deforma(ax, ay)
                if distrito(X, Y) != "acuatico" and dist_rio(X, Y) > S + 60:
                    for i in range(4):
                        t = i * math.pi / 2
                        dx, dy = 19 * math.cos(t) - 14.5 * math.sin(t), 19 * math.sin(t) + 14.5 * math.cos(t)
                        X, Y = deforma(ax + dx, ay + dy)
                        sem.append((X, Y, 0, giro(ax, ay) + t, 1.0, 0))
    for nom, L, b in (("Farolas", far, "farolas"), ("Peatones", gen, "gente"), ("Mobiliario", mob, "mobiliario"), ("Semaforos", sem, "semaforos"),
                      ("Vapor", vap, "vapor")):
        if L:
            A = np.array(L, float)
            dispersar(nom, A[:, :3], bib[b], col, A[:, 3], A[:, 4], A[:, 5].astype(int))


# --------------------------------------------------------------- hologramas
def _hologramas(tz, cols, edif):
    R = random.Random(C.SEMILLA + 6)
    col = cols["06_Hologramas"]

    def pon(me, nombre, p, rz=0.0, esc=1.0, rx=0.0, flota=None):
        ob = bpy.data.objects.new(nombre, me)
        ob.location, ob.rotation_euler, ob.scale = p, (rx, 0, rz), (esc,) * 3
        col.objects.link(ob)
        if flota:           # flotación suave mediante expresión simple
            amp, vel = flota
            d = ob.driver_add("location", 2).driver
            d.expression = f"{p[2]:.2f}+{amp}*sin(frame*{vel:.4f}+{R.uniform(0, 6):.2f})"
        return ob

    med = [hologramas.medusa(semilla=i).a_mesh(f"HOLO_Medusa_{i}") for i in range(3)]
    pos = [(-430, -905, 190, 62), (-90, -830, 150, 30), (250, -640, 175, 36), (640, -640, 150, 26), (-760, -1010, 120, 20), (-620, -640, 205, 26), (60, -1080, 120, 22),
           (420, -930, 210, 40), (1050, -700, 180, 34), (-1150, -950, 170, 30), (-250, -1500, 170, 38), (150, -1900, 150, 30), (-600, -1900, 190, 44), (-1700, -1100, 160, 36), (1500, -650, 190, 40)]
    for i, (x, y, z, e) in enumerate(pos):
        pon(med[i % 3], f"Medusa_{i:02d}", (x, y, z), R.uniform(0, 6), e, R.uniform(-.25, .25), (e * .12, .02))
    for i, (x, y, z, e, m, g) in enumerate((( -1000, 210, 150, 46, "holo_naranja", .5), (-1420, -190, 120, 34, "holo_magenta", 2.2), (-330, -350, 250, 60, "holo_naranja", 1.1),
                                           (-1560, 330, 165, 40, "holo_cian", 4.0), (640, -330, 210, 44, "holo_naranja", 5.2))):
        pon(hologramas.carpa(m).a_mesh(f"HOLO_Carpa_{i}"), f"Carpa_{i:02d}", (x, y, z), g, e, 0, (6, .015))
    t = np.linspace(0, 1, 90)
    X, Y, rr = reservas()["nexo"]
    a = t * 2 * math.pi * 1.55 + 2.4
    q = 215 - 40 * t
    D = np.column_stack([X + np.cos(a) * q, Y + np.sin(a) * q, 330 + 300 * t + 22 * np.sin(t * 16)])
    hologramas.dragon(D, "holo_turquesa", 9.5).a_objeto("Dragon", col)
    x, y, _ = reservas()["planeta"]
    pon(hologramas.planeta().a_mesh("HOLO_Planeta"), "Planeta", (x, y, 165), 0, 44, .2, (5, .01))
    x, y = map(float, deforma(0, 1073))
    pon(hologramas.planeta("holo_cian").a_mesh("HOLO_Planeta_B"), "Planeta_Norte", (x, y, 330), 0, 52, -.2, (3, .012))
    # anuncios flotantes sobre avenidas y junto a torres
    mv = [hologramas.anuncio(i, 26, 52, ["cian", "magenta", "turquesa", "violeta", "cian", "naranja", "azul", "magenta"][i]).a_mesh(f"HOLO_Anuncio_V{i}") for i in range(8)]
    mh = [hologramas.anuncio(i * 5, 48, 24, ["cian", "magenta", "violeta", "naranja"][i % 4], False).a_mesh(f"HOLO_Anuncio_H{i}") for i in range(6)]
    n = 0
    for ax in tz.av_x:
        for ay in tz.av_y:
            X, Y = map(float, deforma(ax, ay))
            d = distrito(X, Y)
            r = math.hypot(X, Y)
            if r > 2600 or R.random() > {"comercial": .95, "financiero": .8, "acuatico": .5}.get(d, .28) or r < 60:
                continue
            for _ in range(2 if d == "comercial" else 1):
                e = R.uniform(.7, 1.5)
                m = R.choice(mv if R.random() < .65 else mh)
                X, Y = map(float, deforma(ax + R.choice([-1, 1]) * R.uniform(24, 110) * (R.random() < .6), ay + R.uniform(-15, 15)))
                pon(m, f"Anuncio_{n:03d}", (X, Y, R.uniform(118, 260)), giro(ax, ay) + R.choice([0, math.pi / 2]) + R.uniform(-.25, .25), e, 0, (2.5, .02))
                n += 1
    # en la avenida comercial, a escala de calle
    for i, (dx, y, z, e, g) in enumerate(((15.5, -168, 13, .23, 4), (-15.0, -128, 15, .27, 0), (15, -88, 17, .28, 7), (-15, -52, 20, .34, 1))):
        X, Y = map(float, deforma(-1214 + dx, y))
        pon(mv[g], f"Anuncio_Calle_{i}", (X, Y, z), giro(-1214, y) + (.5 if dx < 0 else -.5), e, 0, (.4, .03))
    # cañones de luz en las cubiertas más altas
    foc = [hologramas.foco(c, 1300, 46).a_mesh(f"HAZ_{c}") for c in ("cian", "blanco", "violeta")]
    altos = sorted((e for e in edif if e["r"] < 2600 and e["tipo"] not in ("mega", "conica", "aguja")), key=lambda e: -e["alto"])
    for i, e in enumerate(R.sample(altos[:160], min(10, len(altos)))):
        pon(foc[i % 3], f"Foco_{i:02d}", (e["x"], e["y"], e["alto"] + 2), R.uniform(0, 6.28), 1.0, R.uniform(-.3, .3))


def informe(cat, edif):
    dg = bpy.context.evaluated_depsgraph_get()
    unicas = sum(len(m.polygons) for m in bpy.data.meshes)
    vis = n = 0
    for i in dg.object_instances:
        if i.object.type == "MESH":
            vis += len(i.object.data.polygons)
            n += 1
    alt = max(edif, key=lambda e: e["alto"])
    print(f"[megaciudad] caras únicas {unicas:,} | caras en escena {vis:,} | instancias {n:,} | objetos {len(bpy.data.objects):,} | materiales {len(bpy.data.materials)}")
    print(f"[megaciudad] edificio genérico más alto: {alt['tipo']} {alt['alto']:.0f} m")
