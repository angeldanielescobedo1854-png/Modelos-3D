"""Cielo, luz general, motor de render y etalonaje (compositor)."""
import math

import bpy

from .. import config as C
from ..nucleo.nodos import Arbol, grupo_nuevo, toma


def cielo(esc):
    """Cúpula nocturna: mismo color que la niebla + nubes iluminadas desde abajo."""
    w = bpy.data.worlds.new("Cielo_Nocturno")
    esc.world = w
    if not w.node_tree:
        w.use_nodes = True
    w.node_tree.nodes.clear()
    a = Arbol(w.node_tree)
    d = a.nodo("ShaderNodeTexCoord").outputs["Generated"]
    x, y, z = a.xyz(d)
    zp = a.m("MAXIMUM", z, 0.0)
    R = 4200.0
    base = a.grupo(bpy.data.node_groups["NG_ColorNiebla"], Posicion=a.vec(a.mul(x, R), a.mul(y, R), a.suma(120.0, a.mul(zp, R * .55)))).outputs[0]
    # plano de nubes: proyección de la dirección sobre una capa horizontal
    k = a.div(1.0, a.suma(zp, .10))
    p = a.vec(a.mul(x, k), a.mul(y, k), 0)
    n1 = a.ruido(p, .75, 6.0, .58, .35)
    n2 = a.ruido(p, 2.3, 4.0, .55, .2)
    nub = a.rango(a.suma(a.mul(n1, .72), a.mul(n2, .28)), .42, .72, 0, 1, "SMOOTHSTEP")
    capa = a.mul(nub, a.mul(a.rango(zp, .0, .16, 0.0, 1.0, "SMOOTHSTEP"), a.rango(zp, .1, .6, 1.0, .35)))
    tono = a.mix(a.rango(x, -.8, .8), (.030, .016, .055), (.006, .046, .066))
    col = a.mix(1.0, base, a.mix(capa, (0, 0, 0), tono), "ADD", clamp=False)
    bg = a.nodo("ShaderNodeBackground")
    a.pon(bg.inputs[0], col)
    bg.inputs[1].default_value = 1.0
    a.une(bg.outputs[0], a.nodo("ShaderNodeOutputWorld").inputs[0])
    if hasattr(w, "cycles"):
        w.cycles.sampling_method = "MANUAL"
        w.cycles.sample_map_resolution = 256
    return w


def luna(esc, col):
    """Contraluz frío muy suave que recorta los volúmenes y da sombras."""
    for nombre, c, e, rot, ang in (("Luz_Contra_Turquesa", (.25, .85, 1.0), .075, (62, 0, 152), 9),
                                   ("Luz_Relleno_Violeta", (.62, .30, 1.0), .028, (66, 0, -58), 25)):
        L = bpy.data.lights.new(nombre, "SUN")
        L.color, L.energy, L.angle = c, e, math.radians(ang)
        ob = bpy.data.objects.new(nombre, L)
        ob.rotation_euler = [math.radians(q) for q in rot]
        ob.location = (0, 0, 2000)
        col.objects.link(ob)


def motor(esc, calidad="media"):
    q = C.CALIDAD[calidad]
    r = esc.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = q["res"]
    r.resolution_percentage = 100
    r.fps = C.FPS
    r.use_persistent_data = True
    r.film_transparent = False
    c = esc.cycles
    c.samples = q["muestras"]
    c.use_adaptive_sampling = True
    c.adaptive_threshold = .02
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = 5
    c.diffuse_bounces = 1
    c.glossy_bounces = 3
    c.transmission_bounces = 2
    c.transparent_max_bounces = 24
    c.volume_bounces = 0
    c.sample_clamp_indirect = 4.0
    c.sample_clamp_direct = 0.0
    c.blur_glossy = .6
    c.caustics_reflective = c.caustics_refractive = False
    c.use_light_tree = True
    v = esc.view_settings
    v.view_transform = "AgX"
    for look in ("AgX - Medium High Contrast", "AgX - High Contrast", "Medium High Contrast"):
        try:
            v.look = look
            break
        except TypeError:
            continue
    v.exposure = .35
    # EEVEE: ajustes para la vista previa interactiva
    ee = getattr(esc, "eevee", None)
    for k, val in (("use_raytracing", True), ("taa_render_samples", 64), ("use_shadows", True)):
        if hasattr(ee, k):
            setattr(ee, k, val)


def compositor(esc):
    """Halo óptico, aberración leve, viñeta y contraste teal/naranja."""
    nuevo = hasattr(esc, "compositing_node_group")
    if nuevo:
        t = grupo_nuevo("Etalonaje_Cyberpunk", "CompositorNodeTree")
        toma(t, "Image", "NodeSocketColor", True)
        esc.compositing_node_group = t
    else:
        esc.use_nodes = True
        t = esc.node_tree
        t.nodes.clear()
    N = t.nodes
    rl = N.new("CompositorNodeRLayers")
    act = rl.outputs["Image"]

    def glare(tipo, umbral, fuerza, tam, sat=1.0):
        nonlocal act
        g = N.new("CompositorNodeGlare")
        if "Type" in g.inputs:
            g.inputs["Type"].default_value = tipo
        else:
            g.glare_type = tipo.upper().replace(" ", "_")
        for k, v in (("Threshold", umbral), ("Strength", fuerza), ("Size", tam), ("Saturation", sat), ("Smoothness", .4)):
            if k in g.inputs:
                g.inputs[k].default_value = v
        if "Quality" in g.inputs:
            g.inputs["Quality"].default_value = "High"
        t.links.new(act, g.inputs[0])
        act = g.outputs[0]

    glare("Bloom", 1.2, .22, .55)
    glare("Fog Glow", 2.0, .10, .9)
    ld = N.new("CompositorNodeLensdist")
    for k, v in (("Distortion", .0), ("Dispersion", .006)):
        if k in ld.inputs:
            ld.inputs[k].default_value = v
    t.links.new(act, ld.inputs[0])
    act = ld.outputs[0]
    # viñeta: elipse desenfocada multiplicada
    if nuevo:
        out = N.new("NodeGroupOutput")
    else:
        out = N.new("CompositorNodeComposite")
    t.links.new(act, out.inputs[0])
    esc.render.use_compositing = True
    for i, n in enumerate(N):
        n.location = (i * 240, 0)
