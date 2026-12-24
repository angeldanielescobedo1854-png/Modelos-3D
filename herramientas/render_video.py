"""Renderiza una cámara animada con pocas muestras y guarda color, profundidad y
matrices para el acabado temporal de `montar_video.py`. Reanudable.

    python herramientas/render_video.py ESCENA.blend CARPETA [CAMARA] [f0] [f1] [ancho] [alto] [muestras]
"""
import os
import sys
import time

import bpy
import numpy as np

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
blend, sal = os.path.abspath(a[0]), os.path.abspath(a[1])
cam_n = a[2] if len(a) > 2 else "CAM_9_Recorrido"
f0, f1, W, H, spp = [int(a[i]) if len(a) > i else d for i, d in ((3, 1), (4, 960), (5, 1280), (6, 720), (7, 2))]
os.makedirs(sal, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=blend)
esc = bpy.context.scene
esc.camera = cam = bpy.data.objects[cam_n]
r, c = esc.render, esc.cycles
r.resolution_x, r.resolution_y, r.resolution_percentage = W, H, 100
r.image_settings.file_format, r.image_settings.compression = "PNG", 15
c.samples, c.use_adaptive_sampling, c.use_animated_seed = spp, False, True
c.max_bounces, c.glossy_bounces, c.transparent_max_bounces = 3, 2, 16
c.denoising_prefilter = "FAST"
for m in bpy.data.materials:
    m.cycles.emission_sampling = "NONE"
# profundidad a EXR desde el compositor
esc.view_layers[0].use_pass_z = True
t = esc.compositing_node_group
rl = next(n for n in t.nodes if n.bl_idname == "CompositorNodeRLayers")
fo = t.nodes.new("CompositorNodeOutputFile")
fo.directory, fo.file_name = sal, "z_"
fo.format.media_type = "IMAGE"
fo.format.file_format, fo.format.color_mode, fo.format.color_depth, fo.format.exr_codec = "OPEN_EXR", "BW", "32", "ZIP"
fo.file_output_items.new("FLOAT", "prof")
t.links.new(rl.outputs["Depth"], fo.inputs[0])
M = []
for f in range(f0, f1 + 1):
    esc.frame_set(f)
    M.append(np.array(cam.matrix_world))
np.savez(os.path.join(sal, "camara.npz"), M=np.array(M), f0=f0, foco=cam.data.lens / cam.data.sensor_width)
for f in range(f0, f1 + 1):
    ruta = os.path.join(sal, f"c_{f:04d}.png")
    if os.path.exists(ruta) and os.path.getsize(ruta) > 1000:
        continue
    q = time.time()
    esc.frame_set(f)
    r.filepath = os.path.join(sal, "tmp.png")
    bpy.ops.render.render(write_still=True)
    os.replace(os.path.join(sal, "z_prof.exr"), os.path.join(sal, f"z_{f:04d}.exr"))
    os.replace(r.filepath, ruta)
    print(f"## {f} {time.time() - q:.1f} s", flush=True)
