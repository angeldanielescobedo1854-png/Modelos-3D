"""Perfume spot — shared scene library (Blender 'bpy' module, Cycles)."""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector, Matrix, Euler, noise

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 24
BRAND = os.environ.get('BRAND', 'AURÉVIE')          # the one place the name lives: engraving, cap monogram, end title

# ---------------------------------------------------------------- basics
def reset(w=1280, h=720, spp=48):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    c = s.cycles
    c.device = 'CPU'
    c.samples = spp
    c.use_adaptive_sampling = True
    c.adaptive_threshold = 0.05
    c.adaptive_min_samples = 8
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = 14
    c.transmission_bounces = 12
    c.glossy_bounces = 5
    c.diffuse_bounces = 2
    c.transparent_max_bounces = 8
    c.volume_bounces = 0
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.sample_clamp_indirect = 6
    c.sample_clamp_direct = 0
    c.blur_glossy = 0.4
    s.render.resolution_x, s.render.resolution_y = w, h
    s.render.resolution_percentage = 100
    s.render.fps = FPS
    s.render.film_transparent = True
    c.film_transparent_glass = False
    s.render.use_persistent_data = True
    s.render.image_settings.media_type = 'MULTI_LAYER_IMAGE'
    s.render.image_settings.file_format = 'OPEN_EXR_MULTILAYER'
    s.render.image_settings.color_depth = '16'
    s.render.image_settings.exr_codec = 'DWAA'
    s.view_layers[0].use_pass_z = True
    s.view_settings.view_transform = 'Raw'
    w_ = bpy.data.worlds.new('W'); s.world = w_
    w_.use_nodes = True
    w_.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    return s

def link(o, parent=None):
    bpy.context.scene.collection.objects.link(o)
    if parent: o.parent = parent
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); o.location = loc
    return link(o, parent)

def mesh_obj(name, verts, faces, mat=None, parent=None, smooth=False):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces]); m.update()
    if smooth: m.shade_smooth()
    if mat: m.materials.append(mat)
    return link(bpy.data.objects.new(name, m), parent)

def bevel(o, w, seg=3, angle=20):
    b = o.modifiers.new('b', 'BEVEL'); b.width = w; b.segments = seg
    b.limit_method = 'ANGLE'; b.angle_limit = math.radians(angle); b.harden_normals = True
    o.data.shade_smooth()
    return o

def key(o, path, frame, value, index=-1, interp='BEZIER'):
    if index >= 0:
        getattr(o, path)[index] = value
    else:
        setattr(o, path, value)
    o.keyframe_insert(path, frame=frame, index=index)

# ---------------------------------------------------------------- materials
class NT:
    def __init__(s, name):
        s.mat = bpy.data.materials.new(name); s.mat.use_nodes = True
        s.t = s.mat.node_tree; s.t.nodes.clear()
        s.out = s.n('ShaderNodeOutputMaterial')
    def n(s, t, inp={}, **kw):
        x = s.t.nodes.new(t)
        for k, v in kw.items(): setattr(x, k, v)
        for k, v in inp.items():
            if isinstance(v, bpy.types.NodeSocket): s.t.links.new(v, x.inputs[k])
            else: x.inputs[k].default_value = v
        return x
    def l(s, a, b): s.t.links.new(a, b)

def principled(name, bump=None, **inp):
    m = NT(name); p = m.n('ShaderNodeBsdfPrincipled', {k.replace('_', ' '): v for k, v in inp.items()})
    m.l(p.outputs[0], m.out.inputs[0]); m.p = p
    return m

def gold(name='gold', rough=0.12, color=(1.0, 0.60, 0.25, 1), brushed=0.0):
    m = principled(name, Base_Color=color, Metallic=1.0, Roughness=rough)
    if 'Specular Tint' in m.p.inputs: m.p.inputs['Specular Tint'].default_value = (1, .9, .72, 1)
    tc = m.n('ShaderNodeTexCoord')
    ns = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 9, 'Detail': 4})
    mr = m.n('ShaderNodeMapRange', {'Value': ns.outputs[0], 'To Min': rough * .7, 'To Max': rough * 1.5})
    m.l(mr.outputs[0], m.p.inputs['Roughness'])
    return m.mat

def dark_glass(name, tint=(1, 1, 1, 1), absorb=(.5, .1, .1), density=1.0, ior=1.5, rough=0.0):
    """Real dielectric with Beer-Lambert absorption: thin parts glow, thick parts go black."""
    m = NT(name)
    g = m.n('ShaderNodeBsdfGlass', {'Color': tint, 'Roughness': rough, 'IOR': ior})
    v = m.n('ShaderNodeVolumeAbsorption', {'Color': (*absorb, 1), 'Density': density})
    m.l(g.outputs[0], m.out.inputs['Surface']); m.l(v.outputs[0], m.out.inputs['Volume'])
    return m.mat

def softbox(name, size, loc, target, color, power, fall=1.6, parent=None, camera=False, diffuse=True, aim=True):
    """Textured softbox: emission falls off toward its edges, so reflections roll off like real strip boxes."""
    m = NT(name)
    uv = m.n('ShaderNodeTexCoord')
    sep = m.n('ShaderNodeSeparateXYZ', {0: uv.outputs['UV']})
    def tri(s):
        a = m.n('ShaderNodeMath', {0: s, 1: 0.5}, operation='SUBTRACT')
        b = m.n('ShaderNodeMath', {0: a.outputs[0]}, operation='ABSOLUTE')
        c = m.n('ShaderNodeMath', {0: b.outputs[0], 1: 2.0}, operation='MULTIPLY')
        d = m.n('ShaderNodeMath', {0: c.outputs[0], 1: 2.2}, operation='POWER')
        e = m.n('ShaderNodeMath', {0: 1.0, 1: d.outputs[0]}, operation='SUBTRACT', use_clamp=True)
        return m.n('ShaderNodeMath', {0: e.outputs[0], 1: fall}, operation='POWER').outputs[0]
    k = m.n('ShaderNodeMath', {0: tri(sep.outputs[0]), 1: tri(sep.outputs[1])}, operation='MULTIPLY')
    val = m.n('ShaderNodeValue'); val.name = 'POWER'; val.outputs[0].default_value = power
    st = m.n('ShaderNodeMath', {0: k.outputs[0], 1: val.outputs[0]}, operation='MULTIPLY')
    geo = m.n('ShaderNodeNewGeometry')
    fr = m.n('ShaderNodeMath', {0: 1.0, 1: geo.outputs['Backfacing']}, operation='SUBTRACT')
    st2 = m.n('ShaderNodeMath', {0: st.outputs[0], 1: fr.outputs[0]}, operation='MULTIPLY')
    em = m.n('ShaderNodeEmission', {'Color': (*color, 1), 'Strength': st2.outputs[0]})
    tr = m.n('ShaderNodeBsdfTransparent')                       # cards are see-through from behind
    mx = m.n('ShaderNodeMixShader', {0: geo.outputs['Backfacing'], 1: em.outputs[0], 2: tr.outputs[0]})
    m.l(mx.outputs[0], m.out.inputs[0])
    w, h = size[0] / 2, size[1] / 2
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    u = me.uv_layers.new(); 
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]): u.data[i].uv = c
    me.materials.append(m.mat)
    o = link(bpy.data.objects.new(name, me), parent)
    o.location = loc
    if aim:
        d = Vector(target) - Vector(loc)
        o.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler() if False else d.to_track_quat('Z', 'Y').to_euler()
    o.visible_camera = camera; o.visible_diffuse = diffuse; o.visible_shadow = False
    o['pw'] = power
    return o

def power(o, frame, v):
    s = o.data.materials[0].node_tree.nodes['POWER'].outputs[0]
    s.default_value = v; s.keyframe_insert('default_value', frame=frame)

# ---------------------------------------------------------------- text
_fonts = {}
def font(n):
    if n not in _fonts or True:
        _fonts[n] = bpy.data.fonts.load(os.path.join(ROOT, 'fonts', n + '.ttf'), check_existing=True)
    return _fonts[n]

def text(body, size, mat, fnt='Display', extrude=.02, bev=.004, spacing=1.0, parent=None, align='CENTER', res=10):
    c = bpy.data.curves.new(body, 'FONT'); c.body = body; c.font = font(fnt); c.size = size
    c.extrude = extrude; c.bevel_depth = bev; c.bevel_resolution = 2; c.space_character = spacing
    c.align_x = align; c.align_y = 'CENTER'; c.resolution_u = res
    c.materials.append(mat)
    return link(bpy.data.objects.new(body, c), parent)

def fit(o, width, max_size):
    """scale the type so the word fills `width`, never taller than max_size"""
    bpy.context.view_layer.update(); o.data.size = min(max_size, o.data.size * width / o.dimensions.x); bpy.context.view_layer.update(); return o

# ---------------------------------------------------------------- the bottle
BW, BD, BH = 2.16, 1.06, 2.86          # body
CH = .30                               # vertical chamfer
SH = .26                               # shoulder height
Z_TOP = BH
def octa(w, d, c, z):
    x, y = w / 2, d / 2
    return [(-x + c, -y, z), (x - c, -y, z), (x, -y + c, z), (x, y - c, z),
            (x - c, y, z), (-x + c, y, z), (-x, y - c, z), (-x, -y + c, z)]

def loft(rings, flip=False):
    v, f = [], []
    n = len(rings[0])
    for r in rings: v += r
    for i in range(len(rings) - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            f.append((a, b, b + n, a + n))
    f.append(tuple(reversed(range(n)))); f.append(tuple(range((len(rings) - 1) * n, len(rings) * n)))
    if flip: f = [tuple(reversed(q)) for q in f]
    return v, f

def lathe(profile, seg=128, flute=None):
    """profile: [(r,z,flute_weight)]"""
    v, f = [], []
    for r, z, w in profile:
        for j in range(seg):
            a = 2 * math.pi * j / seg
            rr = r - (flute[1] * w * (0.5 - 0.5 * math.cos(flute[0] * a)) ** 0.6 if flute else 0)
            v.append((rr * math.cos(a), rr * math.sin(a), z))
    n = len(profile)
    for i in range(n - 1):
        for j in range(seg):
            a, b = i * seg + j, i * seg + (j + 1) % seg
            f.append((a, b, b + seg, a + seg))
    f.append(tuple(reversed(range(seg)))); f.append(tuple(range((n - 1) * seg, n * seg)))
    return v, f

def bottle(parent=None):
    root = empty('Bottle', parent=parent)
    M = {
        'glass': dark_glass('glass', absorb=(.46, .22, .20), density=4.6, ior=1.52),
        'juice': dark_glass('juice', absorb=(.62, .335, .04), density=3.6, ior=1.36),
        'gold': gold('gold', .09),
        'goldsatin': gold('goldsatin', .24, (1.0, .64, .25, 1)),
        'black': principled('black', Base_Color=(.004, .003, .003, 1), Roughness=.05, Coat_Weight=1.0, Coat_Roughness=.02).mat,
    }
    # --- outer crystal block, stepped facets at foot and shoulder
    outer = loft([octa(BW - .16, BD - .16, CH - .03, 0), octa(BW, BD, CH, .09),
                  octa(BW, BD, CH, BH - SH), octa(BW - .62, BD - .34, CH * .72, BH)])
    # --- cavity: rounded, thick crystal floor (heavy base)
    t, base = .17, .42
    def rr(w, d, r, z, seg=8):
        pts = []
        for cx, cy, a0 in ((w/2 - r, -d/2 + r, -90), (w/2 - r, d/2 - r, 0), (-w/2 + r, d/2 - r, 90), (-w/2 + r, -d/2 + r, 180)):
            for k in range(seg + 1):
                a = math.radians(a0 + 90 * k / seg); pts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        return pts
    iw, id_ = BW - 2 * t, BD - 2 * t
    def cav(e, zmax, close=True):
        rings = []
        for k in range(7):                                      # rounded floor
            a = math.pi / 2 * k / 6; q = .16
            ins = q * (1 - math.sin(a)); rings.append(rr(iw - 2 * ins + 2 * e, id_ - 2 * ins + 2 * e, max(.3 - ins, .05), base + q * (1 - math.cos(a)) - e))
        top = BH - SH - .10
        if zmax <= top:
            rings.append(rr(iw + 2 * e, id_ + 2 * e, .3, zmax))
        else:
            rings.append(rr(iw + 2 * e, id_ + 2 * e, .3, top))
            for k in range(1, 7):
                a = math.pi / 2 * k / 6
                rings.append(rr(iw - .75 * (1 - math.cos(a)), id_ - .36 * (1 - math.cos(a)), .28 - .1 * k / 6, top + .2 * math.sin(a)))
        return rings
    v1, f1 = outer
    ob = mesh_obj('crystal_outer', v1, f1, M['glass'], root)
    bevel(ob, .022, 3, 12)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); 
    # join cavity (flipped normals) into the same solid so absorption is bounded properly
    v2, f2 = loft(cav(0, 99), flip=True)
    bm = bmesh.new(); bm.from_mesh(me); off = [bm.verts.new(p) for p in v2]
    for q in f2: 
        nf = bm.faces.new([off[i] for i in q]); nf.smooth = True
    me2 = bpy.data.meshes.new('crystal'); bm.to_mesh(me2); bm.free(); me2.materials.append(M['glass'])
    bpy.data.objects.remove(ob); crystal = link(bpy.data.objects.new('crystal', me2), root)
    es = crystal.modifiers.new('wn', 'WEIGHTED_NORMAL'); es.keep_sharp = True
    # --- the juice
    v, f = loft(cav(.004, 2.44)); j = mesh_obj('juice', v, f, M['juice'], root, smooth=True)
    b = j.modifiers.new('e', 'EDGE_SPLIT'); b.split_angle = math.radians(50)
    # --- collar : two polished rings + satin groove
    z = BH
    col = [(.50, z - .02), (.515, z), (.515, z + .05), (.50, z + .065), (.455, z + .07), (.455, z + .11), (.49, z + .115), (.50, z + .13), (.50, z + .17), (.49, z + .185), (.3, z + .186)]
    v, f = lathe([(r, q, 0) for r, q in col], 128); c = mesh_obj('collar', v, f, M['gold'], root); bevel(c, .006, 2, 25)
    # --- cap : fluted gold column, polished crown
    z0, z1 = z + .195, z + 1.30; R = .47
    prof = [(R - .02, z0, 0), (R, z0 + .015, 0), (R, z0 + .10, 0), (R - .018, z0 + .112, 0), (R - .018, z0 + .13, 0), (R, z0 + .142, .0), (R, z0 + .165, 1)]
    prof += [(R, z1 - .165, 1), (R, z1 - .142, 0), (R - .018, z1 - .13, 0), (R - .018, z1 - .112, 0), (R, z1 - .10, 0), (R, z1 - .02, 0), (R - .02, z1, 0), (R - .09, z1 + .004, 0), (R - .10, z1 - .012, 0)]
    v, f = lathe(prof, 48 * 12, flute=(48, .026)); c = mesh_obj('cap', v, f, M['gold'], root); c.data.shade_smooth()
    e = c.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = math.radians(38)
    v, f = lathe([(R - .1, z1 - .02, 0), (R - .1, z1 - .008, 0)], 96); mesh_obj('capinlay', v, f, M['black'], root)
    vt = text(BRAND[0], .5, M['gold'], extrude=.006, bev=.002, parent=root); vt.location = (0, 0, z1 - .004)
    # --- front lettering, solid gold set into the crystal
    y = -BD / 2
    t1 = fit(text(BRAND, .40, M['gold'], 'DisplayText', extrude=.016, bev=.007, spacing=1.10, parent=root), 1.38, .40)
    t1.location = (0.015, y - .008, 1.60); t1.rotation_euler = (math.pi / 2, 0, 0)
    t2 = text('EXTRAIT DE PARFUM', .088, M['gold'], 'Sans', extrude=.006, bev=.0025, spacing=1.55, parent=root)
    t2.location = (0.0, y - .004, 1.20); t2.rotation_euler = (math.pi / 2, 0, 0)
    bpy.context.view_layer.update()
    # hairline rule between
    v, f = loft([octa(.44, .012, .002, 0), octa(.44, .012, .002, .009)]); r = mesh_obj('rule', v, f, M['gold'], root); r.location = (0, y - .002, 1.335)
    return root, M

def platform(radius=2.6, gold_mat=None):
    m = NT('floor')
    tc = m.n('ShaderNodeTexCoord')
    ns = m.n('ShaderNodeTexNoise', {'Vector': tc.outputs['Object'], 'Scale': 1.3, 'Detail': 6, 'Roughness': .65})
    mr = m.n('ShaderNodeMapRange', {'Value': ns.outputs[0], 'From Min': .3, 'From Max': .7, 'To Min': .035, 'To Max': .13})
    p = m.n('ShaderNodeBsdfPrincipled', {'Base Color': (.0035, .0028, .003, 1), 'Roughness': mr.outputs[0], 'IOR': 1.75})
    m.l(p.outputs[0], m.out.inputs[0])
    v, f = lathe([(radius - .02, -.30, 0), (radius, -.28, 0), (radius, -.05, 0), (radius - .05, 0, 0)], 256)
    o = mesh_obj('platform', v, f, m.mat); o.data.shade_smooth(); e = o.modifiers.new('e', 'EDGE_SPLIT'); e.split_angle = .4
    if gold_mat:
        v, f = lathe([(radius - .01, -.115, 0), (radius + .018, -.11, 0), (radius + .018, -.08, 0), (radius - .01, -.075, 0)], 256)
        mesh_obj('platring', v, f, gold_mat)
    # wide black floor below
    g = mesh_obj('ground', [(-60, -60, -.30), (60, -60, -.30), (60, 60, -.30), (-60, 60, -.30)], [(0, 1, 2, 3)], m.mat)
    return o, g

def camera(lens=70, fstop=2.0, focus=None):
    c = bpy.data.cameras.new('Cam'); c.lens = lens; c.sensor_width = 36
    o = link(bpy.data.objects.new('Cam', c)); bpy.context.scene.camera = o
    c.dof.use_dof = True; c.dof.aperture_fstop = fstop
    c.clip_start = .02; c.clip_end = 300
    if focus: c.dof.focus_object = focus
    return o

def aim(cam, target, roll=0.0):
    d = Vector(target) - cam.location
    q = d.to_track_quat('-Z', 'Y')
    cam.rotation_mode = 'QUATERNION'
    from mathutils import Quaternion
    cam.rotation_quaternion = q @ Quaternion((0, 0, 1), roll)

def studio(back=4.6, side=24, rim=30, front=.45, top=7, rig=None):
    '''The standing light plan. Back glow travels with the camera rig, the strips are fixed in the world.'''
    warm, amb, L = (1, .78, .52), (1, .66, .30), {}
    L['back'] = softbox('back', (2.5, 3.3), (0, 3.0, 1.05), (0, 0, 1.3), amb, back, 3.2, rig)
    L['front'] = softbox('front', (9, 5), (2.2, -16, 2.2), (0, 0, 1.6), warm, front, 1.2, rig)
    for n, a, p, w in (('s1', 58, side, .5), ('s2', 122, rim, .4), ('s3', -58, side, .5), ('s4', -122, rim, .4)):
        A = math.radians(a)                      # a measured from the front (-Y)
        L[n] = softbox(n, (w, 7), (5 * math.sin(A), -5 * math.cos(A), 2.8), (0, 0, 1.9), warm, p, 1.5)
    for n, a in (('r1', 91), ('r2', -91)):       # the pair the 45-degree chamfers mirror when seen from the front
        A = math.radians(a); L[n] = softbox(n, (.34, 7.5), (5.5 * math.sin(A), -5.5 * math.cos(A), 2.6), (0, 0, 2.0), (1, .64, .30), rim * .62, 2.2)
    for n, a in (('f1', 42), ('f2', -42)):
        A = math.radians(a)
        L[n] = softbox(n, (8, 6), (15 * math.sin(A), -15 * math.cos(A), 3), (0, 0, 1.6), warm, front, 1.6)
    L['top'] = softbox('top', (4, 2), (0, .5, 8), (0, 0, 1.5), warm, top, 1.5)
    return L

def exclude_from(lights, objs):
    """Light-link: these softboxes light everything except objs (keeps hard card shapes out of the floor)."""
    c = bpy.data.collections.new('recv')
    for o in bpy.context.scene.objects:
        if o.type in ('MESH', 'FONT') and o not in objs and 'pw' not in o: c.objects.link(o)
    for l in lights: l.light_linking.receiver_collection = c
