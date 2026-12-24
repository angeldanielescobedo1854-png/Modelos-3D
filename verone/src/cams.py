"""Dump per-frame camera data (3 shutter samples) for the particle renderer."""
import sys, os, json; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import *
reset(); foc = empty('f'); cam = camera(50, 1, foc); out = {}
for s, (a, b) in CUTS.items():
    L = []
    for f in range(b - a):
        fr = []
        for d in (-.25, 0, .25):
            loc, tgt, lens, fs, fp, roll = CAMS[s](f + d)
            cam.location = loc; aim(cam, tgt, roll); bpy.context.view_layer.update()
            Mi = cam.matrix_world.inverted(); fd = -(Mi @ Vector(fp)).z
            fr.append(dict(M=[list(r) for r in Mi], lens=lens, fs=fs, fd=fd))
        L.append(fr)
    out[s] = L
json.dump(out, open(sys.argv[1], 'w'))
