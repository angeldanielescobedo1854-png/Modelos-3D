"""Perfume spot — original score, synthesised from scratch and locked to the picture cuts. score.py out.wav"""
import numpy as np, sys
from scipy.signal import fftconvolve, butter, sosfilt, sosfiltfilt
from scipy.io import wavfile
SR = 48000; FPS = 24; DUR = 590 / FPS; N = int((DUR + .02) * SR)
C2, C3, C4, C5 = [f / FPS for f in (116, 220, 346, 464)]; SNAP = C4 + 74 / FPS; TITLE = C5 + 36 / FPS
rng = np.random.default_rng(3)
dry = np.zeros((N + SR * 8, 2)); wet = np.zeros_like(dry)
mtof = lambda m: 440 * 2 ** ((m - 69) / 12)
def flt(x, f, kind='low', o=2): return sosfilt(butter(o, np.clip(np.array(f) / (SR / 2), 1e-4, .99), kind, output='sos'), x, axis=0)
def put(x, t, g=1, pan=0, send=.3):
    if x.ndim == 1: a = (pan + 1) * np.pi / 4; x = np.stack([x * np.cos(a), x * np.sin(a)], 1) * 1.2
    i = int(t * SR); x = x[:len(dry) - i]; dry[i:i + len(x)] += x * g; wet[i:i + len(x)] += x * g * send
def env(n, a, r, c=2.0):
    e = np.ones(n); A, R = int(a * SR), int(r * SR); A = min(A, n); R = min(R, n)
    e[:A] = np.linspace(0, 1, A) ** c; e[n - R:] *= np.linspace(1, 0, R) ** c; return e
def sweep_lp(x, f0, f1, curve=1.0, blocks=160):
    """time-varying low-pass by crossfading a bank of static filters"""
    fs = np.geomspace(min(f0, f1), max(f0, f1), 9); bank = [flt(x, f, 'low', 2) for f in fs]
    p = np.linspace(0, 1, len(x)) ** curve; p = p if f1 > f0 else 1 - np.linspace(0, 1, len(x)) ** curve
    p *= 8; i = np.minimum(p.astype(int), 7); w = p - i; B = np.stack(bank)
    k = np.arange(len(x)); return B[i, k] * (1 - w) + B[i + 1, k] * w
def saw(f, n, ph=0):
    t = np.arange(n) / SR; p = (np.cumsum(np.broadcast_to(f, n)) / SR + ph) % 1; dt = np.broadcast_to(f, n) / SR
    y = 2 * p - 1; a = p < dt; y[a] -= -(p[a] / dt[a]) ** 2 + 2 * p[a] / dt[a] - 1; a = p > 1 - dt; q = (p[a] - 1) / dt[a]; y[a] -= q * q + 2 * q + 1
    return y
def pad(notes, t, d, a, r, f0, f1, g, voices=5, vib=.0, send=.5, curve=1.0):
    n = int(d * SR); L = np.zeros(n); R = np.zeros(n); T = np.arange(n) / SR
    for m in notes:
        for v in range(voices):
            det = rng.normal(0, .055); f = mtof(m + det + vib * np.sin(2 * np.pi * (5.1 + rng.uniform(-.5, .5)) * T + rng.uniform(0, 6)) * np.minimum(T / 1.2, 1))
            s = saw(f, n, rng.uniform()); q = rng.uniform(0, 1); L += s * np.cos(q * np.pi / 2); R += s * np.sin(q * np.pi / 2)
    e = env(n, a, r); k = g / (len(notes) * voices) ** .5
    put(np.stack([sweep_lp(L, f0, f1, curve) * e, sweep_lp(R, f0, f1, curve) * e], 1), t, k, send=send)
def piano(m, t, g, d=5, pan=0, send=.7, bright=1.0):
    n = int(d * SR); T = np.arange(n) / SR; f = mtof(m); y = np.zeros(n)
    for k in range(1, 15):
        fk = f * k * np.sqrt(1 + .0004 * k * k)
        if fk > 12000: break
        amp = np.exp(-(k - 1) * .62 / bright) * abs(np.sin(np.pi * k * .13)) * 2.4
        for u in (-.35, .3): y += amp * np.sin(2 * np.pi * (fk + u * .6) * T + rng.uniform(0, 6)) * np.exp(-T * (.55 + .34 * k) * (f / 330) ** .4)
    ham = flt(rng.normal(0, 1, n) * np.exp(-T * 90), [180, 1400], 'band') * .5
    y = (y * .5 + ham) * np.minimum(T / .004, 1); y = flt(y, 4200 * bright, 'low', 1); put(y * env(n, .001, .5), t, g, pan, send)
def glass(m, t, g, pan=0, d=4):
    n = int(d * SR); T = np.arange(n) / SR; f = mtof(m); y = sum(a * np.sin(2 * np.pi * f * r * T) * np.exp(-T * q) for r, a, q in ((1, 1, 1.6), (2.76, .5, 2.6), (5.4, .28, 4), (8.93, .12, 7)))
    put(y * np.minimum(T / .002, 1), t, g, pan, 1.0)
def boom(t, g, f0=88, f1=31, d=3.6, click=.5, send=.35):
    n = int(d * SR); T = np.arange(n) / SR; f = f1 + (f0 - f1) * np.exp(-T * 7); y = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-T * 1.25)
    y = np.tanh(y * 1.9) * .75; nz = flt(rng.normal(0, 1, n), 900) * np.exp(-T * 9) * click * 3 + flt(rng.normal(0, 1, n), [40, 220], 'band') * np.exp(-T * 2.1) * 1.4 * click
    put((y + nz) * np.minimum(T / .003, 1) * env(n, .001, .8), t, g, 0, send)
def riser(t0, t1, g, lo=250, hi=7000, c=2.4):
    n = int((t1 - t0) * SR); e = np.linspace(0, 1, n) ** c; e[-int(.012 * SR):] *= np.linspace(1, 0, int(.012 * SR))
    x = np.stack([sweep_lp(rng.normal(0, 1, n), lo, hi, 1.4) for _ in range(2)], 1); put(flt(x, 120, 'high') * e[:, None], t0, g, send=.4)
def whoosh(tc, g, w=.5, lo=200, hi=3800):
    n = int(w * 2.4 * SR); T = np.linspace(-1.2, 1.2, n); e = np.exp(-(T / .42) ** 2) * (T < 0) + np.exp(-(T / .26) ** 2) * (T >= 0)
    x = rng.normal(0, 1, n); y = sweep_lp(x, lo, hi, .8) * e; p = np.linspace(-.8, .8, n); a = (p + 1) * np.pi / 4; put(np.stack([y * np.cos(a), y * np.sin(a)], 1), tc - w * 1.2, g, send=.35)

# ---------------------------------------------------------------- bed: sub drone in D
n = int(C5 * SR); T = np.arange(n) / SR
d = np.sin(2 * np.pi * 36.71 * T) * .8 + np.sin(2 * np.pi * 73.42 * T + .4 * np.sin(2 * np.pi * .11 * T)) * .45 + .16 * flt(saw(73.3, n) + saw(73.6, n, .3), 240)
put(d * (.25 + .75 * np.clip(T / 9, 0, 1)) * env(n, 2.2, .05, 1.4) , 0, .11, send=.15)
# airy, breath-like texture
air = np.stack([flt(rng.normal(0, 1, n), [5200, 11000], 'band') for _ in range(2)], 1) * (.5 + .5 * np.sin(2 * np.pi * .19 * T + 1))[:, None]; put(air * env(n, 3, .1)[:, None], 0, .012, send=.8)

# ---------------------------------------------------------------- I. the spark
piano(74, .55, .16); piano(81, 1.75, .11, pan=.3); piano(77, 2.75, .13, pan=-.25); piano(76, 3.55, .11, pan=.2)
for i in range(46):                                   # particles igniting: density follows the picture
    t = 1.0 + 3.9 * (i / 46) ** .6 + rng.uniform(-.05, .05); glass(rng.choice([86, 89, 93, 96, 98, 101]), t, rng.uniform(.004, .014) * (.4 + i / 46), rng.uniform(-.9, .9), 2.2)
pad([50, 57, 62, 64], 1.2, C2 - 1.2 + .5, 2.4, .7, 180, 900, .085, send=.7); riser(C2 - 1.7, C2, .035); boom(C2, .26, 70, 34, 3, .22)
# ---------------------------------------------------------------- II. birth : Dm9 -> Bbmaj7
half = (C3 - C2) / 2
pad([38, 50, 57, 60, 64, 65], C2, half + .6, .9, .8, 300, 900, .13, send=.6); pad([34, 46, 57, 58, 62, 65], C2 + half, half + .3, .6, .3, 500, 2200, .15, send=.6)
pad([81], C2 + .8, half, 1.0, .8, 900, 2400, .035, 4, .16, .9); pad([82, 74], C2 + half + .2, half, .9, .5, 900, 3200, .045, 4, .16, .9)
for m, t, p in ((81, .15, -.2), (77, .95, .3), (76, 1.6, -.1), (74, half, .1), (77, half + .7, -.3), (84, half + 1.25, .3)): piano(m, C2 + t, .12, pan=p)
for t in (.5, 1.35, 1.9, 2.8, 3.5):                   # drops: soft pitched blips
    q = int(.16 * SR); TT = np.arange(q) / SR; put(np.sin(2 * np.pi * np.cumsum(520 + 900 * (TT / .16) ** 2) / SR) * np.exp(-TT * 32), C2 + t, .035, rng.uniform(-.6, .6), 1.6)
riser(C3 - 1.9, C3, .06); 
# ---------------------------------------------------------------- III. the object : hypnotic pulse, 8 beats
b = (C4 - C3) / 8; boom(C3, .34, 80, 34, 3, .3)
arp = [50, 57, 62, 57, 65, 62, 57, 64]; arp2 = [46, 53, 58, 53, 65, 58, 53, 62]
for i in range(32):
    m = (arp if i < 16 else arp2)[i % 8]; t = C3 + i * b / 4; q = int(.34 * SR); TT = np.arange(q) / SR; fc = 380 + 2600 * (i / 32) ** 1.6
    y = saw(mtof(m), q) + .8 * saw(mtof(m) * 1.005, q, .4) + .6 * np.sign(np.sin(2 * np.pi * mtof(m - 12) * TT)); y = (flt(y, fc) * .55 + flt(y, fc * .35) * .45) * np.exp(-TT * 9) * np.minimum(TT / .003, 1)
    put(y, t, .085 * (1.25 if i % 4 == 0 else .85), .45 * np.sin(i * 2.1), .35)
    q = int(.05 * SR); put(flt(rng.normal(0, 1, q), 7500, 'high') * np.exp(-np.arange(q) / SR * 120), t, .022 * (1 if i % 2 else .5), .3 * (-1) ** i, .3)
def kick(t, g): 
    q = int(.42 * SR); TT = np.arange(q) / SR; put(np.tanh(1.6 * np.sin(2 * np.pi * np.cumsum(43 + 110 * np.exp(-TT * 34)) / SR)) * np.exp(-TT * 8.5), t, g, 0, .06)
for i in range(8): kick(C3 + i * b, .30)
for i, m in enumerate((38, 38, 34, 34)):
    q = int(2 * b * SR); TT = np.arange(q) / SR; put(flt(saw(mtof(m), q) + saw(mtof(m) * 1.004, q, .5), 210) * env(q, .02, .12), C3 + 2 * i * b, .16, 0, .05)
pad([50, 57, 60, 64, 69], C3, 4 * b + .3, .5, .5, 500, 1300, .11); pad([46, 53, 57, 62, 65], C3 + 4 * b, 4 * b + .1, .3, .1, 700, 3400, .13)
for m, t in ((86, 0), (93, 3.02), (89, 4), (98, 6.5)): glass(m, C3 + t * b, .035, rng.uniform(-.6, .6))
piano(74, C3 + 4 * b, .12); piano(77, C3 + 5 * b, .12, pan=.3); piano(81, C3 + 6 * b, .14, pan=-.2)
riser(C4 - 2.4, C4, .13, 200, 9000, 2.8)
# ---------------------------------------------------------------- IV. the wave : full strings, Gm9 -> A -> Dm
boom(C4, .72, 105, 29, 4.5, .6, .4); whoosh(C4 + .05, .16, .5)
s1 = SNAP - C4; s2 = C5 - SNAP
pad([31, 43, 50, 58, 62, 65, 69], C4, s1 + .15, .06, .2, 1500, 3600, .30, 6, .10, .5); pad([77, 82, 89], C4 + .1, s1 * .5 + .1, .35, .25, 2200, 5200, .115, 6, .22, .6); pad([79, 81, 91], C4 + s1 * .5, s1 * .5 + .1, .2, .2, 2600, 6200, .12, 6, .22, .6)
pad([33, 45, 52, 57, 61, 64], C4 + s1 * .72, s1 * .28 + .05, .1, .08, 1500, 4000, .17, 6, .1, .5)
pad([26, 38, 50, 57, 62, 65, 69], SNAP, s2 + .02, .03, .03, 4600, 2600, .34, 6, .1, .5); pad([81, 86, 93], SNAP, s2 + .02, .05, .03, 5200, 6800, .125, 6, .24, .6)
b4 = (C5 - C4) / 8
for i in range(8): kick(C4 + i * b4, .34)
for i in range(1, 8, 2): 
    q = int(1.2 * SR); TT = np.arange(q) / SR; put((flt(rng.normal(0, 1, q), [140, 1800], 'band') * 1.3 + .8 * np.sin(2 * np.pi * 92 * TT)) * np.exp(-TT * 6.5), C4 + i * b4, .15, 0, .6)
for i in range(32):
    m = ([43, 50, 55, 58] if i < 20 else [38, 45, 50, 57])[i % 4]; q = int(.22 * SR); TT = np.arange(q) / SR; put(np.tanh(2 * flt(saw(mtof(m), q) + saw(mtof(m) * 1.006, q, .3), 2600)) * np.exp(-TT * 11), C4 + i * b4 / 4, .06, .5 * (-1) ** i, .25)
q = int((C5 - C4) * SR); TT = np.arange(q) / SR           # the body of the liquid itself
sea = np.stack([flt(rng.normal(0, 1, q), [55, 420], 'band') * (1 + .5 * np.sin(2 * np.pi * .7 * TT + k)) for k in (0, 1.3)], 1); put(sea * env(q, .5, .1)[:, None], C4, .12, send=.3)
whoosh(SNAP - .28, .34, .62, 160, 6500); boom(SNAP, .62, 95, 30, 4, .5, .4); glass(86, SNAP, .07); glass(93, SNAP + .02, .05, .4)
riser(C5 - 1.1, C5, .12, 300, 9500, 2.2)
# ---------------------------------------------------------------- V. signature : black, breath, one hit
boom(C5, .30, 60, 30, 3, .18, .5); boom(TITLE, .60, 82, 32, 4.2, .28, .6)
pad([26, 38, 45, 50, 57, 64], TITLE - .1, 4.0, .25, 3.2, 1500, 240, .15, 5, .03, .8); pad([69, 74, 76], TITLE, 3.6, .5, 2.8, 2600, 700, .045, 5, .12, 1.0)
for m, t, g, p in ((62, 0, .19, 0), (69, 0, .12, -.2), (76, .02, .13, .2), (81, 1.15, .10, .3), (86, 2.0, .09, -.3)): piano(m, TITLE + t, g, 6, p, .9)
for i in range(10): glass(rng.choice([86, 93, 98, 101]), TITLE + rng.uniform(.1, 2.6), rng.uniform(.006, .014), rng.uniform(-.8, .8), 3)

# ---------------------------------------------------------------- hall + master
L = int(4.2 * SR); T = np.arange(L) / SR; ir = np.zeros((L, 2))
for lo, hi, dec, g in ((90, 500, 1.35, .8), (500, 2200, 1.7, 1.0), (2200, 7000, 2.7, .7), (7000, 14000, 4.6, .4)):
    for c in (0, 1): ir[:, c] += flt(rng.normal(0, 1, L), [lo, hi], 'band') * np.exp(-T * dec) * g
ir[:int(.022 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum(0)); rev = np.stack([fftconvolve(wet[:, c], ir[:, c])[:len(dry)] for c in (0, 1)], 1)
# hard gate on the cut to black: the hall may ring, the bed must not
mixd = dry + rev * .62; mixd = flt(mixd, 24, 'high')
bus = np.sqrt(flt((mixd ** 2).sum(1), 8)[:, None].clip(1e-9)); mixd *= 1 / (1 + np.maximum(bus - .42, 0) * .75)      # gentle bus compression
mixd = mixd[:N]; mixd *= .93 / np.percentile(np.abs(mixd), 99.95); mixd = np.tanh(mixd * 1.08) * .94
k = int(1.1 * SR); mixd[-k:] *= np.linspace(1, 0, k)[:, None] ** 1.4
wavfile.write(sys.argv[1], SR, (mixd * 32767).astype(np.int16))
r = [20 * np.log10(np.sqrt((mixd[int(a * SR):int(b_ * SR)] ** 2).mean()) + 1e-9) for a, b_ in ((0, C2), (C2, C3), (C3, C4), (C4, C5), (C5, TITLE), (TITLE, DUR))]
print('RMS per scene dB', np.round(r, 1), 'peak', np.abs(mixd).max())
