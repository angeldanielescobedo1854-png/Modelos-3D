"""Biblioteca de materiales PBR. `material(nombre)` crea bajo demanda.

Para añadir uno nuevo basta con registrar una función en FABRICA."""
import bpy

from .. import config as C
from ..nucleo.nodos import Arbol
from .grupos import imagen

FABRICA = {}


def registra(*nombres):
    def deco(f):
        for n in nombres:
            FABRICA[n] = f
        return f
    return deco


def material(nombre):
    m = bpy.data.materials.get(nombre)
    if m:
        return m
    m = bpy.data.materials.new(nombre)
    if hasattr(m, "use_nodes") and not m.node_tree:
        m.use_nodes = True
    m.node_tree.nodes.clear()
    a = Arbol(m.node_tree)
    FABRICA[nombre](a, nombre, m)
    return m


# ----------------------------------------------------------------- comunes
def _g(n):
    return bpy.data.node_groups[n]


def seg(a):
    return a.grupo(_g("NG_Tiempo")).outputs[0]


def uvm(a):
    return a.nodo("ShaderNodeUVMap").outputs[0]


def salida(a, sh, mat=None, albedo=None, rebote=1.0, muestrea=False):
    """Cierra el material pasando por la atmósfera común."""
    g = a.grupo(_g("NG_Atmosfera"), Rebote=rebote)
    a.une(sh, g.inputs["Shader"])
    a.pon(g.inputs["Albedo"], albedo or (.04, .04, .04))
    a.une(g.outputs[0], a.nodo("ShaderNodeOutputMaterial").inputs[0])
    _muestreo(mat, muestrea)


def aditivo(a, color, fuerza, mat):
    """Luz que se suma a lo que hay detrás (hologramas, haces, vapor)."""
    g = a.grupo(_g("NG_Atmosfera"))
    a.une(a.transp(), g.inputs["Shader"])
    f = a.mul(fuerza, g.outputs["Transmitancia"])
    lp = a.nodo("ShaderNodeLightPath")
    f = a.mul(f, a.resta(1.0, lp.outputs["Is Diffuse Ray"]))
    a.une(a.sumas(a.emision(color, f), a.transp()), a.nodo("ShaderNodeOutputMaterial").inputs[0])
    _muestreo(mat, False)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "use_transparent_shadow"):
        mat.use_transparent_shadow = True


def _muestreo(mat, si):
    if mat is not None and hasattr(mat, "cycles") and hasattr(mat.cycles, "emission_sampling"):
        mat.cycles.emission_sampling = "FRONT" if si else "NONE"


def pbr(a, base, metros, tinte=(1, 1, 1), rug=(0.0, 1.0), metal=0.0, relieve=1.0, prefijo="pbr", mugre=.5, uv=None):
    """Conjunto difuso + rugosidad + normal con suciedad a gran escala."""
    uv = a.v("SCALE", uv or uvm(a), escala=1.0 / metros)
    if prefijo == "pbr":
        d, r, n = (imagen(f"pbr/{base}_Diffuse.jpg"), imagen(f"pbr/{base}_Rough.jpg", True), imagen(f"pbr/{base}_nor_gl.jpg", True))
    else:
        d, r, n = (imagen("texturas/paneles_color.jpg"), imagen("texturas/paneles_rugosidad.jpg", True),
                   imagen("texturas/paneles_normal.png", True))
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    suc = a.rango(a.ruido(a.v("MULTIPLY", pos, (.09, .09, .022)), 1.0, 3.0), .3, .7, 1 - mugre, 1.0)
    alb = a.mix(1.0, a.mix(1.0, a.imagen(d, uv), tinte, "MULTIPLY"), a.vec(suc, suc, suc), "MULTIPLY")
    ru = a.rango(a.imagen(r, uv), 0, 1, rug[0], rug[1])
    nm = a.nodo("ShaderNodeNormalMap")
    a.pon(nm.inputs["Color"], a.imagen(n, uv))
    nm.inputs["Strength"].default_value = relieve
    return a.bsdf(Base_Color=alb, Roughness=ru, Metallic=metal, Normal=nm.outputs[0]), alb


# ----------------------------------------------------------------- vidrios
VIDRIOS = {
    #                    dens  fuerza filas  color A             color B            color C           pB   pC  subdiv
    "vidrio_oficina":     (.52, 4.6, .12, (.62, .88, 1.0),   (.10, .72, 1.0),   (1.0, .55, .22),  .22, .10, 1),
    "vidrio_micro":       (.56, 4.2, .08, (.66, .90, 1.0),   (.12, .80, .95),   (1.0, .60, .28),  .25, .12, 2),
    "vidrio_residencial": (.52, 3.6, .00, (1.0, .66, .34),   (.55, .82, 1.0),   (.95, .18, .55),  .38, .07, 1),
    "vidrio_naranja":     (.56, 4.8, .12, (1.0, .42, .12),   (1.0, .70, .38),   (.95, .10, .04),  .30, .14, 1),
    "vidrio_cian":        (.56, 4.2, .16, (.06, .70, 1.0),   (.02, .95, .75),   (.70, .92, 1.0),  .28, .25, 1),
    "vidrio_violeta":     (.54, 4.4, .10, (.50, .22, 1.0),   (1.0, .10, .50),   (.20, .75, 1.0),  .32, .28, 1),
    "vidrio_oscuro":      (.12, 5.5, .015, (.85, .95, 1.0), (.10, .72, 1.0),   (1.0, .35, .08),  .20, .30, 1),
}


@registra(*VIDRIOS)
def _vidrio(a, nombre, m):
    d, f, p, ca, cb, cc, pb, pc, s = VIDRIOS[nombre]
    g = a.grupo(_g("NG_Ventanas"), Densidad=d, Fuerza=f, Plantas_enteras=p, Color_A=ca, Color_B=cb, Color_C=cc,
                Prob_B=pb, Prob_C=pc, Subdivision=float(s))
    salida(a, g.outputs[0], m, g.outputs[1], rebote=.8)


# ----------------------------------------------------------------- sólidos
SOLIDOS = {
    # nombre            (textura, metros, tinte, rugosidad, metal, relieve, prefijo, mugre)
    "panel_oscuro":  ("", 14.0, (.13, .15, .18), (.18, .75), .55, .8, "tex", .5),
    "panel_medio":   ("", 11.0, (.30, .34, .38), (.18, .75), .50, .8, "tex", .55),
    "panel_claro":   ("", 16.0, (.62, .68, .74), (.18, .75), .30, .7, "tex", .55),
    "hormigon":      ("concrete_wall_006", 9.0, (.62, .68, .76), (.35, .95), 0.0, 1.0, "pbr", .6),
    "hormigon_osc":  ("concrete_wall_006", 12.0, (.30, .34, .40), (.25, .85), 0.0, 1.0, "pbr", .6),
    "metal_sucio":   ("metal_plate_02", 5.0, (.55, .58, .62), (.15, .75), .75, 1.0, "pbr", .5),
    "chapa":         ("corrugated_iron_02", 4.0, (.55, .62, .68), (.2, .8), .55, 1.0, "pbr", .6),
    "chapa_roja":    ("corrugated_iron_02", 4.0, (1.0, .20, .12), (.2, .8), .45, 1.0, "pbr", .6),
    "acera":         ("concrete_pavement_02", 3.2, (.36, .40, .46), (.05, .62), 0.0, .8, "pbr", .5),
}


@registra(*SOLIDOS)
def _solido(a, nombre, m):
    t, mt, tin, ru, me, re, pre, mu = SOLIDOS[nombre]
    sh, alb = pbr(a, t, mt, tin, ru, me, re, pre, mu)
    salida(a, sh, m, alb)


@registra("pintura")
def _pintura(a, nombre, m):
    salida(a, a.bsdf(Base_Color=(.42, .46, .48), Roughness=.35), m, (.42, .46, .48), rebote=.8)


@registra("negro", "metal_pulido", "goma")
def _liso(a, nombre, m):
    c, r, me = {"negro": ((.016, .018, .022), .42, .6), "metal_pulido": ((.42, .46, .50), .18, 1.0),
                "goma": ((.01, .01, .011), .8, 0.0)}[nombre]
    salida(a, a.bsdf(Base_Color=c, Roughness=r, Metallic=me), m, c)


def _mojado(a, tex, metros, tinte, escala_charco, umbral):
    """Pavimento bajo lluvia: charcos lisos donde el ruido supera el umbral."""
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    ch = a.rango(a.ruido(a.v("MULTIPLY", pos, (1, 1, 0)), escala_charco, 4.0, .55), umbral, umbral + .09, 0, 1, "SMOOTHSTEP")
    uv = a.v("SCALE", uvm(a), escala=1 / metros)
    alb = a.mix(1.0, a.imagen(imagen(f"pbr/{tex}_Diffuse.jpg"), uv), tinte, "MULTIPLY")
    alb = a.mix(ch, alb, a.mix(1.0, alb, (.35, .36, .40), "MULTIPLY"))
    ru = a.mixf(ch, a.rango(a.imagen(imagen(f"pbr/{tex}_Rough.jpg", True), uv), 0, 1, .16, .55), .035)
    nm = a.nodo("ShaderNodeNormalMap")
    a.pon(nm.inputs["Color"], a.imagen(imagen(f"pbr/{tex}_nor_gl.jpg", True), uv))
    a.pon(nm.inputs["Strength"], a.mixf(ch, .55, .03))
    return a.bsdf(Base_Color=alb, Roughness=ru, Normal=nm.outputs[0], Specular_IOR_Level=.7), alb


@registra("asfalto")
def _asfalto(a, nombre, m):
    sh, alb = _mojado(a, "asphalt_02", 5.0, (.16, .18, .21), .11, .47)
    salida(a, sh, m, alb, rebote=.5)


@registra("calzada")
def _calzada(a, nombre, m):
    """Autopista elevada: asfalto con líneas de carril emisivas (UV u=0..1 a lo ancho)."""
    u, v, _ = a.xyz(uvm(a))
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    r = a.ruido(pos, .22, 3.0)
    dash = a.m("LESS_THAN", a.m("FRACT", a.mul(v, 1 / 12.0)), .42)
    k = a.m("FRACT", a.mul(u, 6.0))
    lin = a.mul(a.m("GREATER_THAN", a.m("ABSOLUTE", a.resta(k, .5)), .475), dash)
    borde = a.m("GREATER_THAN", a.m("ABSOLUTE", a.resta(u, .5)), .488)
    alb = (.028, .031, .036)
    sh = a.bsdf(Base_Color=alb, Roughness=a.rango(r, .35, .65, .12, .5), Specular_IOR_Level=.7,
                Emission_Color=a.mix(borde, (.55, .85, 1.0), (1.0, .30, .04)),
                Emission_Strength=a.suma(a.mul(lin, 1.2), a.mul(borde, 5.0)))
    salida(a, sh, m, alb, rebote=.5)


@registra("agua")
def _agua(a, nombre, m):
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    s = seg(a)
    p = a.v("MULTIPLY", pos, (1, 1, 0))
    o1 = a.ruido(a.v("ADD", p, a.vec(a.mul(s, 1.6), a.mul(s, .7), a.mul(s, .5))), .045, 3.0, .6, .4)
    o2 = a.ruido(a.v("ADD", p, a.vec(a.mul(s, -1.1), a.mul(s, .9), a.mul(s, .8))), .30, 3.0, .6)
    al = a.suma(a.mul(o1, 2.6), a.mul(o2, .55))
    b = a.nodo("ShaderNodeBump")
    b.inputs["Strength"].default_value = .55
    b.inputs["Distance"].default_value = 1.0
    a.pon(b.inputs["Height"], al)
    esp = a.rango(a.suma(o1, a.mul(o2, .35)), .80, .95, 0, 1)
    alb = a.mix(esp, (.0015, .010, .015), (.05, .16, .20))
    sh = a.bsdf(Base_Color=alb, Roughness=.055, Specular_IOR_Level=1.0, Normal=b.outputs[0], IOR=1.4)
    salida(a, sh, m, alb, rebote=.7)


# ----------------------------------------------------------------- emisivos
@registra(*[f"neon_{n}" for n in C.NEON])
def _neon(a, nombre, m):
    c, f = C.NEON[nombre[5:]]
    salida(a, a.emision(c, f), m, (0, 0, 0), rebote=0.0, muestrea=True)


@registra(*[f"dinamico_{n}" for n in C.NEON])
def _dinamico(a, nombre, m):
    """Tira arquitectónica con pulsos que recorren la torre (iluminación dinámica)."""
    c, f = C.NEON[nombre[9:]]
    _, _, z = a.xyz(a.nodo("ShaderNodeNewGeometry").outputs["Position"])
    rnd = a.nodo("ShaderNodeObjectInfo").outputs["Random"]
    fase = a.m("FRACT", a.resta(a.suma(a.mul(z, 1 / 150.0), a.mul(rnd, 7.0)), a.mul(seg(a), .32)))
    p = a.suma(.12, a.mul(a.m("POWER", fase, 5.0), 1.0))
    salida(a, a.emision(c, a.mul(p, f)), m, (0, 0, 0), rebote=0.0)


@registra("plafon")
def _plafon(a, nombre, m):
    """Gran difusor luminoso del panel cenital."""
    r = a.ruido(a.nodo("ShaderNodeNewGeometry").outputs["Position"], .05, 3.0)
    salida(a, a.emision((.10, .85, .88), a.rango(r, .3, .7, 6.0, 11.0)), m, (0, 0, 0), rebote=0.0, muestrea=True)


@registra("tira_tecnica")
def _tira(a, nombre, m):
    """Luminaria encastrada de cubiertas: blanco cian que no llega a quemarse en primer plano."""
    salida(a, a.emision((.16, .88, 1.0), 3.4), m, (0, 0, 0), rebote=0.0, muestrea=True)


@registra("baliza")
def _baliza(a, nombre, m):
    """Luz roja de aviación con destello desfasado por edificio."""
    rnd = a.nodo("ShaderNodeObjectInfo").outputs["Random"]
    f = a.m("FRACT", a.suma(a.mul(seg(a), .6), a.mul(rnd, 5.0)))
    on = a.mixf(a.m("LESS_THAN", f, .55), 6.0, 55.0)
    salida(a, a.emision((1.0, .03, .015), on), m, (0, 0, 0), rebote=0.0)


def _casilla(a, cols, filas, cambio=0.0):
    """UV del atlas a partir de la parte entera de u (con rotación temporal)."""
    u, v, _ = a.xyz(uvm(a))
    i = a.m("FLOOR", u)
    fu = a.resta(u, i)
    if cambio:
        rnd = a.nodo("ShaderNodeObjectInfo").outputs["Random"]
        i = a.suma(i, a.suma(a.m("FLOOR", a.suma(a.mul(seg(a), 1 / cambio), rnd)), a.m("FLOOR", a.mul(rnd, 32.0))))
    n = cols * filas
    i = a.m("FLOORED_MODULO", i, float(n))
    cx = a.m("MODULO", i, float(cols))
    cy = a.resta(filas - 1.0, a.m("FLOOR", a.div(i, float(cols))))
    q = a.vec(a.div(a.suma(cx, a.rango(fu, 0, 1, .004, .996)), float(cols)),
              a.div(a.suma(cy, a.rango(v, 0, 1, .004, .996)), float(filas)), 0)
    return q, fu, v


@registra("pantalla")
def _pantalla(a, nombre, m):
    q, fu, v = _casilla(a, 4, 8, cambio=7.0)
    im = a.imagen(imagen("texturas/pantallas.jpg"), q)
    pix = a.mul(a.rango(a.m("ABSOLUTE", a.resta(a.m("FRACT", a.mul(fu, 192.0)), .5)), .2, .5, 1.0, .45),
                a.rango(a.m("ABSOLUTE", a.resta(a.m("FRACT", a.mul(v, 96.0)), .5)), .2, .5, 1.0, .45))
    barr = a.rango(a.m("FRACT", a.suma(v, a.mul(seg(a), .25))), 0, .12, 1.35, 1.0)
    sh = a.bsdf(Base_Color=(.01, .01, .012), Roughness=.25, Emission_Color=im, Emission_Strength=a.mul(a.mul(pix, barr), 4.6))
    salida(a, sh, m, (.01, .01, .01), rebote=0.0, muestrea=True)


@registra("letrero_v", "letrero_h")
def _letrero(a, nombre, m):
    q, fu, v = _casilla(a, 16 if nombre[-1] == "v" else 4, 2 if nombre[-1] == "v" else 8)
    im = a.imagen(imagen("texturas/letreros_v.jpg" if nombre[-1] == "v" else "texturas/letreros_h.jpg"), q)
    rnd = a.nodo("ShaderNodeObjectInfo").outputs["Random"]
    par, _ = a.blanco(a.vec(a.m("FLOOR", a.mul(seg(a), 11.0)), a.mul(rnd, 100.0), a.m("FLOOR", a.xyz(uvm(a))[0])))
    sh = a.bsdf(Base_Color=(.02, .02, .02), Roughness=.2, Emission_Color=im,
                Emission_Strength=a.mul(3.6, a.mixf(a.m("LESS_THAN", par, .06), 1.0, .35)))
    salida(a, sh, m, (.02, .02, .02), rebote=0.0, muestrea=True)


@registra("tienda")
def _tienda(a, nombre, m):
    q, *_ = _casilla(a, 4, 4)
    im = a.imagen(imagen("texturas/tiendas.jpg"), q)
    sh = a.bsdf(Base_Color=(.03, .03, .03), Roughness=.12, Emission_Color=im, Emission_Strength=2.4)
    salida(a, sh, m, (.03, .03, .03), rebote=0.0, muestrea=True)


@registra("holograma")
def _holograma(a, nombre, m):
    q, fu, v = _casilla(a, 4, 2)
    im = a.imagen(imagen("texturas/hologramas.png"), q)
    lin = a.rango(a.m("SINE", a.suma(a.mul(v, 900.0), a.mul(seg(a), 9.0))), -1, 1, .55, 1.1)
    par, _ = a.blanco(a.vec(a.m("FLOOR", a.mul(seg(a), 13.0)), a.m("FLOOR", a.mul(v, 24.0)), 1.0))
    aditivo(a, im, a.mul(a.mul(lin, a.mixf(a.m("LESS_THAN", par, .04), 1.0, .3)), 3.4), m)


HOLO3D = {"holo_cian": (.05, .62, 1.0), "holo_magenta": (1.0, .05, .5), "holo_turquesa": (.02, 1.0, .62),
          "holo_naranja": (1.0, .32, .04), "holo_violeta": (.4, .1, 1.0)}


@registra(*HOLO3D)
def _holo3d(a, nombre, m):
    """Volumen holográfico: brilla en los bordes, con líneas de barrido."""
    lw = a.nodo("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = .5
    _, _, z = a.xyz(a.nodo("ShaderNodeNewGeometry").outputs["Position"])
    lin = a.rango(a.m("SINE", a.suma(a.mul(z, 3.2), a.mul(seg(a), 6.0))), -1, 1, .7, 1.1)
    f = a.suma(.055, a.mul(a.m("POWER", lw.outputs["Facing"], 3.0), 1.9))
    aditivo(a, HOLO3D[nombre], a.mul(f, a.mul(lin, 1.15)), m)


@registra("haz_cian", "haz_blanco", "haz_naranja", "haz_violeta", "haz_turquesa")
def _haz(a, nombre, m):
    """Haz volumétrico: cono aditivo que se apaga a lo largo (v) y en el canto."""
    c, k = {"cian": ((.04, .6, 1.0), .045), "blanco": ((.7, .9, 1.0), .05), "naranja": ((1.0, .42, .1), .16),
            "violeta": ((.5, .1, 1.0), .06), "turquesa": ((.03, .75, .72), .11)}[nombre[4:]]
    _, v, _ = a.xyz(uvm(a))
    lw = a.nodo("ShaderNodeLayerWeight")
    lw.inputs[0].default_value = .5
    nuc = a.m("POWER", a.resta(1.0, lw.outputs["Facing"]), 2.0)
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    hum = a.rango(a.ruido(a.v("ADD", pos, a.vec(a.mul(seg(a), 2.0), 0, 0)), .03, 3.0), .3, .7, .45, 1.3)
    aditivo(a, c, a.mul(a.mul(a.m("POWER", a.sat(a.resta(1.0, v)), 1.7), nuc), a.mul(hum, k)), m)


def _de_frente(a, p):
    """1 donde la superficie mira a la cámara y 0 en la silueta: borra el borde de la malla."""
    g = a.nodo("ShaderNodeNewGeometry").outputs
    return a.m("POWER", a.m("ABSOLUTE", a.v("DOT_PRODUCT", g["Normal"], g["Incoming"])), p)


@registra("llama")
def _llama(a, nombre, m):
    """Fuego de antorcha: lenguas de ruido que ascienden y se deshilachan."""
    _, v, _ = a.xyz(uvm(a))
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    n = a.ruido(a.v("ADD", a.v("MULTIPLY", pos, (1, 1, .45)), a.vec(0, 0, a.mul(seg(a), -6.0))), .42, 3.0, .6)
    f = a.sat(a.rango(a.resta(n, a.mul(v, .42)), .16, .52))
    f = a.mul(f, a.mul(_de_frente(a, 1.6), a.rango(v, 0, .08, 0, 1)))
    col = a.rampa(f, [(0, (1.0, .06, .005)), (.4, (1.0, .22, .02)), (.85, (1.0, .62, .18))])
    aditivo(a, col, a.mul(f, 11.0), m)


@registra("humo")
def _humo(a, nombre, m):
    """Penacho de las torres de refrigeración, encendido por la corona y teñido por la bruma."""
    _, v, _ = a.xyz(uvm(a))
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    n = a.ruido(a.v("ADD", pos, a.vec(0, 0, a.mul(seg(a), -5.0))), .045, 5.0, .62)
    al = a.mul(a.rango(a.resta(n, a.mul(v, .16)), .30, .62, 0, 1, "SMOOTHSTEP"), a.mul(_de_frente(a, 1.8), a.m("POWER", a.sat(a.resta(1.0, v)), .8)))
    col = a.grupo(_g("NG_ColorNiebla"), Posicion=a.v("MULTIPLY", pos, (1, 1, .3))).outputs[0]
    col = a.mix(a.mul(a.m("POWER", a.sat(a.resta(1.0, v)), 5.0), .8), a.mix(1.0, col, (1.9, 1.9, 1.9), "MULTIPLY", clamp=False), (.95, .30, .07), clamp=False)
    g = a.grupo(_g("NG_Atmosfera"), Rebote=0.0)
    a.une(a.emision(col, 1.0), g.inputs["Shader"])
    a.une(a.mixs(a.mul(al, .55), a.transp(), g.outputs[0]), a.nodo("ShaderNodeOutputMaterial").inputs[0])
    _muestreo(m, False)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"


@registra("vapor")
def _vapor(a, nombre, m):
    """Nubes bajas de vapor sobre tarjetas cruzadas; opacidad por ruido."""
    u, v, _ = a.xyz(uvm(a))
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    s = seg(a)
    r = a.ruido(a.v("ADD", pos, a.vec(a.mul(s, .8), 0, a.mul(s, -2.2))), .10, 4.0, .6)
    dx, dy = a.resta(a.m("FRACT", u), .5), a.resta(v, .5)
    b = a.sat(a.resta(1.0, a.mul(a.suma(a.mul(dx, dx), a.mul(dy, dy)), 4.0)))
    col = a.grupo(_g("NG_ColorNiebla"), Posicion=a.v("MULTIPLY", pos, (1, 1, 0))).outputs[0]
    al = a.mul(a.mul(a.rango(r, .42, .75, 0, 1), a.mul(b, b)), .42)
    g = a.grupo(_g("NG_Atmosfera"), Rebote=0.0)
    a.une(a.emision(col, 2.3), g.inputs["Shader"])
    a.une(a.mixs(al, a.transp(), g.outputs[0]), a.nodo("ShaderNodeOutputMaterial").inputs[0])
    _muestreo(m, False)
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"


# ----------------------------------------------------------------- vehículos
@registra("carroceria", "carroceria_clara", "carroceria_policia")
def _carroceria(a, nombre, m):
    rnd = a.nodo("ShaderNodeObjectInfo").outputs["Random"]
    if nombre == "carroceria":
        c = a.rampa(rnd, [(0, (.02, .025, .035)), (.35, (.05, .06, .08)), (.55, (.25, .02, .03)), (.7, (.02, .10, .18)),
                          (.82, (.30, .16, .02)), (.92, (.30, .32, .35))], "CONSTANT")
    else:
        c = (.35, .38, .42) if nombre == "carroceria_clara" else (.03, .035, .06)
    salida(a, a.bsdf(Base_Color=c, Roughness=.28, Metallic=.7, Coat_Weight=1.0, Coat_Roughness=.05), m, c, rebote=.40)


@registra("cristal")
def _cristal(a, nombre, m):
    salida(a, a.bsdf(Base_Color=(.008, .012, .016), Roughness=.04, Specular_IOR_Level=1.0), m, (.008, .012, .016))


@registra("ropa")
def _ropa(a, nombre, m):
    rnd = a.nodo("ShaderNodeObjectInfo").outputs["Random"]
    c = a.rampa(rnd, [(0, (.012, .013, .018)), (.35, (.018, .021, .03)), (.6, (.032, .010, .015)), (.75, (.010, .026, .032)),
                      (.88, (.042, .038, .030)), (.95, (.060, .025, .006))], "CONSTANT")
    salida(a, a.bsdf(Base_Color=c, Roughness=.42, Specular_IOR_Level=.5, Sheen_Weight=.3), m, c, rebote=.30)


@registra("piel")
def _piel(a, nombre, m):
    salida(a, a.bsdf(Base_Color=(.30, .17, .11), Roughness=.5), m, (.30, .17, .11), rebote=.35)


@registra("follaje")
def _follaje(a, nombre, m):
    pos = a.nodo("ShaderNodeNewGeometry").outputs["Position"]
    c = a.mix(a.ruido(pos, .9, 2.0), (.006, .030, .016), (.02, .10, .05))
    salida(a, a.bsdf(Base_Color=c, Roughness=.6), m, c, rebote=1.6)
