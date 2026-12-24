"""Final composite: Cycles plates + bokeh dust + atmosphere + gold titles + film grade.
comp.py work_dir out_dir start end step   (global frame numbers)"""
import sys, os, json, numpy as np, cv2, OpenEXR
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dust import *
cv2.setNumThreads(2)
WD, OUT = sys.argv[1], sys.argv[2]; A, B, ST = map(int, sys.argv[3:6]); CAM = json.load(open(f'{WD}/cams.json')); SO = f'{WD}/dust.so'
os.makedirs(OUT, exist_ok=True)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32); UX = (XX - W / 2) / (H / 2); UY = (YY - H / 2) / (H / 2)

def plate(shot, f):
    p = f'{WD}/fin/{shot}_{f:04d}.exr'
    if not os.path.exists(p): return np.zeros((H, W, 4), np.float32), np.full((H, W), 1e9, np.float32)
    ch = {k: c for q in OpenEXR.File(p).parts for k, c in q.channels.items()}
    c = np.nan_to_num(ch['ViewLayer.Combined'].pixels.astype(np.float32)); z = ch['ViewLayer.Depth.Z'].pixels.astype(np.float32)
    rgb = np.log1p(np.minimum(np.maximum(c[..., :3], 0), 60)); rgb = cv2.resize(rgb, (W, H), interpolation=cv2.INTER_LANCZOS4)
    rgb += .45 * (rgb - cv2.GaussianBlur(rgb, (0, 0), 1.3)); rgb = np.maximum(np.expm1(rgb), 0)
    a = np.clip(cv2.resize(c[..., 3], (W, H), interpolation=cv2.INTER_LINEAR), 0, 1)
    q = f'{WD}/lab/{shot}_{f:04d}.exr'                       # engraving patch, traced at native 1080p, feathered over the plate
    if os.path.exists(q):
        L = OpenEXR.File(q).parts[0].channels['ViewLayer.Combined'].pixels[..., :3].astype(np.float32); bx = json.load(open(q + '.json')); h, w = L.shape[:2]
        x0 = int(round(bx[0] * W)); y1 = H - int(round(bx[2] * H)); y0 = y1 - h; m = np.zeros((h, w), np.float32); e = max(4, int(w * .07)); m[e:h - e, e:w - e] = 1; m = cv2.GaussianBlur(m, (0, 0), e / 2.2)[..., None]
        x1 = min(x0 + w, W); L, m = L[:, :x1 - x0], m[:, :x1 - x0]; rgb[y0:y1, x0:x1] = rgb[y0:y1, x0:x1] * (1 - m) + np.maximum(np.nan_to_num(L), 0) * m
    k = z.shape[0] / 720                                     # occlusion depth is softened: Z is noisy wherever the lens blurs
    q = 1 / np.clip(z.reshape(z.shape[:2]), .05, 1e4); q = cv2.GaussianBlur(cv2.medianBlur(q, 5), (0, 0), max((9 if shot == 's2' else 2.2) * k, .6))
    return np.dstack([rgb, a]), cv2.resize(1 / q, (W, H), interpolation=cv2.INTER_LINEAR)

def behind(shot, f, z, m=1.3, w=2.5):
    """0 on the product, 1 on whatever lies behind it (incl. the far floor, so the haze has no horizon line)"""
    d = -(np.array(CAM[shot][f][1]['M'])[2, 3]); return ss(0, 1, (z - d - m) / w).astype(np.float32)

def title(n, f):
    p = f'{WD}/ttl/{n}_{f:04d}.exr'
    if not os.path.exists(p): return None
    c = np.nan_to_num(OpenEXR.File(p).channels()['ViewLayer.Combined'].pixels.astype(np.float32)); return cv2.resize(c, (W, H)) if c.shape[1] != W else c

def reveal(f, f0, dur, spread, cx=0.0):
    """soft light front opening from the centre outwards"""
    d = np.abs(UX - cx) / 1.78; return ss(0, 1, (f - f0 - d * spread) / dur).astype(np.float32)

def put_title(img, T, m, gain=1.0, blur=0.0):
    if T is None: return img
    c = T[..., :3] * gain; a = T[..., 3]
    if blur > .3: c = cv2.GaussianBlur(c, (0, 0), blur); a = cv2.GaussianBlur(a, (0, 0), blur)
    return img * (1 - (a * m)[..., None]) + c * m[..., None]

def noise2(seed, t, s=(3, 2)):               # slow animated smoke field, cheap value noise octaves
    r = np.random.default_rng(seed); o = np.zeros((90, 160), np.float32)
    for k in range(4):
        n = (s[1] * 2 ** k + 3, s[0] * 2 ** k + 3); a, b = r.random(n), r.random(n); w = .5 + .5 * np.sin(t * (.5 + .22 * k) + r.random(n) * 6.28)
        g = cv2.resize((a * w + b * (1 - w)).astype(np.float32), (160 + 40, 90 + 20), interpolation=cv2.INTER_CUBIC); dx = int(20 + 18 * np.sin(t * .23 + k)); o += g[10:100, dx:dx + 160] / 2 ** k
    o = (o - o.min()) / (np.ptp(o) + 1e-6); return np.clip(cv2.resize(o, (W, H), interpolation=cv2.INTER_CUBIC), 0, 1)

def shafts(src, cx, cy, L=.55, n=26):
    """volumetric light: radial march of the bright pass away from the source"""
    s = cv2.resize(src, (W // 4, H // 4), interpolation=cv2.INTER_AREA); o = np.zeros_like(s); wsum = 0
    for i in range(n):
        k = 1 + L * i / n * 1.6; w = .93 ** i; M = np.float32([[k, 0, (1 - k) * cx / 4], [0, k, (1 - k) * cy / 4]]); o += w * cv2.warpAffine(s, M, (W // 4, H // 4), flags=cv2.INTER_LINEAR); wsum += w
    return cv2.resize(cv2.GaussianBlur(o / wsum, (0, 0), 9), (W, H))

def bloom(img):
    q = cv2.resize(img, (W // 2, H // 2), interpolation=cv2.INTER_AREA); b = np.maximum(q - .85, 0); b = b / (1 + b * .10); o = np.zeros_like(q)
    for s, w in ((3, .13), (9, .10), (26, .075), (70, .055)): o += w * cv2.GaussianBlur(b, (0, 0), s)
    st = np.maximum(q - 2.2, 0); st = np.minimum(st, 8); st = cv2.GaussianBlur(cv2.blur(st, (121, 1)), (0, 0), sigmaX=22, sigmaY=.8); o += .10 * st * np.array([1, .72, .42], np.float32)   # anamorphic glint
    return cv2.resize(o, (W, H), interpolation=cv2.INTER_LINEAR)

def tonemap(x):
    """filmic curve on luminance-weighted max so gold keeps its hue, with a highlight path to warm white"""
    x = np.maximum(x, 0); f = lambda v: np.clip(v * (2.51 * v + .03) / (v * (2.43 * v + .59) + .14), 0, 1)
    pc = f(x * .78); m = x.max(2, keepdims=True) + 1e-6; hp = x / m * f(m * .78); hp += (1 - hp) * np.clip((m - 2.5) / 14, 0, .8) * np.array([1, .86, .62], np.float32) * .6
    return np.clip(.55 * pc + .45 * hp, 0, 1)

def to_gold(img, w, amt=.20):
    """multi-bounce gold drifts to flame orange; pull it back to metal yellow. Deep reds (petals, wine) are left alone."""
    r = img[..., 0] + 1e-5; k = ss(.24, .40, img[..., 1] / r).astype(np.float32) * w; o = img.copy(); o[..., 1] += amt * r * k * (1 - img[..., 1] / r).clip(0, 1); o[..., 2] += .075 * r * k
    return o

def density(img, amt=.34):
    """print-film density: saturated ambers get darker, not brighter -- keeps the crystal smoked"""
    mx = img.max(2) + 1e-5; s = 1 - img.min(2) / mx; q = img[..., 1] / (img[..., 0] + 1e-5); w = s ** 2 * ss(.12, .28, q) * (1 - ss(.50, .62, q)) * (1 - ss(1.2, 4, mx)); return img * (1 - amt * w.astype(np.float32))[..., None]

def grade(img, f, fade=1.0, vig=.42, lift=0, bl=1.0):
    if f >= 116: img = density(img)
    img = img + bl * bloom(img); r2 = (UX * .62) ** 2 + (UY * .8) ** 2; img = img * (1 - vig * np.clip(r2, 0, 1.4) ** 1.2)[..., None] * fade
    y = tonemap(img * 1.24); y = y ** (1 / 2.2)
    L = y @ np.array([.21, .72, .07], np.float32); sh = np.clip(1 - L * 3.2, 0, 1)[..., None] ** 2; y = y + sh * np.array([.012, .0015, .006], np.float32) * fade          # wine in the toe
    rg = np.random.default_rng(f); g = cv2.GaussianBlur(rg.normal(0, 1, (H, W)).astype(np.float32), (0, 0), .75) * 1.9; y = y + (g * (.0055 + .010 * L * (1 - L) * 2))[..., None] * min(1, fade * 2)
    y += rg.uniform(-.5, .5, (H, W, 1)).astype(np.float32) / 255
    return (np.clip(y, 0, 1)[..., ::-1] * 255 + .5).astype(np.uint8)

# ------------------------------------------------------------------ dust systems
G1 = Sys(1, 5200, (-7, -7.5, -4.2), (7, 16, 4.2), (.003, .011), 1.0, (0, 0, .03), .35)
G1.birth = 14 + 78 * (np.linalg.norm(G1.P * [1, .45, 1.3], axis=1) / 11) ** .9 + G1.r.uniform(-7, 9, len(G1.P))
G2 = Sys(2, 2700, (-3.6, -17, -.2), (3.2, -6.5, 5.4), (.003, .012), 1.0, (.02, .10, .06), .35)      # the cloud the lens flies through
G2b = Sys(22, 1500, (-7, -6, 0), (7, 6, 7), (.004, .010), .6, (0, 0, .05), .3)
G3 = Sys(3, 1700, (-7, -7, -.1), (7, 7, 6), (.003, .008), .55, (0, 0, .07), .4)
G4 = Sys(4, 1900, (-9, -9, -.1), (9, 6, 8), (.004, .013), .95, (.10, -.12, .16), .55)
G5 = Sys(5, 1500, (-8, -9, -.1), (8, 5, 6), (.003, .008), .50, (0, 0, .05), .35)

def dust(img, S, shot, f, t, depth=None, gain=1.0, E=8.0, mul=None, near=.12, reflect=False, burst=0.0):
    c3 = CAM[shot][f]; Pa, Pb = S.at(t - .25 / FPS), S.at(t + .25 / FPS); g = S.g * S.tw_(t) * gain * E
    if mul is not None: g = g * mul
    out, img = img, np.zeros((H, W, 3), np.float32)                         # the C++ splatter needs a dense float32 buffer
    rgb = S.c * g[:, None]; render(img, SO, c3, Pa, Pb, S.sz, rgb, depth, near)
    if reflect:                                                            # mirror image in the black floor
        k = Pa[:, 2] > -.28; Ra, Rb = Pa[k] * [1, 1, -1] + [0, 0, -.6], Pb[k] * [1, 1, -1] + [0, 0, -.6]; render(img, SO, c3, Ra, Rb, S.sz[k], rgb[k] * .10, None, near)
    out += img

LINES1 = [('NO ES SOLO', 465, 236, 6), ('UNA FRAGANCIA', 730, 236, 0)]
_tp = None
def shatter(img, f, f0):
    """the title breaks into gold dust that streams past the lens"""
    global _tp
    if _tp is None:
        T = title('t1', min(f0, 115)); a = T[..., 3] if T is not None else np.zeros((H, W)); ys, xs = np.nonzero(a > .5); r = np.random.default_rng(9)
        if len(xs) == 0: return
        i = r.integers(0, len(xs), 9000); _tp = (xs[i] + r.random(9000), ys[i] + r.random(9000), r.normal(0, 1, (9000, 3)), r.lognormal(0, .7, 9000), r.random(9000))
    x, y, q, g, h = _tp; d = np.abs(x - W / 2) / W; tt = (f - f0 - d * 9 - h * 5) / 24
    def pos(u):
        u = np.maximum(u, 0); s = 1 + 1.9 * u ** 2.2 * (1 + .5 * q[:, 2]).clip(.2, 3); X = W / 2 + (x - W / 2) * s + (q[:, 0] * 70 + 55 * np.sin(y * .012 + q[:, 2] + 3 * u)) * u ** 1.3; Y = H / 2 + (y - H / 2) * s + (q[:, 1] * 60 - 60 * np.sin(x * .006 + 2 * u)) * u ** 1.3; return X, Y, s
    on = tt > 0; X0, Y0, s = pos(tt - .25 / 24); X1, Y1, _ = pos(tt + .25 / 24); al = np.exp(-np.maximum(tt, 0) * 1.3) * on
    col = np.stack([np.ones_like(h), .52 + .2 * h, .16 + .22 * h], 1) * (g * al * 7)[:, None]; F = lambda a: np.ascontiguousarray(a[on], np.float32); P = lambda a: a.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
    buf = np.zeros((H, W, 3), np.float32)
    if on.any(): Z = [F(v) for v in ((X0 + X1) / 2, (Y0 + Y1) / 2, X1 - X0, Y1 - Y0, h * 0 + 1, np.maximum(s - 1.25, 0) * 7 * (.4 + h), .8 + .7 * h, col)]; lib(SO).splat(P(buf), W, H, None, int(on.sum()), *[P(a) for a in Z])
    img += buf

def frame(gf):
    shot = [k for k, (a, b) in CUTS.items() if a <= gf < b][0]; f = gf - CUTS[shot][0]; t = f / FPS; img = np.zeros((H, W, 3), np.float32); fade = 1.0; vig = .42; bl = 1.0
    if shot == 's1':
        # one spark; then the field ignites outward from it
        lit = ss(0, 1, (f - G1.birth) / 16) * (1 + 3.5 * np.exp(-((f - G1.birth - 9) / 5) ** 2)); sm = noise2(5, t) ** 2 * np.exp(-(UX ** 2 + (UY * 1.5) ** 2) * .9)
        img += (sm * .055 * ss(30, 95, f))[..., None] * np.array([1, .40, .12], np.float32)
        dust(img, G1, 's1', f, t, None, 1 - .55 * ss(34, 52, f) * (1 - ss(94, 106, f)), 9, lit)
        p = ss(3, 20, f) * (1 - ss(60, 88, f)); r = np.hypot(UX, UY); pul = 1 + .18 * np.sin(t * 5); s = .0045 + .006 * ss(20, 80, f)
        img += (p * pul * (9 * np.exp(-(r / s) ** 2) + .22 * np.exp(-r / .045) + .045 * np.exp(-r / .22) + .5 * np.exp(-np.abs(UY) / .0022) * np.exp(-np.abs(UX) / .16)))[..., None] * np.array([1, .62, .24], np.float32)
        T = title('t1', f); o = 96; T = T * np.array([1.3, 1.3, 1.3, 1], np.float32) if T is not None else T; m = reveal(f, 36, 17, 15) * (1 - ss(0, 1, (f - o - np.abs(UX) * 5) / 7)).astype(np.float32); fl = 1 + 2.4 * np.exp(-((f - 48 - np.abs(UX) * 8) / 6) ** 2)
        if f >= 34: img = put_title(img, T, m, fl[..., None], 7 * (1 - ss(36, 58, f)))
        if f >= o: shatter(img, f, o)
    elif shot == 's2':
        P, z = plate('s2', f)
        if 53 < f < 63:                                                     # the amber film slides off the lens as we leave the drop
            Q, _ = plate('s2', 53); w = float(ss(52.5, 63, f)); k = 1 + .05 * (f - 53); M = np.float32([[k, 0, (1 - k) * W / 2], [0, k, (1 - k) * H * .4]])
            film = cv2.GaussianBlur(cv2.warpAffine(Q[..., :3], M, (W, H), borderMode=cv2.BORDER_REPLICATE), (0, 0), 12); P[..., :3] = P[..., :3] * w + film * (1 - w) * (1 - .35 * w)
        img = P[..., :3]; gl = ss(48, 92, f); sm = noise2(7, t) ** 1.6; hz = np.exp(-((UX / .75) ** 2 + ((UY - .05) / .85) ** 2))
        img = img + (behind('s2', f, z) * sm * hz * .10 * (.25 + gl))[..., None] * np.array([1, .34, .09], np.float32)
        z = z + 60 * ss(31, 36, f) * (1 - ss(52, 58, f))
        dust(img, G2b, 's2', f, t, z, ss(30, 80, f), 7, reflect=True); ins = ss(33, 41, f) * (1 - ss(50, 57, f)); img = img * (1 - ins * .62 * ss(.12, 1.25, np.hypot(UX * .8, UY + .1)))[..., None] * (1 - .25 * ins);
        dust(img, G2, 's2', f, t + 1, z, 1 - .72 * ss(62, 92, f), 6.0, None, .16)
        img += .30 * shafts(np.maximum(img - .5, 0), W / 2, H * .55) * (.3 + gl); img *= 1 + 2.2 * np.exp(-f / 3.0)
    elif shot == 's3':
        P, z = plate('s3', f); img = P[..., :3]; c = np.array(CAM['s3'][f][1]['M']); sm = noise2(9, t + 4) ** 1.7; hz = np.exp(-((UX / 1.0) ** 2 + ((UY + .05) / .8) ** 2))
        floor = np.clip((UY - .62) / .3, 0, 1); img = img + (behind('s3', f, z) * sm * hz * .085)[..., None] * np.array([1, .30, .09], np.float32)
        T = title('t2', f); m = reveal(f, 62, 16, 20) * (1 - ss(120, 126, f)); fl = 1 + 2.2 * np.exp(-((f - 70 - np.abs(UX) * 11) / 6) ** 2)
        if f >= 60: img = put_title(img, T, m, fl[..., None], 7 * (1 - ss(62, 84, f)))
        dust(img, G3, 's3', f, t, z, 1, 4.2, reflect=True); img += .15 * shafts(np.maximum(img - .7, 0), W / 2, H * .45)
        img *= 1 + 1.6 * np.exp(-f / 3.0) + 2.6 * ss(118, 126, f) ** 2
    elif shot == 's4':
        P, z = plate('s4', f); img = P[..., :3]; bg = behind('s4', f, z, .9, 1.6); img = to_gold(img, .25 + .75 * bg) * (1 - .22 * bg)[..., None]; sm = noise2(12, t * 1.4) ** 1.3; img = img + ((1 - .85 * P[..., 3]) * sm * .022 * np.exp(-(UX / 1.6) ** 2))[..., None] * np.array([1, .36, .10], np.float32) * (1 - ss(106, 117, f))
        dust(img, G4, 's4', f, t, z, 1 - ss(108, 118, f), 5, reflect=False)
        img += .05 * shafts(np.maximum(img - 1.2, 0), W / 2, H * .5); bl = .55; img *= 1 + 1.7 * np.exp(-f / 3.2) + .7 * np.exp(-np.maximum(f - 74, 0) / 4) * (f >= 74)
    else:
        P, z = plate('s5', f); img = P[..., :3]; rim = ss(4, 34, f); gl = ss(22, 74, f)
        fl = 1 - .90 * np.clip((UY - .27) / .24, 0, 1); img = img * fl[..., None]                        # let the reflection fall away under the name
        sm = noise2(15, t + 9); r = np.sqrt((UX / .62) ** 2 + ((UY + .34) / .78) ** 2); halo = np.exp(-r ** 2 * 1.5) * (.55 + .45 * sm)
        img = img + (behind('s5', f, z) * halo * (.022 * rim + .040 * gl) * np.clip(1 - (UY - .20) / .16, 0, 1))[..., None] * np.array([1, .37, .11], np.float32)
        ang = np.arctan2(UY + .30, UX); ray = (.5 + .5 * np.sin(ang * 13 + t * .25)) * (.5 + .5 * np.sin(ang * 7 - t * .18 + 1)); img += (behind('s5', f, z) * ray * np.exp(-r * 1.9) * .035 * gl * (UY < .28))[..., None] * np.array([1, .45, .16], np.float32)
        dust(img, G5, 's5', f, t, z, rim, 6)
        T = title('t3', f); m = reveal(f, 34, 18, 22); k = 1 + 3.0 * np.exp(-((f - 43 - np.abs(UX) * 12) / 6) ** 2)
        if f >= 32: img = put_title(img, T, m, k[..., None], 8 * (1 - ss(34, 58, f)))
        T = title('t4', f); m = reveal(f, 66, 16, 14)
        if f >= 64: img = put_title(img, T, m, 1.25, 4 * (1 - ss(66, 84, f)))
        img += .13 * shafts(np.maximum(img * (UY < .3)[..., None] - .7, 0), W / 2, H * .34); fade = 1 - ss(114, 126, f); vig = .30
    return grade(img, gf, fade, vig, 0, bl)

if __name__ == '__main__':
    for g in range(A, B, ST):
        p = f'{OUT}/f{g:04d}.png'
        if not os.path.exists(p) or os.environ.get('FORCE'): cv2.imwrite(p, frame(g), [cv2.IMWRITE_PNG_COMPRESSION, 2])
