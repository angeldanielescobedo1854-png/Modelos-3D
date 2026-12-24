"""signed-distance volumes -> triangle meshes. mesh_wave.py dir"""
import numpy as np, sys, glob, os
from multiprocessing import Pool
from skimage.measure import marching_cubes
def job(p):
    q = p.replace('.bin', '.npz')
    if os.path.exists(q): return
    b = open(p, 'rb').read(); n = np.frombuffer(b, np.int32, 3); o = np.frombuffer(b, np.float32, 4, 12)
    if len(b) < 28 + int(n.prod()): return
    g = np.frombuffer(b, np.int8, offset=28).reshape(n[2], n[1], n[0]).astype(np.float32)
    v, f, _, _ = marching_cubes(g, 0.0)
    np.savez(q, v=(v[:, ::-1] * o[3] + o[:3]).astype(np.float32), f=f[:, ::-1].astype(np.int32)); os.remove(p)
if __name__ == '__main__':
    with Pool(3) as p: p.map(job, sorted(glob.glob(sys.argv[1] + '/*.bin'))[:-1 if len(sys.argv) < 3 else None], 1)
