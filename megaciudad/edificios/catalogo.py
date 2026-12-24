"""Fábrica de prototipos: genera cada arquetipo x variante x LOD una sola vez.

La ciudad se compone de miles de instancias que comparten estas mallas."""
import zlib

import bpy

from .. import config as C
from . import acuatico, comercial, financiero, industrial, residencial, tecnologico
from .comun import Obra

MODULOS = {"financiero": financiero, "comercial": comercial, "residencial": residencial, "industrial": industrial,
           "tecnologico": tecnologico, "acuatico": acuatico}


# distrito: (proporción con neón pleno, proporción intermedia)
NEON = {"financiero": (.22, .30), "comercial": (.62, .28), "residencial": (.12, .38), "industrial": (.45, .35), "tecnologico": (.45, .35),
        "acuatico": (.40, .40)}


class Prototipo:
    __slots__ = ("nombre", "distrito", "tipo", "peso", "base", "alto", "rotulo", "mallas", "caras", "fn", "semilla", "neon")

    def malla(self, lod):
        """Construcción perezosa: sólo existen en el .blend los LOD usados."""
        if lod not in self.mallas:
            o = Obra(self.semilla, lod, self.neon)
            self.fn(o)
            me = o.k.a_mesh(f"{self.nombre}_LOD{lod}")
            me["lod"] = lod
            me.use_fake_user = True      # sobrevive al guardar aunque ningún edificio lo use
            self.mallas[lod] = me
            self.caras[lod] = o.k.caras
        return self.mallas[lod]


def construir(variantes):
    cat = {}
    for dist, mod in MODULOS.items():
        cat[dist] = []
        for tipo, (fn, peso) in mod.ARQUETIPOS.items():
            nv = max(1, variantes - 1) if tipo in ("mega", "arcologia", "domo", "refrigeracion") else variantes
            for v in range(nv):
                p = Prototipo()
                p.nombre, p.distrito, p.tipo, p.peso, p.fn = f"EDI_{dist[:3].upper()}_{tipo}_{v:02d}", dist, tipo, peso / nv, fn
                p.semilla = zlib.crc32(f"{C.SEMILLA}/{dist}/{tipo}/{v}".encode()) & 0xFFFFFF
                p.mallas, p.caras = {}, {}
                # cuota de neón: la mayoría de torres son sobrias, como en las referencias
                full, medio = NEON[dist]
                q = (p.semilla % 1000) / 1000
                p.neon = 2 if q < full else (1 if q < full + medio else 0)
                o = Obra(p.semilla, 2, p.neon)      # el LOD2 da medidas y volumetría
                fn(o)
                me = o.k.a_mesh(f"{p.nombre}_LOD2")
                me["lod"] = 2
                me.use_fake_user = True
                p.mallas[2], p.caras[2] = me, o.k.caras
                p.base, p.alto, p.rotulo = o.meta["base"], o.meta["alto"], o.meta.get("rotulo")
                cat[dist].append(p)
    return cat
