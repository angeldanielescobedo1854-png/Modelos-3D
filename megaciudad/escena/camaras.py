"""Cámaras cinematográficas y recorrido animado."""
import math

import bpy
import numpy as np
from mathutils import Vector

from .. import config as C
from ..trazado import deforma


def W(x, y, z):
    """Punto en coordenadas de callejero -> mundo."""
    X, Y = deforma(x, y)
    return (float(X), float(Y), float(z))


def M(x, y, z):
    """Punto en coordenadas locales del muelle mirador -> mundo."""
    X, Y, Z, g = C.MUELLE
    return (X + x * math.cos(g) - y * math.sin(g), Y + x * math.sin(g) + y * math.cos(g), Z + z)


# nombre: (posición, objetivo, focal, apertura f/, distancia de foco)
def definicion():
    return {
        "CAM_1_Cinematografica": (M(-4, -60, 17), M(-20, 940, -48), 23, 0, 0),
        "CAM_2_Panoramica": ((-2450, -1420, 470), (250, -40, 215), 26, 0, 0),
        "CAM_3_Calle": (W(-1200, -268, 2.0), W(-1215.5, -90, 25), 24, 5.6, 24),
        "CAM_4_Entre_Rascacielos": (W(-9, -120, 205), W(14, 520, 172), 21, 0, 0),
        "CAM_5_Aerea": ((1250, -1750, 1850), (60, 180, 0), 32, 0, 0),
        "CAM_6_Distrito_Acuatico": ((-790, -990, 34), (300, -560, 120), 24, 0, 0),
        "CAM_7_Industrial": ((1330, -1420, 150), (2250, -780, 60), 26, 0, 0),
    }


def crear(esc, col):
    cams = {}
    for n, (p, t, f, ap, foco) in definicion().items():
        c = bpy.data.cameras.new(n)
        c.lens, c.sensor_width = f, 36
        c.clip_start, c.clip_end = .3, 22000
        if ap:
            c.dof.use_dof = True
            c.dof.aperture_fstop, c.dof.focus_distance = ap, foco
        ob = bpy.data.objects.new(n, c)
        ob.location = p
        ob.rotation_euler = (Vector(t) - Vector(p)).to_track_quat("-Z", "Y").to_euler()
        ob["luces_directas"] = bool(ap)     # muestrear rótulos como luces sólo compensa a pie de calle
        col.objects.link(ob)
        cams[n] = ob
    esc.camera = cams["CAM_1_Cinematografica"]
    return cams


def puntos_vuelo():
    """(posición, objetivo): sube por el río, se mete en la avenida central, emerge
    al norte y rodea el centro. Los puntos van sobre los ejes de río y avenida
    porque ahí nunca se edifica."""
    rio = lambda x, z: (x, float(C.rio_y(x)), z)
    av = lambda y, z: W(0, y, z)
    return [
        (rio(-1650, 45), rio(-700, 90)), (rio(-1250, 58), rio(-300, 130)), (rio(-850, 80), (60, -300, 210)), (rio(-520, 118), (120, 100, 260)),
        ((-215, -745, 170), av(-100, 215)), (av(-560, 205), av(100, 215)), (av(-380, 215), av(300, 215)), (av(-190, 215), av(500, 215)),
        (av(0, 215), av(700, 220)), (av(190, 220), av(900, 240)), (av(380, 235), av(1100, 290)), (av(570, 265), av(1350, 380)),
        (av(780, 340), av(1600, 520)), (av(1000, 470), av(1900, 620)), (av(1260, 640), (-500, 1700, 560)), ((-560, 1640, 860), (-300, 700, 520)),
        ((-1150, 1150, 1000), (100, 300, 430)), ((-1500, 250, 1020), (120, 250, 380)), ((-1350, -700, 900), (120, 250, 330)), ((-950, -1350, 760), (120, 250, 320)),
    ]


def recorrido(esc, col, f0=1, f1=720):
    """Vuelo animado: la cámara persigue un objetivo; ambos con curvas suaves."""
    c = bpy.data.cameras.new("CAM_8_Vuelo")
    c.lens, c.clip_start, c.clip_end = 22, .5, 22000
    ob = bpy.data.objects.new("CAM_8_Vuelo", c)
    ob.rotation_mode = "QUATERNION"
    col.objects.link(ob)
    P = puntos_vuelo()
    A = np.array([p for p, _ in P])
    T = np.array([t for _, t in P])
    # parametrización por longitud de cuerda y fotogramas clave densos
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(A, axis=0), axis=1) ** .7)])
    s /= s[-1]

    def cr(V, u):       # Catmull-Rom no uniforme
        i = int(np.clip(np.searchsorted(s, u) - 1, 0, len(s) - 2))
        t = (u - s[i]) / (s[i + 1] - s[i])
        m = lambda j: (V[min(j + 1, len(V) - 1)] - V[max(j - 1, 0)]) / (s[min(j + 1, len(V) - 1)] - s[max(j - 1, 0)]) * (s[i + 1] - s[i])
        h = t * t * (3 - 2 * t)
        return V[i] * (1 - h) + V[i + 1] * h + m(i) * (t ** 3 - 2 * t * t + t) + m(i + 1) * (t ** 3 - t * t)

    prev = None
    for f in [*range(f0, f1, 6), f1]:
        u = (f - f0) / (f1 - f0)
        p, t = Vector(cr(A, u)), Vector(cr(T, u))
        q = (t - p).to_track_quat("-Z", "Y")
        if prev and prev.dot(q) < 0:
            q.negate()
        prev = q
        ob.location, ob.rotation_quaternion = p, q
        ob.keyframe_insert("location", frame=f)
        ob.keyframe_insert("rotation_quaternion", frame=f)
    esc.frame_start, esc.frame_end = f0, f1
    return ob, [cr(A, u) for u in np.linspace(0, 1, 60)]
