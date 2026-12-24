"""Mobiliario urbano, peatones y todo lo que da vida a pie de calle."""
import math

import numpy as np

from ..nucleo.malla import Kit, con_z, rect, regular


def persona(tipo=0):
    """Figura de baja poligonización (1,75 m) en distintas poses."""
    k = Kit()
    ab = tipo in (1, 3)
    paso = [.10, .22, .02, .20, .0, .16][tipo % 6]
    for s in (-1, 1):       # piernas y botas
        k.tubo([(s * .10, s * paso, .06), (s * .10, s * paso * .55, .46), (s * .09, 0, .92)], [.065, .075, .10], "ropa", 10)
        k.cajas([[s * .10, s * paso - .05, 0]], (.11, .28, .10), "goma")
    an = [(.17, .12, .80), (.21, .14, .95), (.19, .13, 1.12), (.23, .14, 1.36), (.16, .10, 1.48), (.06, .06, 1.53)]
    if ab:                  # abrigo largo
        an = [(.29, .24, .40), (.25, .20, .62), (.215, .165, .85)] + an[1:]
    a = np.arange(20) / 20 * 2 * math.pi
    pliegue = lambda z: 1 + (.075 * np.cos(a * 5 + tipo) * max(0, 1.0 - z) if ab else 0)     # caída de la tela
    k.loft([np.column_stack([np.cos(a) * w * pliegue(z), np.sin(a) * d * pliegue(z), a * 0 + z]) for w, d, z in an], "ropa", tapa="ropa", suave=True)
    br = {0: (.12, .9), 1: (-.10, .95), 2: (.22, 1.15), 3: (.05, .92), 4: (.25, 1.2), 5: (-.14, .93)}[tipo % 6]
    for s in (-1, 1):
        alto = tipo in (2, 3) and s > 0     # brazo que sostiene el paraguas
        m = [(s * .22, 0, 1.40), (s * .28, -.05 if not alto else -.12, 1.15), (s * .20, -.22, 1.22)] if alto else [(s * .23, 0, 1.40), (s * .28, .02, 1.14), (s * .26, br[0] * s, br[1])]
        k.tubo(m, [.06, .05, .04], "ropa", 9)
    k.esfera((0, -.01, 1.65), .105, "piel" if tipo not in (4, 1) else "ropa", 10, achat=1.2)
    if tipo in (4, 1):      # capucha
        k.revolucion([(.16, 1.48), (.155, 1.62), (.12, 1.76), (.02, 1.81)], "ropa", 16, (0, .02, 0))
        k.cajas([[0, -.125, 1.60]], (.12, .03, .035), "neon_cian", base=True)
    else:
        k.esfera((0, .025, 1.69), .115, "ropa", 14, mitad=True)
    if tipo in (2, 3):      # paraguas translúcido con aro de luz
        c = (.14, -.16)
        k.cajas([[*c, 1.18]], (.018, .018, .95), "metal_pulido")
        k.revolucion([(.62, 1.93), (.52, 2.03), (.30, 2.12), (.02, 2.16)], "goma" if tipo == 2 else "holo_cian", 16, (*c, 0), suave=True)
        k.toro((*c, 1.93), .62, .014, "neon_blanco" if tipo == 3 else "metal_pulido", 14, 4)
    if tipo == 5:
        k.cajas([[0, .19, 1.0]], (.30, .16, .42), "chapa_roja", base=True)
    return k


def farola(luz="blanco", haz=True):
    k = Kit()
    k.cajas([[0, 0, 0]], (.42, .42, .8), "panel_oscuro")
    k.tubo([(0, 0, .8), (0, 0, 7.2), (0, -.5, 8.0), (0, -2.6, 8.4)], [.10, .08, .07, .06], "metal_sucio", 6)
    k.cajas([[0, -2.5, 8.28]], (.4, 1.7, .14), "panel_oscuro", base=True)
    k.cajas([[0, -2.5, 8.20]], (.26, 1.5, .07), f"neon_{luz}", base=True)
    k.vigas([[0, -.09, 1.2]], [[0, -.09, 3.4]], .05, .02, (0, -1, 0), "neon_cian")
    if haz:
        a = regular(12, 1.0)
        k.loft([np.column_stack([a[:, 0] * .3, a[:, 1] * .7 - 2.5, a[:, 0] * 0 + 8.2]), np.column_stack([a * 3.6 + (0, -2.5), a[:, 0] * 0 + .2])],
               "haz_blanco" if luz == "blanco" else "haz_cian", uv="01", suave=True)
    return k


def semaforo():
    k = Kit()
    k.tubo([(0, 0, 0), (0, 0, 6.0), (0, -.4, 6.3), (0, -6.0, 6.5)], .10, "metal_sucio", 6)
    for y, c in ((-5.4, "rojo"), (-2.8, "turquesa")):
        k.cajas([[0, y, 5.5]], (.45, .4, 1.3), "negro", base=True)
        k.cajas([[-.24, y, 6.3 if c == "rojo" else 5.65]], (.05, .28, .28), f"neon_{c}", base=True)
    return k


def expendedora(luz="cian", idx=3):
    k = Kit()
    k.cajas([[0, 0, .08]], (1.1, .8, 1.95), "panel_oscuro")
    k.cuad((-.48, -.42, .55), (.48, -.42, .55), (.48, -.42, 1.9), (-.48, -.42, 1.9), "tienda", [[[idx, .35], [idx + 1, .35], [idx + 1, 1], [idx, 1]]])
    k.vigas([[-.55, -.41, .1], [.55, -.41, .1]], [[-.55, -.41, 2.0], [.55, -.41, 2.0]], .06, .04, (0, -1, 0), f"neon_{luz}")
    return k


def quiosco(idx=1, luz="naranja"):
    """Puesto de comida callejera con toldo, barra y vapor."""
    k = Kit()
    k.cajas([[0, .9, 0]], (3.8, 1.2, 2.7), "panel_medio")
    k.cuad((-1.8, .28, 1.05), (1.8, .28, 1.05), (1.8, .28, 2.5), (-1.8, .28, 2.5), "tienda", [[[idx, .35], [idx + 1, .35], [idx + 1, 1], [idx, 1]]])
    k.cajas([[0, -.15, 0]], (3.8, .7, 1.0), "chapa")
    k.cuad((-2.1, -1.4, 2.35), (2.1, -1.4, 2.35), (2.1, .5, 2.95), (-2.1, .5, 2.95), "chapa_roja")
    k.cuad((-2.1, .5, 2.93), (2.1, .5, 2.93), (2.1, -1.4, 2.33), (-2.1, -1.4, 2.33), "chapa_roja")
    g = idx + 1
    k.cuad((-1.7, -.1, 3.0), (1.7, -.1, 3.0), (1.7, -.1, 3.85), (-1.7, -.1, 3.85), "letrero_h", [[[g, 0], [g + 1, 0], [g + 1, 1], [g, 1]]])
    k.cajas([[0, .02, 2.95]], (3.6, .2, .95), "negro", base=True)
    for x in (-1.6, -.55, .55, 1.6):
        k.esfera((x, -1.3, 2.1), .17, f"neon_{luz}", 8, achat=1.3)
        k.cajas([[x, -.95, 0]], (.34, .34, .62), "metal_sucio")
    return k


def totem(idx=0, luz="magenta"):
    """Mupi digital de doble cara."""
    k = Kit()
    k.cajas([[0, 0, 0]], (1.5, .28, 3.6), "negro")
    for s in (1, -1):
        a, b = (-.65 * s, -.15 * s), (.65 * s, -.15 * s)
        k.cuad((*a, .6), (*b, .6), (*b, 3.4), (*a, 3.4), "letrero_v", [[[idx, .15], [idx + 1, .15], [idx + 1, .85], [idx, .85]]])
    k.vigas([[-.76, 0, 0], [.76, 0, 0]], [[-.76, 0, 3.6], [.76, 0, 3.6]], .10, .04, [[-1, 0, 0], [1, 0, 0]], f"neon_{luz}")
    return k


def bolardo():
    k = Kit()
    k.cilindro(0, 0, 0, .95, .11, "panel_medio", 8)
    k.cilindro(0, 0, .78, .84, .116, "neon_ambar", 8)
    return k


def arbol():
    """Árbol en jardinera iluminada."""
    k = Kit()
    k.cajas([[0, 0, 0]], (2.2, 2.2, .7), "hormigon")
    k.cajas([[0, 0, .1]], (2.3, 2.3, .1), "neon_turquesa", base=True)
    k.tubo([(0, 0, .6), (.1, .05, 2.2), (-.1, .1, 3.8)], [.16, .12, .06], "chapa", 6)
    for x, y, z, r in ((0, 0, 4.4, 1.3), (.9, .3, 3.8, .95), (-.8, -.3, 3.9, 1.0), (.1, .9, 4.0, .9), (-.2, -.9, 4.7, .85)):
        k.esfera((x, y, z), r, "follaje", 7, achat=.85)
    return k


def nube_vapor():
    k = Kit()
    for i in range(3):
        a = i * math.pi / 3
        c, s = math.cos(a) * 4, math.sin(a) * 4
        k.cuad((-c, -s, 0), (c, s, 0), (c, s, 7), (-c, -s, 7), "vapor", [[[i, 0], [i + .999, 0], [i + .999, 1], [i, 1]]])
    return k


def bibliotecas(raiz):
    from .vehiculos import coleccion
    return {
        "gente": coleccion("BIB_Gente", [(f"p{i}", persona(i)) for i in range(6)], raiz),
        "farolas": coleccion("BIB_Farolas", [("blanca", farola()), ("cian", farola("cian"))], raiz),
        "mobiliario": coleccion("BIB_Mobiliario", [("arbol", arbol()), ("bolardo", bolardo()), ("expendedora_a", expendedora()), ("expendedora_b", expendedora("magenta", 7)),
                                                   ("quiosco_a", quiosco()), ("quiosco_b", quiosco(5, "rojo")), ("totem_a", totem(5)), ("totem_b", totem(14, "cian")), ("totem_c", totem(22, "violeta"))], raiz),
        "semaforos": coleccion("BIB_Semaforos", [("semaforo", semaforo())], raiz),
        "vapor": coleccion("BIB_Vapor", [("nube", nube_vapor())], raiz),
    }
