"""render.py shot start end step w h spp outdir [threads]   -- resumable: existing frames are skipped"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from scenes import *
shot = sys.argv[1]; a, b, st, w, h, spp = map(int, sys.argv[2:8]); out = sys.argv[8]
s, frame = build(shot, w, h, spp)
if len(sys.argv) > 9: s.render.threads_mode = 'FIXED'; s.render.threads = int(sys.argv[9])
os.makedirs(out, exist_ok=True)
for f in range(a, b, st):
    p = f'{out}/{shot}_{f:04d}.exr'
    if os.path.exists(p): continue
    t = time.time(); frame(f); s.render.filepath = p + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(p + '.tmp.exr', p)
    print(f'DONE {shot} {f} {time.time()-t:.1f}s', flush=True)
