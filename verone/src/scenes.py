"""Perfume spot — the five shots. Each builder returns (setup objects, per-frame callback)."""
from lib import *
CUTS = {'s1': (0, 116), 's2': (116, 220), 's3': (220, 346), 's4': (346, 464), 's5': (464, 590)}
WAVE = os.environ.get('WAVE_DIR', '')

def ss(a, b, x):  # smoothstep / smootherstep
    x = min(max((x - a) / (b - a), 0), 1); return x * x * x * (x * (6 * x - 15) + 10)
def mix(a, b, t): return a + (b - a) * t
def eout(x, p=3): x = min(max(x, 0), 1); return 1 - (1 - x) ** p

def setp(o, v): o.data.materials[0].node_tree.nodes['POWER'].outputs[0].default_value = v

# ------------------------------------------------------------- flora
def petal_mat():
    m = NT('petal')
    tc = m.n('ShaderNodeTexCoord')
    ns = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 7, 'Detail': 5})
    cr = m.n('ShaderNodeMix', {}, data_type='RGBA')
    m.l(ns.outputs[0], cr.inputs[0]); cr.inputs[6].default_value = (.012, .0008, .0030, 1); cr.inputs[7].default_value = (.055, .0030, .0090, 1)
    vein = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 38, 'Detail': 3})
    bp = m.n('ShaderNodeBump', {'Height': vein.outputs[0], 'Strength': .22, 'Distance': .02})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': cr.outputs[2], 'Roughness': .42, 'Sheen Weight': .22, 'Sheen Roughness': .35,
            'Sheen Tint': (1, .35, .30, 1), 'Normal': bp.outputs[0], 'Specular IOR Level': .55})
    tr = m.n('ShaderNodeBsdfTranslucent', {'Color': (.30, .010, .016, 1)})
    mx = m.n('ShaderNodeMixShader', {0: .22, 1: p.outputs[0], 2: tr.outputs[0]})
    m.l(mx.outputs[0], m.out.inputs[0]); return m.mat

def rose(mat, seed=0, turns=1.0, name='rose'):
    """Spiral-petal rose surface; per-petal curl and edge ruffle from noise."""
    nu, nv = 26, 1100
    x = np.linspace(0, 1, nu)[None, :]; th = np.linspace(-2 * np.pi, 15 * np.pi * turns, nv)[:, None]
    phi = np.pi / 2 * np.exp(-th / (8 * np.pi))
    X = 1 - .5 * (1.25 * (1 - np.mod(3.6 * th, 2 * np.pi) / np.pi) ** 2 - .25) ** 2
    y = 1.95653 * x ** 2 * (1.27689 * x - 1) ** 2 * np.sin(phi)
    r = X * (x * np.sin(phi) + y * np.cos(phi)); z = X * (x * np.cos(phi) - y * np.sin(phi))
    rng = np.random.default_rng(seed); q = rng.uniform(0, 6, 6); edge = x ** 5
    ruf = edge * (.035 * np.sin(9.1 * th + q[0]) + .016 * np.sin(14.3 * th + q[1]) + .03 * np.sin(4.7 * th + q[2]))
    r = r + ruf * .8; z = z + ruf - .055 * x ** 10 * np.sin(phi)
    P = np.stack([r * np.sin(th), r * np.cos(th), np.broadcast_to(z, r.shape)], -1).reshape(-1, 3)
    P[:, 2] -= .35
    i = np.arange(nv - 1)[:, None] * nu + np.arange(nu - 1)[None, :]; i = i.ravel()
    o = mesh_obj(name, P, np.stack([i, i + 1, i + nu + 1, i + nu], 1), mat, smooth=True); return o

def petal(mat, seed):
    rng = np.random.default_rng(seed); n = 22
    u, v = np.meshgrid(np.linspace(-1, 1, n), np.linspace(0, 1, n))
    w = np.sin(np.pi * np.clip(v, 0, 1) ** .62) ** .75 * .52 + .05 * (1 - v)
    x = u * w; cup = rng.uniform(.35, .8); curl = rng.uniform(.3, 1.0); tw = rng.uniform(-.6, .6)
    a = v * curl * 1.6; y = np.sin(a) / max(curl * 1.6, .1); z = (1 - np.cos(a)) / max(curl * 1.6, .1) + cup * x ** 2 * 1.4
    z += .035 * np.sin(u * 5 + rng.uniform(0, 6)) * v ** 2 + .03 * np.sin(u * 11 + rng.uniform(0, 6)) * v ** 3 + tw * x * v * .5
    z -= .25 * np.clip(np.abs(u) - .75, 0, 1) * v
    P = np.stack([x, y - .5, z], -1).reshape(-1, 3)
    i = (np.arange(n - 1)[:, None] * n + np.arange(n - 1)[None, :]).ravel()
    return mesh_obj('petal', P, np.stack([i, i + 1, i + n + 1, i + n], 1), mat, smooth=True)

class Floaters:
    """Slow-motion drift + tumble, analytic in t so any frame can be rendered independently."""
    def __init__(s): s.items = []
    def add(s, o, loc, scale, vel, spin, rot):
        o.scale = (scale,) * 3; o.rotation_mode = 'QUATERNION'
        s.items.append((o, Vector(loc), Vector(vel), Vector(spin), Euler(rot).to_quaternion()))
    def set(s, t, f):
        for k, (o, l, v, w, q) in enumerate(s.items):
            for d in (0, 1):                             # two keys -> true motion blur
                T = t + d / FPS
                sw = Vector((math.sin(T * .9 + k), math.cos(T * .7 + 2 * k), math.sin(T * .8 + 3 * k))) * .06
                o.location = l + v * T + sw
                from mathutils import Quaternion
                o.rotation_quaternion = (Quaternion(w.normalized(), w.length * T) @ q)
                o.keyframe_insert('location', frame=f + d); o.keyframe_insert('rotation_quaternion', frame=f + d)

# ------------------------------------------------------------- liquid drops
class Drops:
    def __init__(s, mat, specs, sub=5):
        s.d = []
        for i, (loc, r, vel, wob) in enumerate(specs):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1); o = bpy.context.object
            o.data.materials.append(mat); o.data.shade_smooth()
            c = np.empty(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', c)
            s.d.append((o, c.reshape(-1, 3), Vector(loc), r, Vector(vel), wob, i * 1.7))
    def set(s, t, f):
        for o, n, l, r, v, w, ph in s.d:                # low-order capillary oscillation modes (l = 2,3,4)
            x, y, z = n.T; k = 1.9 / r ** .75
            A = w * (.16 * np.cos(k * t + ph) * (1.5 * z * z - .5) + .10 * np.cos(1.9 * k * t + ph * 2) * (x * x - y * y)
                     + .08 * np.cos(1.7 * k * t + ph * 3) * (5 * z ** 3 - 3 * z) * .5 + .06 * np.sin(2.6 * k * t + ph) * x * y * z * 5)
            o.data.vertices.foreach_set('co', (n * (r * (1 + A))[:, None]).astype(np.float32).ravel()); o.data.update()
            o.location = l + v * t

def cam_key(cam, foc, f, fn):
    """fn(frame)->(loc,target,lens,fstop,focus_point,roll); keyed at f-1,f,f+1 for motion blur."""
    for d in (-1, 0, 1):
        loc, tgt, lens, fs, fp, roll = fn(f + d)
        cam.location = loc; aim(cam, tgt, roll); cam.data.lens = lens; cam.data.dof.aperture_fstop = fs; foc.location = fp
        cam.keyframe_insert('location', frame=f + d); cam.keyframe_insert('rotation_quaternion', frame=f + d)
        cam.data.keyframe_insert('lens', frame=f + d); foc.keyframe_insert('location', frame=f + d)

# ------------------------------------------------------------- camera paths (pure functions; also feed the particle renderer)
def cam_s1(f):
    t = f / 116; e = t * t * (1.6 - .6 * t)
    return (.0, mix(-9, 1.5, e), 0), (0, 60, 0), 50, .35, (0, mix(0, 9, ss(.35, 1, t)), 0), .05 * t
def cam_s2(f):
    t = f / 104; e = mix(t, ss(0, 1, t), .55)
    loc = Vector((mix(-1.5, -.9, e), mix(-21.5, -11.4, e), mix(3.15, 2.45, e)))
    tgt = Vector((mix(-.5, 0, ss(0, .8, t)), 0, mix(2.45, 2.02, e)))
    fo = ss(.30, .62, t); d = mix(5.0, (Vector((0, -.5, 2)) - loc).length, fo)
    fp = loc + (tgt - loc).normalized() * d
    return loc, tgt, 52, .17, fp, mix(-.03, 0, e)
def cam_s3(f):
    t = f / 126; e = mix(t, ss(0, 1, t), .72)
    a = math.radians(mix(-368, 0, e)); r = mix(7.6, 13.2, ss(0, .62, t)); z = 2.2 + 1.5 * math.sin(math.pi * e) ** 2 + mix(0, .1, e)
    loc = Vector((r * math.sin(a), -r * math.cos(a), z))
    return loc, (0, 0, mix(1.7, 2.02, ss(0, .6, t)))  , 50, .27, Vector((0, 0, 1.8)) + Vector((loc.x, loc.y, 0)).normalized() * .55, 0
def cam_s4(f):
    push = ss(50, 76, f); settle = .10 * math.exp(-max(f - 74, 0) / 6) * math.sin(max(f - 74, 0) * .55) if f > 74 else 0
    pre = f / 50
    a = math.radians(mix(-15 + 5 * min(pre, 1.6), 0, push)); r = mix(17.5 - .8 * min(pre, 1.6), 11.6, push) + settle - .35 * ss(74, 130, f)
    loc = Vector((r * math.sin(a), -r * math.cos(a), mix(1.35, 1.9, push)))
    return loc, (0, 0, mix(3.05, 2.08, push)), mix(41, 46, push), mix(.26, .23, push), (0, -.5, 1.9), 0
def cam_s5(f):
    e = eout(f / 126, 2.2)
    return (0, mix(-15.6, -16.6, e), 2.15), (0, 0, .98), 45, .30, (0, -.5, 1.8), 0
CAMS = dict(s1=cam_s1, s2=cam_s2, s3=cam_s3, s4=cam_s4, s5=cam_s5)

# ------------------------------------------------------------- builders
def base(w, h, spp, shot):
    s = reset(w, h, spp); root, M = bottle(); pl, gr = platform(2.6, M['gold'])
    rig = empty('rig'); L = studio(rig=rig); foc = empty('foc'); cam = camera(50, 1, foc)
    s.render.use_motion_blur = True; s.render.motion_blur_shutter = .5
    return s, root, M, pl, gr, rig, L, foc, cam

def finish(L, pl, gr, keep=()):
    exclude_from([o for k, o in L.items() if k not in ('back',) + tuple(keep)], [pl, gr])

def build(shot, w, h, spp):
    s, root, M, pl, gr, rig, L, foc, cam = base(w, h, spp, shot)
    fn = CAMS[shot]; P0 = {k: o['pw'] for k, o in L.items()}
    lab = [o for o in s.objects if o.type == 'FONT' or o.name == 'rule']
    # the engraving gets its own large card, light-linked so it never veils the crystal
    LL = {}
    for n, a in (('la', 0), ('lb', 40), ('lc', -40)):
        A = math.radians(a); LL[n] = softbox(n, (13, 11), (18 * math.sin(A), -18 * math.cos(A), 1.0), (0, 0, 1.6), (1, .80, .55), 2.6, .4)
    c = bpy.data.collections.new('label'); [c.objects.link(o) for o in lab]
    def link_label():
        for o in LL.values(): o.light_linking.receiver_collection = c
    fl = Floaters(); mat = petal_mat() if shot == 's4' else None

    if shot == 's2':
        rng = np.random.default_rng(11)
        amber = dark_glass('amberdrop', absorb=(.92, .42, .03), density=3.2, ior=1.40)
        specs = [((-1.18, -16.6, 2.92), .40, (.03, .02, .03), .8), ((.10, -15.4, 3.25), .17, (-.03, 0, -.03), 1.1), ((-.35, -14.3, 2.35), .24, (.02, 0, .05), 1),
                 ((-2.5, -14.6, 3.3), .20, (.04, 0, .02), 1)]
        for i in range(24):
            y = rng.uniform(-15.5, -4); side = rng.choice([-1, 1])
            specs.append(((side * rng.uniform(.75, 3.4) - .5, y, 2.4 + rng.uniform(-1.7, 1.9)), rng.choice([.05, .07, .1, .14, .2, .26]), tuple(rng.uniform(-.06, .06, 3)), rng.uniform(.7, 1.2)))
        drops = Drops(amber, specs, 4)
        # cards that exist only for the drops: thin rims either side plus a warm horizon behind
        dl = [softbox('d1', (.6, 6), (-6, -12, 3), (0, -13, 2.6), (1, .8, .55), 20, 1.4), softbox('d2', (.6, 6), (6, -12, 3), (0, -13, 2.6), (1, .75, .45), 20, 1.4),
              softbox('d3', (17, 11), (0, -2.4, 2.8), (0, -14, 2.6), (1, .50, .17), 1.15, 2.0), softbox('d4', (5, 2), (0, -14, 8), (0, -14, 2), (1, .8, .6), 6, 1.4)]
        dc = bpy.data.collections.new('drops'); [dc.objects.link(d[0]) for d in drops.d]
    if shot == 's4':
        rng = np.random.default_rng(5)
        R = [((-3.0, .5, 3.35), .95, (.05, -.05, .05), (.12, .1, .2), (1.1, .2, .3)), ((2.75, .9, 1.55), 1.05, (-.04, -.04, .06), (-.1, .15, .1), (1.0, -.5, .8)),
             ((3.1, -.6, 4.3), .62, (-.05, -.06, .03), (.2, -.1, .1), (1.4, -.3, 0)), ((-2.3, -1.2, .95), .58, (.03, -.02, .07), (.1, .2, -.1), (.8, .4, 2)),
             ((-1.95, -5.2, 3.35), .50, (-.08, -.12, .03), (.2, .2, .1), (1.3, .6, 1)), ((5.2, 1.5, 3.2), .8, (-.05, 0, .05), (.1, .1, .1), (1.2, -.7, 2)), ((-5.4, 1.2, 1.7), .85, (.05, 0, .06), (.1, -.1, .1), (1.2, .7, 1))]
        for i, (l, sc, v, w_, r) in enumerate(R): fl.add(rose(mat, i), l, sc, v, w_, r)
        kinds = [petal(mat, i) for i in range(7)]
        for k in kinds: k.location = (0, 0, -50)
        for i in range(46):
            y = rng.uniform(-7.5, 2.2); side = rng.choice([-1, 1]); wide = 1.35 + .28 * (y + 7.5) * .6
            o = link(bpy.data.objects.new('p', kinds[i % 7].data))
            fl.add(o, (side * rng.uniform(wide * .62, wide + 1.9), y, rng.uniform(.4, 5.0)), rng.uniform(.26, .56), (rng.uniform(-.1, .1), -.10, rng.uniform(-.10, .12)), tuple(rng.uniform(-.9, .9, 3)), tuple(rng.uniform(0, 6, 3)))
        liquid = gold('liquidgold', .07, (1.0, .57, .20, 1))
        L['w1'] = softbox('w1', (16, 3), (0, -4, 13), (0, 6, 4), (1, .74, .42), 4.4, 1.6)
        L['w2'] = softbox('w2', (3, 10), (-12, -2, 5), (0, 6, 4), (1, .64, .32), 6, 1.6)
        L['w3'] = softbox('w3', (3, 10), (12, 0, 5), (0, 6, 4), (1, .70, .40), 4.5, 1.6)
        L['w4'] = softbox('w4', (18, 3), (0, 12, 10), (0, 6, 4), (1, .58, .26), 6.5, 1.5)
        for k in ('w1', 'w2', 'w3', 'w4'): P0[k] = L[k]['pw']
        st = {}
        def wave(k):
            import gc
            fnm = f'{WAVE}/s{k:04d}.npz'
            if 'o' in st: d = st['o'].data; bpy.data.objects.remove(st['o']); bpy.data.meshes.remove(d)
            z = np.load(fnm); V_, F_ = z['v'], z['f']; me = bpy.data.meshes.new('wave')
            me.vertices.add(len(V_)); me.vertices.foreach_set('co', V_.astype(np.float32).ravel())
            me.loops.add(len(F_) * 3); me.loops.foreach_set('vertex_index', F_.astype(np.int32).ravel())
            me.polygons.add(len(F_)); me.polygons.foreach_set('loop_start', np.arange(0, len(F_) * 3, 3, dtype=np.int32))
            me.update(calc_edges=True); me.shade_smooth(); me.materials.append(liquid)
            st['o'] = link(bpy.data.objects.new('wave', me)); st['o'].location = (.6, 1.4, 0); st['o'].scale = (1.38, 1, 1)
            [l.light_linking.receiver_collection.objects.link(st['o']) for l in list(L.values())[:1] if l.light_linking.receiver_collection]
            rc = L['w1'].light_linking.receiver_collection; rc.objects.link(st['o'])
    if shot == 's2':
        finish(L, pl, gr)
        for o in dl: o.light_linking.receiver_collection = dc
    else: finish(L, pl, gr)
    link_label()

    def frame(f):
        """f is local to the shot; blender frame = f+10"""
        cam_key(cam, foc, f, lambda q: fn(q))
        for ob in (cam, foc): pass
        a = math.atan2(cam.location.x, -cam.location.y)
        rig.rotation_euler[2] = a
        t = f / FPS
        if shot == 's2':
            n = CUTS['s2'][1] - CUTS['s2'][0]; q = f / n
            rim = ss(.18, .52, q); glow = ss(.50, .86, q)
            for k in ('s1', 's2', 's3', 's4', 'r1', 'r2'): setp(L[k], P0[k] * rim)
            setp(L['back'], P0['back'] * mix(.04, 1, glow)); setp(L['front'], P0['front'] * glow); setp(L['f1'], P0['f1'] * glow); setp(L['f2'], P0['f2'] * glow); setp(L['top'], P0['top'] * rim)
            for o in LL.values(): setp(o, 2.6 * ss(.62, .95, q))
            drops.set(t, f)
        if shot == 's3':
            setp(LL['la'], 2.6)
            root.rotation_euler[2] = math.radians(mix(-26, 0, ss(0, 1, f / 126)))
            # travelling strips: highlights run along the crystal edges as we orbit
            for k, ph in (('s1', 0), ('s2', 1.6), ('s3', 3.1), ('s4', 4.7)):
                L[k].location.z = 2.8 + 1.5 * math.sin(t * 1.5 + ph); setp(L[k], P0[k] * (1 + .45 * math.sin(t * 2.1 + ph)))
        if shot == 's4':
            fl.set(t, f); wave(min(max(f + 1, 1), 118))
            k_ = ss(0, 10, f); die = 1 - ss(108, 117, f)
            for k in L: setp(L[k], P0[k] * die * (k_ if k[0] == 'w' else 1))
            setp(L['back'], P0['back'] * 1.25 * die)
            for o in LL.values(): setp(o, 2.6 * die)
        if shot == 's5':
            rim = ss(4, 30, f); glow = ss(22, 70, f)
            for k in ('s1', 's3'): setp(L[k], P0[k] * .8 * glow)
            for k in ('s2', 's4', 'r1', 'r2'): setp(L[k], P0[k] * 1.3 * rim)
            setp(L['top'], P0['top'] * rim); setp(L['back'], P0['back'] * mix(.0, 1.1, glow))
            for k in ('front', 'f1', 'f2'): setp(L[k], P0[k] * .8 * glow)
            for i, o in enumerate(LL.values()): setp(o, 2.6 * ss(34, 74, f))
        # frontal views: bring the engraving's card in front of the weak fill card that would otherwise block it
        near = {'s2': 1.0, 's3': ss(98, 112, f), 's4': ss(38, 58, f), 's5': 1.0}.get(shot, 0)
        LL['la'].location.y = mix(-18, -14, near)
        pw = LL['la'].data.materials[0].node_tree.nodes['POWER'].outputs[0]; pw.default_value *= mix(1, .62, near)
        s.frame_set(f)
    return s, frame
