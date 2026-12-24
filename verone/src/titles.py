"""3D gold titles, path traced on transparent film. titles.py which start end step outdir [threads] [w]"""
import sys, os, time; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
which, a, b, st, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
W = int(sys.argv[7]) if len(sys.argv) > 7 else 1920
s = reset(W, W * 9 // 16, 40)
s.cycles.use_denoising = False; s.cycles.adaptive_threshold = .02
if len(sys.argv) > 6: s.render.threads_mode = 'FIXED'; s.render.threads = int(sys.argv[6])
g = gold('titlegold', .16, (1.0, .60, .25, 1))
# frame is 16 x 9 units at z = 0, camera looks down -Z
cam = camera(50); cam.location = (0, 0, 50 * 16 / 36); cam.rotation_euler = (0, 0, 0); cam.data.dof.use_dof = False
def T(body, size, x, y, sp, fnt='Display', ex=.05, bv=.012):
    o = text(body, size, g, fnt, extrude=ex, bev=bv, spacing=sp, res=16); o.location = (x, y, 0); return o
SETS = {
  't1': [('NO ES SOLO', 1.95, 0, 1.05, 1.06), ('UNA FRAGANCIA', 1.95, 0, -1.15, 1.02)],
  't2': [('ES UNA', 1.12, -5.0, -.1, 1.12), ('IDENTIDAD', 1.12, 4.9, -.1, 1.06)],
  't3': [(BRAND, 2.95, 0, -2.42, 1.10)],
  't4': [('EL LUJO TIENE UNA ESENCIA', .33, 0, -4.02, 1.95, 'Sans', .006, .003)]}
O = [T(*q) for q in SETS[which]]
if which == 't3': fit(O[0], 11.0, 2.95)
if which in ('t3', 't4'): key_ = softbox('key', (64, 26), (0, -8, 26), (0, -3, 0), (1, .80, .54), 1.2 if which == 't3' else 3.0, 1.0)
else: key_ = softbox('key', (30, 12), (0, 4, 26), (0, 0, 0), (1, .82, .58), 1.15, 1.2)
sweep = softbox('sweep', (3.2, 30), (0, 0, 20), (0, 0, 0), (1, .86, .66), 7, 1.6, aim=False)
sweep.rotation_euler = (math.pi, 0, math.radians(18))
for x in (-1, 1): softbox('side%d' % x, (4, 14), (x * 17, 0, 5), (0, 0, 0), (1, .55, .22), 9, 1.3)
softbox('up', (24, 3), (0, 12, 3), (0, 0, 0), (1, .75, .45), 9, 1.3); softbox('dn', (24, 3), (0, -12, 2), (0, 0, 0), (1, .35, .12), 5, 1.3)
os.makedirs(out, exist_ok=True); N = {'t1': 116, 't2': 126, 't3': 126, 't4': 126}[which]
for f in range(a, b, st):
    p = f'{out}/{which}_{f:04d}.exr'
    if os.path.exists(p): continue
    t0 = time.time(); t = f / N
    sweep.location.x = -22 + 44 * t if which in ('t1', 't2') else -20 + 21 * (1 - (1 - t) ** 2.2)   # end card: the light arrives and stays
    for o in O:
        o.rotation_euler = (math.radians(-3.5 + 3 * t), math.radians(4 * math.sin(2.4 * t - 1.2)), 0); k = 1 + .05 * t; o.scale = (k, k, 1)
    s.render.filepath = p + '.tmp.exr'; bpy.ops.render.render(write_still=True); os.rename(p + '.tmp.exr', p)
    print(f'DONE {which} {f} {time.time()-t0:.1f}s', flush=True)
