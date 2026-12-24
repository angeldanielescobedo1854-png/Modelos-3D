"""Niveles de detalle: cada edificio usa la malla que toca según la distancia.

Dentro de Blender, para reajustarlo a la cámara activa:

    from megaciudad.escena import lod
    lod.actualizar(bpy.context.scene)
"""
import bpy
import numpy as np

from .. import config as C


def nivel(dist):
    return 0 if dist < C.LOD_DIST[0] else (1 if dist < C.LOD_DIST[1] else 2)


def niveles(posiciones, focos):
    P, F = np.asarray(posiciones, float), np.asarray(focos, float)
    d = np.full(len(P), np.inf)
    for f in F:
        d = np.minimum(d, np.linalg.norm(P - f, axis=1))
    return np.digitize(d, C.LOD_DIST)


def actualizar(esc, camaras=None, forzar=None):
    """Reasigna mallas LOD ya presentes en el archivo. `forzar`=0/1/2 fija uno."""
    cams = camaras or [esc.camera]
    F = [c.matrix_world.translation for c in cams]
    n = 0
    for ob in esc.objects:
        base = ob.get("prototipo")
        if not base:
            continue
        c = ob.matrix_world.translation.copy()
        c.z += ob.get("alto", 0) / 2
        q = nivel(min((c - f).length for f in F)) if forzar is None else forzar
        for l in (q, q + 1, q + 2, q - 1, q - 2):
            me = bpy.data.meshes.get(f"{base}_LOD{l}")
            if me:
                n += ob.data != me
                ob.data = me
                break
    return n
