"""Gold dust: analytic, seeded, curl-advected particle systems for every shot."""
import numpy as np, json, ctypes, os
from PIL import Image, ImageDraw, ImageFont
W, H, FPS = 1920, 1080, 24
CUTS = {'s1': (0, 116), 's2': (116, 220), 's3': (220, 346), 's4': (346, 464), 's5': (464, 590)}
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_l = None
def lib(p):
    global _l
    if _l is None: _l = ctypes.CDLL(p)
    return _l
def ss(a, b, x): x = np.clip((x - a) / (b - a), 0, 1); return x * x * x * (x * (6 * x - 15) + 10)

def swirl(P, t, amp=.25, k=.55):          # divergence-free-ish drift (sum of analytic curl modes)
    x, y, z = P.T; o = np.zeros_like(P)
    for i, (a, b, c, w) in enumerate([(1, .7, .4, .31), (-.6, 1.1, .8, .23), (.5, -.9, 1.3, .41)]):
        ph = k * (a * x + b * y + c * z) * (1 + i * .5) + w * t * 2 + i * 2.1
        d = np.array([b - c, c - a, a - b]); o += np.outer(np.sin(ph), d / np.linalg.norm(d)) / (1 + i * .5)
    return P + amp * o

class Sys:
    def __init__(s, seed, n, lo, hi, size=(.004, .012), gain=1.0, vel=(0, 0, .05), amp=.25):
        r = np.random.default_rng(seed); s.P = r.uniform(lo, hi, (n, 3)); s.sz = np.exp(r.uniform(np.log(size[0]), np.log(size[1]), n))
        s.tw = r.uniform(0, 6.28, n); s.sp = r.uniform(1.5, 6, n); s.g = gain * r.lognormal(0, .8, n); s.v = np.array(vel); s.amp = amp
        h = r.uniform(0, 1, n)[:, None]; s.c = np.array([1, .42, .10]) * (1 - h) + np.array([1, .62, .24]) * h
        s.r = r
    def at(s, t): return swirl(s.P + s.v * t, t, s.amp)
    def tw_(s, t): return .35 + 1.3 * np.maximum(np.sin(s.tw + s.sp * t), 0) ** 6 * 2      # flakes catching light

def project(P, c):
    M = np.array(c['M']); q = P @ M[:3, :3].T + M[:3, 3]; z = -q[:, 2]; k = c['lens'] / 36 * W; zz = np.maximum(z, 1e-3)
    return W / 2 + k * q[:, 0] / zz, H / 2 - k * q[:, 1] / zz, z, k

def render(img, so, cam3, Pa, Pb, size, rgb, depth=None, near=.12, unit=.10):
    """unit: scene units per 'optical metre' so f-stop behaves like the Cycles camera (1 BU, lens in mm)."""
    xa, ya, za, k = project(Pa, cam3[0]); xb, yb, zb, _ = project(Pb, cam3[2]); z = (za + zb) / 2; c = cam3[1]
    ok = (za > near) & (zb > near); ap = c['lens'] / 1000 / c['fs']; fd = c['fd']
    coc = .5 * ap * np.abs(z - fd) / np.maximum(z, near) / fd * k          # radius in px
    sz = size * k / np.maximum(z, near); fade = np.clip((z - near) / .5, 0, 1) ** 2
    coc = np.minimum(coc, 150)
    e = rgb * (np.maximum(sz, .6)[:, None] ** 2 * 3.14159) * fade[:, None]
    ok &= (e.sum(1) > 1e-4)
    if not ok.any(): return
    if depth is not None: depth = np.ascontiguousarray(depth, np.float32)
    f = lambda a: np.ascontiguousarray(a[ok], np.float32)
    p = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    A = [f(v) for v in ((xa + xb) / 2, (ya + yb) / 2, (xb - xa) / 2, (yb - ya) / 2, z, coc, sz, e)]
    lib(so).splat(p(img), W, H, p(depth) if depth is not None else None, int(ok.sum()), *[p(a) for a in A])

def text_points(lines, size, n, seed, fontname='Display', width_frac=None):
    """points sampled inside the glyphs, in pixel coordinates"""
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    for body, y, sz, sp in lines: draw_spaced(d, body, W / 2, y, sz, sp, fontname)
    a = np.array(im) > 128; ys, xs = np.nonzero(a); r = np.random.default_rng(seed); i = r.integers(0, len(xs), n)
    return xs[i] + r.uniform(0, 1, n), ys[i] + r.uniform(0, 1, n)

def draw_spaced(d, body, cx, cy, size, sp, fontname, fill=255):
    f = ImageFont.truetype(f'{ROOT}/fonts/{fontname}.ttf', size); ws = [d.textlength(ch, font=f) for ch in body]
    tot = sum(ws) + sp * (len(body) - 1); x = cx - tot / 2
    for ch, w in zip(body, ws): d.text((x, cy), ch, font=f, fill=fill, anchor='ls'); x += w + sp
    return tot
