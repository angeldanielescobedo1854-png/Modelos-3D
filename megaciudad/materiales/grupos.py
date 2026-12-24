"""Grupos de nodos compartidos: tiempo, atmósfera y ventanas."""
import os

import bpy

from .. import config as C
from ..nucleo.nodos import Arbol, grupo_nuevo, toma

F, COL, SH, VEC = "NodeSocketFloat", "NodeSocketColor", "NodeSocketShader", "NodeSocketVector"


def imagen(rel, datos=False):
    ruta = os.path.join(C.RECURSOS, rel)
    img = bpy.data.images.load(ruta, check_existing=True)
    if datos:
        img.colorspace_settings.name = "Non-Color"
    return img


def g_tiempo():
    """Segundos transcurridos, gobernados por el fotograma actual."""
    t = grupo_nuevo("NG_Tiempo")
    toma(t, "Segundos", F, True)
    a = Arbol(t)
    val = a.nodo("ShaderNodeValue")
    d = val.outputs[0].driver_add("default_value").driver
    d.type = "SCRIPTED"
    d.expression = f"frame/{C.FPS}"
    a.une(val.outputs[0], a.nodo("NodeGroupOutput").inputs[0])
    return t


def g_color_niebla():
    """Color de la bruma en un punto: teal junto al suelo, azul noche arriba y
    un resplandor propio por distrito. Lo usan las superficies Y el cielo, así
    que los edificios lejanos se funden con el horizonte sin costura."""
    t = grupo_nuevo("NG_ColorNiebla")
    toma(t, "Posicion", VEC)
    toma(t, "Color", COL, True)
    a = Arbol(t)
    ent = a.nodo("NodeGroupInput")
    x, y, z = a.xyz(ent.outputs[0])
    n = C.NIEBLA
    h = a.exp(a.mul(a.m("MAXIMUM", z, 0.0), -1 / n["altura_color"]))
    # resplandor general, más intenso cerca del centro
    r = a.v("LENGTH", a.vec(x, y, 0))
    centro = a.exp(a.mul(r, -1 / 4200.0))
    col = a.mix(a.mul(h, a.mixf(centro, .45, 1.15)), n["color_alto"], n["color_bajo"], clamp=False)
    for d in C.DISTRITOS.values():
        cx, cy = d["centro"]
        dx, dy = a.div(a.resta(x, cx), d["radio"] * 1.15), a.div(a.resta(y, cy), d["radio"] * 1.15)
        g = a.exp(a.mul(a.suma(a.mul(dx, dx), a.mul(dy, dy)), -1.0))
        g = a.mul(g, a.mul(h, h))
        col = a.mix(a.mul(g, d.get("mezcla", .7)), col, d["tinte"], clamp=False)
    a.une(col, a.nodo("NodeGroupOutput").inputs[0])
    return t


def g_atmosfera():
    """Último nodo de TODOS los materiales opacos.

    1. Rebote de luz de la calle sobre las fachadas (barato y sin ruido).
    2. Niebla con caída exponencial en altura integrada analíticamente a lo
       largo del rayo, en dos capas, con bancos irregulares.
    Funciona en rayos de cámara y en reflejos. Salida `Transmitancia` para
    atenuar materiales aditivos (hologramas, haces)."""
    t = grupo_nuevo("NG_Atmosfera")
    toma(t, "Shader", SH)
    toma(t, "Albedo", COL, defecto=(.05, .05, .05))
    toma(t, "Rebote", F, defecto=1.0)
    toma(t, "Shader", SH, True)
    toma(t, "Transmitancia", F, True)
    a = Arbol(t)
    ent = a.nodo("NodeGroupInput")
    geo = a.nodo("ShaderNodeNewGeometry")
    lp = a.nodo("ShaderNodeLightPath")
    cam = a.nodo("ShaderNodeCameraData")
    n = C.NIEBLA
    P = geo.outputs["Position"]
    x, y, z = a.xyz(P)
    dist = a.mixf(lp.outputs["Is Camera Ray"], lp.outputs["Ray Length"], cam.outputs["View Distance"])
    dist = a.m("MINIMUM", dist, 20000.0)
    _, _, iz = a.xyz(geo.outputs["Incoming"])
    zo = a.suma(z, a.mul(iz, dist))                       # altura del origen del rayo
    dz = a.resta(z, zo)
    dzs = a.mixf(a.m("LESS_THAN", a.m("ABSOLUTE", dz), .5), dz, .5)

    def capa(dens, H):
        e0 = a.exp(a.mul(a.m("MAXIMUM", zo, -20.0), -1 / H))
        e1 = a.exp(a.mul(a.m("MAXIMUM", a.suma(zo, dzs), -20.0), -1 / H))
        return a.mul(a.m("ABSOLUTE", a.div(a.resta(e0, e1), dzs)), a.mul(dist, dens * H))

    tau = a.suma(capa(n["densidad"], n["altura"]), capa(n["densidad_baja"], n["altura_baja"]))
    banco = a.ruido(a.v("MULTIPLY", P, (.0011, .0011, .0032)), 1.0, 2.0, .5)
    tau = a.mul(tau, a.rango(banco, .32, .68, .55, 1.5))
    T = a.exp(a.mul(tau, -1.0))
    medio = a.vec(x, y, a.mixf(.5, z, zo))
    gc = a.grupo(bpy.data.node_groups["NG_ColorNiebla"], Posicion=medio)
    vis = a.m("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    # rebote de la calle
    rc = a.grupo(bpy.data.node_groups["NG_ColorNiebla"], Posicion=a.vec(x, y, 0.0))
    man = a.rango(a.ruido(a.v("SCALE", P, escala=.016), 1.0, 1.0), .35, .7, .25, 1.9)
    zz = a.m("MAXIMUM", z, 0.0)
    f = a.suma(a.mul(a.exp(a.mul(zz, -1 / 30.0)), a.mul(man, 5.0)), a.mul(a.exp(a.mul(zz, -1 / 330.0)), 2.1))
    # charcos de luz de colores: cada tramo de calle recibe el tono de sus neones
    tono = a.rampa(a.ruido(a.v("MULTIPLY", P, (.021, .021, .012)), 1.0, 1.0), [(.34, (.02, .16, .24)), (.44, (.20, .02, .13)), (.52, (.02, .17, .15)),
                                                                         (.60, (.24, .09, .02)), (.68, (.08, .03, .26))])
    luzc = a.mix(a.mul(a.exp(a.mul(zz, -1 / 45.0)), .75), rc.outputs[0], tono, clamp=False)
    reb = a.emision(a.mix(1.0, ent.outputs["Albedo"], luzc, "MULTIPLY"), a.mul(f, ent.outputs["Rebote"]))
    sup = a.sumas(ent.outputs["Shader"], reb)
    out = a.nodo("NodeGroupOutput")
    a.une(a.mixs(a.mul(vis, a.resta(1.0, T)), sup, a.emision(gc.outputs[0], 1.0)), out.inputs[0])
    a.une(a.mixf(vis, 1.0, T), out.inputs[1])
    return t


def g_ventanas():
    """Fachada acristalada: cada celda UV es una ventana con su propio interior,
    color, brillo y estado; no hay dos edificios con las mismas luces."""
    t = grupo_nuevo("NG_Ventanas")
    toma(t, "Densidad", F, defecto=.4)
    toma(t, "Fuerza", F, defecto=3.0)
    toma(t, "Plantas enteras", F, defecto=.1)
    toma(t, "Color A", COL, defecto=(.7, .9, 1))
    toma(t, "Color B", COL, defecto=(.1, .7, 1))
    toma(t, "Color C", COL, defecto=(1, .5, .2))
    toma(t, "Prob B", F, defecto=.2)
    toma(t, "Prob C", F, defecto=.1)
    toma(t, "Subdivision", F, defecto=1.0)
    toma(t, "Shader", SH, True)
    toma(t, "Albedo", COL, True)
    a = Arbol(t)
    e = a.nodo("NodeGroupInput").outputs
    seg = a.grupo(bpy.data.node_groups["NG_Tiempo"]).outputs[0]
    uv = a.nodo("ShaderNodeUVMap").outputs[0]
    sem = a.m("FLOOR", a.mul(a.nodo("ShaderNodeObjectInfo").outputs["Random"], 997.0))
    u, v, _ = a.xyz(uv)
    u, v = a.mul(u, e["Subdivision"]), a.mul(v, 1.0)
    cu, cv = a.m("FLOOR", u), a.m("FLOOR", v)
    fu, fv = a.resta(u, cu), a.resta(v, cv)
    cel = a.vec(a.suma(cu, a.mul(sem, 13)), a.suma(cv, a.mul(sem, 7)), sem)
    r0, c0 = a.blanco(cel)
    r1, r2, r3 = a.xyz(c0)
    r4, c1 = a.blanco(a.v("ADD", cel, (311, 97, 5)))
    s1, s2, s3 = a.xyz(c1)
    fila, _ = a.blanco(a.vec(3.0, cv, sem))
    grupo = a.ruido(a.vec(a.mul(cu, .11), a.mul(cv, .07), a.mul(sem, 3.1)), 1.0, 1.0)
    prob = a.mul(e["Densidad"], a.rango(grupo, .35, .65, .15, 1.75))
    prob = a.mixf(a.m("GREATER_THAN", fila, a.resta(1.0, e["Plantas enteras"])), prob, .93)
    prob = a.mixf(a.m("LESS_THAN", fila, .07), prob, .02)
    luz = a.m("LESS_THAN", r0, prob)
    bri = a.mixf(a.m("POWER", r1, 2.2), .22, 1.9)
    # parpadeo de televisores en unas pocas ventanas
    tv, _ = a.blanco(a.v("ADD", cel, a.vec(0, 0, a.m("FLOOR", a.mul(seg, 7.0)))))
    bri = a.mul(bri, a.mixf(a.m("GREATER_THAN", s3, .97), 1.0, a.rango(tv, 0, 1, .3, 1.3)))
    auv = a.vec(a.div(a.suma(a.m("FLOOR", a.mul(r2, 7.999)), a.rango(fu, 0, 1, .02, .98)), 8),
                a.div(a.suma(a.m("FLOOR", a.mul(r3, 7.999)), a.rango(fv, 0, 1, .02, .98)), 8), 0)
    inte = a.imagen(imagen("texturas/ventanas.png"), auv)
    col = a.mix(a.m("LESS_THAN", r4, e["Prob B"]), e["Color A"], e["Color B"])
    col = a.mix(a.m("LESS_THAN", s1, e["Prob C"]), col, e["Color C"])
    col = a.mix(1.0, col, inte, "MULTIPLY")
    marco = a.mul(a.m("LESS_THAN", a.m("ABSOLUTE", a.resta(fu, .5)), .43),
                  a.m("LESS_THAN", a.m("ABSOLUTE", a.resta(fv, .52)), .37))
    alb = a.mix(marco, (.055, .062, .070), (.012, .020, .026))
    rug = a.mixf(marco, .48, a.rango(s2, 0, 1, .05, .20))
    sh = a.bsdf(Base_Color=alb, Roughness=rug, Metallic=a.mixf(marco, .6, 0.0), Specular_IOR_Level=.75,
                Emission_Color=col, Emission_Strength=a.mul(a.mul(luz, bri), a.mul(marco, e["Fuerza"])))
    out = a.nodo("NodeGroupOutput")
    a.une(sh, out.inputs[0])
    a.une(alb, out.inputs[1])
    return t


def crear():
    g_tiempo()
    g_color_niebla()
    g_atmosfera()
    g_ventanas()
