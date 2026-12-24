"""render.py shot start end step w h spp outdir [threads]   -- resumable: existing frames are skipped"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import *
shot = sys.argv[1]; a, b, st, w, h, spp = map(int, sys.argv[2:8]); out = sys.argv[8]
s, frame = build(shot, w, h, spp)
if len(sys.argv) > 9: s.render.threads_mode = 'FIXED'; s.render.threads = int(sys.argv[9])
os.makedirs(out, exist_ok=True)
LAB = os.environ.get('LABEL')      # patch pass: only the engraved area, cropped
from bpy_extras.object_utils import world_to_camera_view as w2c
for f in range(a, b, st):
    p = f'{out}/{shot}_{f:04d}.exr'
    if os.path.exists(p): continue
    t = time.time(); frame(f)
    if LAB:
        bpy.context.view_layer.update(); R = bpy.data.objects['Bottle'].matrix_world
        q = [w2c(s, s.camera, R @ Vector((x, -BD / 2, z))) for x in (-.86, .86) for z in (.98, 2.02)]
        r = s.render; r.use_border = r.use_crop_to_border = True
        r.border_min_x, r.border_max_x = max(min(v.x for v in q), 0), min(max(v.x for v in q), 1); r.border_min_y, r.border_max_y = max(min(v.y for v in q), 0), min(max(v.y for v in q), 1)
        import json; json.dump([r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y], open(p + '.json', 'w'))
    s.render.filepath = p + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(p + '.tmp.exr', p)
    print(f'DONE {shot} {f} {time.time()-t:.1f}s', flush=True)
