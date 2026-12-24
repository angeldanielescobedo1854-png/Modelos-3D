"""Parámetros globales de la megaciudad. Edita aquí y vuelve a construir."""
import os

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RECURSOS = os.path.join(RAIZ, "recursos")

SEMILLA = 2187
FPS = 24

# ---------------------------------------------------------------- extensión
RADIO_CIUDAD = 3300.0        # núcleo denso con calles, tráfico y mobiliario
RADIO_PERIFERIA = 6200.0     # anillo exterior que se disuelve en la niebla

# ---------------------------------------------------------------- distritos
# centro/radio en metros. `tinte` = resplandor local de la niebla (lineal).
# `manzana` = lado mínimo/máximo; `alt` = altura típica mín/máx de los edificios.
DISTRITOS = {
    "financiero":  dict(centro=(60, 330),      radio=800, mezcla=.55, tinte=(.008, .235, .255), manzana=(115, 170), alt=(340, 1080)),
    "comercial":   dict(centro=(-1330, 60),    radio=820, tinte=(.150, .026, .190), manzana=(80, 125),  alt=(55, 280)),
    "tecnologico": dict(centro=(1560, 1000),   radio=820, tinte=(.015, .080, .290), manzana=(130, 190), alt=(90, 420)),
    "industrial":  dict(centro=(2050, -1050),  radio=900, mezcla=.88, tinte=(.210, .072, .016), manzana=(140, 210), alt=(40, 170)),
    "residencial": dict(centro=(-1250, 1750),  radio=1100, tinte=(.050, .050, .160), manzana=(90, 135), alt=(65, 250)),
    "acuatico":    dict(centro=(-150, -1800),  radio=760, mezcla=.6, tinte=(.006, .140, .235), manzana=(85, 130),  alt=(18, 120)),
}

# Corredores visuales: ejes protegidos donde la altura queda limitada, como en
# el urbanismo real. (inicio, fin, semiancho inicial, semiancho final, altura)
CORREDORES = [((-150, -640), (240, 208), 125, 185, 190)]
MUELLE = (-150, -640, 360, -.431)       # mirador de la cámara 1: x, y, z, giro

# ---------------------------------------------------------------- calles
AVENIDA = 46.0               # ancho entre fachadas de una avenida
PASO_AVENIDA = (430, 620)    # separación entre avenidas
CALLES = (24.0, 15.0, 11.0)  # ancho por nivel de subdivisión
DEFORMACION = ((210.0, 5200.0, .7), (240.0, 6100.0, 2.1))   # curvatura del callejero

# ---------------------------------------------------------------- agua
NIVEL_AGUA = -5.0
RIO_SEMIANCHO = 120.0


def rio_y(x):
    """Eje del río: devuelve y(x). Admite arrays de numpy."""
    import numpy as np
    return -860 + 250 * np.sin(x / 1150.0 + .5) + 70 * np.sin(x / 430.0)


# ---------------------------------------------------------------- atmósfera
NIEBLA = dict(
    densidad=.00105,         # extinción por metro de la bruma alta
    altura=520.0,            # altura característica
    densidad_baja=.0011,     # bruma pegada al suelo / al agua
    altura_baja=55.0,
    color_bajo=(.0110, .135, .185),
    color_alto=(.0030, .0150, .0310),
    altura_color=560.0,      # cuánto sube el resplandor de la ciudad
)

# ---------------------------------------------------------------- paleta neón
NEON = {
    "cian": ((.03, .72, 1.0), 9), "turquesa": ((.01, 1.0, .62), 7), "azul": ((.03, .16, 1.0), 13),
    "violeta": ((.33, .04, 1.0), 12), "magenta": ((1.0, .02, .36), 11), "naranja": ((1.0, .25, .02), 9),
    "ambar": ((1.0, .52, .10), 7), "rojo": ((1.0, .015, .015), 11), "blanco": ((.72, .93, 1.0), 7),
}

# ---------------------------------------------------------------- LOD
# Distancia (m) a la cámara más próxima hasta la que se usa cada nivel.
LOD_DIST = (650.0, 2100.0)

# ---------------------------------------------------------------- calidad
CALIDAD = {
    #            variantes por arquetipo, tráfico, peatones, muestras, resolución
    "borrador": dict(variantes=1, trafico=.4, gente=.4, muestras=32, res=(960, 540)),
    "media":    dict(variantes=3, trafico=1., gente=1., muestras=96, res=(1920, 1080)),
    "alta":     dict(variantes=4, trafico=1., gente=1., muestras=192, res=(1920, 1080)),
    "cine":     dict(variantes=5, trafico=1.4, gente=1.4, muestras=512, res=(3840, 2160)),
}
