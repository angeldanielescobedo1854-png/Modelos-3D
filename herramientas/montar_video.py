"""Acabado temporal y codificación MP4 (H.264) de lo que genera `render_video.py`.

Cada píxel se lleva a los fotogramas vecinos con su profundidad y las matrices de
cámara, se descartan los que quedan ocultos o se han movido y se promedian los
demás. Quita ruido y parpadeo; después añade el desenfoque de movimiento.

    pip install opencv-python-headless OpenEXR
    python herramientas/montar_video.py CARPETA SALIDA.mp4 [fps] [radio] [obturador]
"""
import glob
import os
import subprocess
import sys
from functools import lru_cache
from multiprocessing import Pool

import cv2
import numpy as np
import OpenEXR

cv2.setNumThreads(1)
D, SAL = sys.argv[1], sys.argv[2]
FPS, RAD, OBT = [float(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((3, 24), (4, 3), (5, .2))]
RAD = int(RAD)
K = np.load(os.path.join(D, "camara.npz"))
MAT, F0, FOCO = K["M"].astype(np.float64), int(K["f0"]), float(K["foco"])
FR = sorted(int(os.path.basename(p)[2:6]) for p in glob.glob(os.path.join(D, "c_*.png")))


@lru_cache(12)
def carga(f):
    c = cv2.imread(os.path.join(D, f"c_{f:04d}.png")).astype(np.float32)
    z = next(iter(OpenEXR.File(os.path.join(D, f"z_{f:04d}.exr")).channels().values())).pixels
    z = z if z.ndim == 2 else z[..., 0]
    return c, np.clip(np.nan_to_num(z, nan=3e4, posinf=3e4), .1, 3e4).astype(np.float32)


def proyecta(f, g):
    """Dónde cae en el fotograma g cada píxel de f, y su profundidad allí."""
    _, z = carga(f)
    h, w = z.shape
    x, y = np.meshgrid(np.arange(w), np.arange(h))
    p = np.stack([(x + .5 - w / 2) / (w * FOCO), -(y + .5 - h / 2) / (w * FOCO), -np.ones_like(z)], -1) * z[..., None]
    T = np.linalg.inv(MAT[g - F0]) @ MAT[f - F0]
    q = p @ T[:3, :3].T + T[:3, 3]
    zz = np.maximum(-q[..., 2], 1e-3)
    u, v = q[..., 0] / zz * w * FOCO + w / 2 - .5, -q[..., 1] / zz * w * FOCO + h / 2 - .5
    return u.astype(np.float32), v.astype(np.float32), zz.astype(np.float32)


def acumula(f):
    c, z = carga(f)
    h, w = z.shape
    k = np.ones((3, 3), np.uint8)
    media, m2 = cv2.blur(c, (5, 5)), cv2.blur(c * c, (5, 5))
    des = np.sqrt(np.maximum(m2 - media * media, 0)) * 1.4 + 5
    lo, hi = np.minimum(cv2.erode(c, k), media - des), np.maximum(cv2.dilate(c, k), media + des)
    s, p = c.copy(), np.ones((h, w, 1), np.float32)
    for g in range(f - RAD, f + RAD + 1):
        if g == f or g not in FRS:
            continue
        cg, zg = carga(g)
        u, v, ze = proyecta(f, g)
        b = np.clip(cv2.remap(cg, u, v, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE), lo, hi)
        zr = cv2.remap(zg, u, v, cv2.INTER_NEAREST, borderMode=cv2.BORDER_CONSTANT, borderValue=-1)
        ok = (np.abs(zr - ze) < .03 * ze + 1.0) & (u >= 0) & (v >= 0) & (u <= w - 1) & (v <= h - 1)
        q = ok[..., None].astype(np.float32) * (1 - abs(g - f) / (RAD + 2))
        s += b * q
        p += q
    s /= p
    if OBT > 0 and f + 1 - F0 < len(MAT):      # desenfoque de movimiento de la cámara
        u, v, _ = proyecta(f, f + 1)
        x, y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
        du, dv = cv2.GaussianBlur(np.clip(u - x, -60, 60), (0, 0), 3), cv2.GaussianBlur(np.clip(v - y, -60, 60), (0, 0), 3)
        s = sum(cv2.remap(s, x + du * np.float32(t), y + dv * np.float32(t), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE) for t in np.linspace(-OBT / 2, OBT / 2, 13)) / 13
    r = cv2.addWeighted(s, 1.25, cv2.GaussianBlur(s, (0, 0), 1.0), -.25, 0)
    # grano finísimo: evita bandas en la niebla al comprimir
    r += np.random.default_rng(f).normal(0, 1.1, (h, w, 1)).astype(np.float32)
    return np.clip(r + .5, 0, 255).astype(np.uint8).tobytes()


FRS = set(FR)
if __name__ == "__main__":
    h, w = carga(FR[0])[1].shape
    n = len(FR) / FPS
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
           "-vf", f"scale=1920:-2:flags=lanczos,fade=in:0:d=0.8,fade=out:st={max(n - 1.2, 0):.2f}:d=1.2" if n > 5 else "scale=1920:-2:flags=lanczos",
           "-c:v", "libx264", "-crf", os.environ.get("CRF", "19"), "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", SAL]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    with Pool(os.cpu_count()) as pool:
        for b in pool.imap(acumula, FR, chunksize=4):
            ff.stdin.write(b)
    ff.stdin.close()
    sys.exit(ff.wait())
