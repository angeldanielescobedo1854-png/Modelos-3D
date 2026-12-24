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
    """Del agua al corazón financiero, siguiendo la avenida central."""
    return [
        ((-1500, -1330, 60), (-300, -900, 110)), ((-820, -1090, 78), (60, -560, 170)), ((-330, -880, 130), (60, 200, 230)),
        (W(-30, -430, 175), W(10, 300, 210)), (W(-6, 60, 190), W(10, 700, 190)), (W(8, 420, 215), W(0, 1100, 260)),
        (W(0, 760, 330), W(-200, 1500, 330)), (W(-60, 1080, 520), W(300, 100, 420)), ((-520, 1050, 760), (120, 200, 420)),
        ((-1150, 250, 900), (100, 250, 380)), ((-1250, -1050, 820), (120, 250, 300)),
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
    for f in range(f0, f1 + 1, 6):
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
