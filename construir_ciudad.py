"""Punto de entrada.

Dentro de Blender (4.2 o posterior, recomendado 5.x):
    blender -b -P construir_ciudad.py -- --calidad alta --guardar megaciudad.blend
    blender -b -P construir_ciudad.py -- --calidad alta --render todas

Con el módulo `bpy` de PyPI:
    python construir_ciudad.py --calidad media --render CAM_1,CAM_3 --salida renders
"""
import argparse
import os
import sys
import time

RAIZ = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
sys.path.insert(0, RAIZ)

import bpy  # noqa: E402

from megaciudad import config as C  # noqa: E402
from megaciudad import construir as K  # noqa: E402


def renderizar(esc, cam, ruta):
    """Un fotograma. En vistas lejanas el neón ilumina sólo por rebote: misma imagen, la mitad de tiempo."""
    t = time.time()
    mats = [m for m in bpy.data.materials if m.cycles.emission_sampling != "NONE"]
    previo = [m.cycles.emission_sampling for m in mats]
    if not cam.get("luces_directas", False):
        for m in mats:
            m.cycles.emission_sampling = "NONE"
    esc.camera, esc.render.filepath = cam, ruta
    bpy.ops.render.render(write_still=True)
    for m, v in zip(mats, previo):
        m.cycles.emission_sampling = v
    print(f"[megaciudad] {cam.name}: {time.time() - t:.0f} s", flush=True)


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ([] if bpy.app.binary_path and "python" not in sys.executable else sys.argv[1:])
    p = argparse.ArgumentParser()
    p.add_argument("--calidad", default="media", choices=list(C.CALIDAD))
    p.add_argument("--guardar", help="ruta del .blend de salida")
    p.add_argument("--empaquetar", action="store_true", help="incrusta las texturas en el .blend")
    p.add_argument("--render", help="'todas' o prefijos de cámara separados por comas")
    p.add_argument("--salida", default=os.path.join(RAIZ, "renders"))
    p.add_argument("--muestras", type=int)
    p.add_argument("--escala", type=int, default=100, help="porcentaje de resolución")
    p.add_argument("--fotograma", type=int, default=1)
    a = p.parse_args(args)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    cams = K.construir(a.calidad)
    esc = bpy.context.scene
    esc.render.resolution_percentage = a.escala
    if a.muestras:
        esc.cycles.samples = a.muestras
    esc.frame_set(a.fotograma)
    if a.guardar:
        if a.empaquetar:
            bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.guardar), compress=True, relative_remap=True)
    if a.render:
        os.makedirs(a.salida, exist_ok=True)
        todos = {o.name: o for o in bpy.data.objects if o.type == "CAMERA"}
        for n, o in sorted(todos.items()):
            if (a.render == "todas" and "Vuelo" not in n and "Recorrido" not in n) or any(n.startswith(q) for q in a.render.split(",")):
                renderizar(esc, o, os.path.abspath(os.path.join(a.salida, n + ".png")))


main()
