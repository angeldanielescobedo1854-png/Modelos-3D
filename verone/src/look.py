import sys, os, time; sys.path.insert(0, os.path.dirname(__file__))
from lib import *
out, az, spp = sys.argv[1], float(sys.argv[2]), int(sys.argv[3])
s = reset(960, 540, spp); s.render.threads_mode='FIXED'; s.render.threads=2
root, M = bottle(); pl, gr = platform(2.6, M['gold'])
rig = empty('rig'); rig.rotation_euler[2] = math.radians(az)
L = studio(rig=rig)
exclude_from([o for o in s.objects if 'pw' in o and o.name != 'back'], [pl, gr])
f = empty('f', (0, -.5, 1.6))
cam = camera(54, 1.0, f); a = math.radians(az)
cam.location = (13 * math.sin(a), -13 * math.cos(a), 2.6); aim(cam, (0, 0, 2.0))
s.render.filepath = out; t = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', time.time() - t)
