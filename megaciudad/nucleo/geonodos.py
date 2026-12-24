"""Geometry Nodes: tráfico animado sobre curvas y dispersión masiva."""
import bpy
import numpy as np

from .. import config as C
from .nodos import grupo_nuevo, toma

F, I, G, CO, V = "NodeSocketFloat", "NodeSocketInt", "NodeSocketGeometry", "NodeSocketCollection", "NodeSocketVector"


class _A:
    def __init__(self, t):
        self.t = t
        self.i = 0

    def n(self, tipo, _p=None, **ent):
        n = self.t.nodes.new(tipo)
        n.location = ((self.i % 10) * 200, -(self.i // 10) * 280)
        self.i += 1
        for k, v in (_p or {}).items():
            setattr(n, k, v)
        for k, v in ent.items():
            self.pon(n, k.replace("_", " "), v)
        return n

    def pon(self, n, k, v):
        s = n.inputs[int(k[1:])] if k[0] == "i" and k[1:].isdigit() else next(q for q in n.inputs if q.name == k and q.enabled)
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, s)
        else:
            s.default_value = v

    def m(self, op, a, b=0.0):
        return self.n("ShaderNodeMath", {"operation": op}, i0=a, i1=b).outputs[0]

    def azar(self, a, b, idx, sem):
        n = self.n("FunctionNodeRandomValue", {"data_type": "FLOAT"})
        s = [q for q in n.inputs if q.enabled]
        for q, v in zip(s, (a, b, idx, sem)):
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, q)
            elif v is not None:
                q.default_value = v
        return next(o for o in n.outputs if o.enabled)


def g_trafico():
    """Instancia vehículos que recorren las curvas del objeto; todo depende del
    fotograma, así que basta con reproducir la línea de tiempo."""
    t = grupo_nuevo("GN_Trafico", "GeometryNodeTree")
    toma(t, "Curvas", G)
    toma(t, "Vehiculos", CO)
    toma(t, "Cantidad", I, defecto=200)
    toma(t, "Velocidad", F, defecto=30.0)
    toma(t, "Lateral", F, defecto=0.0)
    toma(t, "Vertical", F, defecto=0.0)
    toma(t, "Escala min", F, defecto=1.0)
    toma(t, "Escala max", F, defecto=1.0)
    toma(t, "Semilla", I, defecto=0)
    toma(t, "Salida", G, True)
    a = _A(t)
    e = a.n("NodeGroupInput").outputs
    idx = a.n("GeometryNodeInputIndex").outputs[0]
    dom = a.n("GeometryNodeAttributeDomainSize", {"component": "CURVE"})
    t.links.new(e["Curvas"], dom.inputs[0])
    nsp = next(o for o in dom.outputs if o.name == "Spline Count")
    ci = a.m("FLOOR", a.azar(0.0, a.m("SUBTRACT", nsp, .001), idx, e["Semilla"]))
    lon = a.n("GeometryNodeSampleIndex", {"data_type": "FLOAT", "domain": "CURVE"})
    t.links.new(e["Curvas"], lon.inputs["Geometry"])
    a.pon(lon, "Value", a.n("GeometryNodeSplineLength").outputs[0])
    a.pon(lon, "Index", ci)
    L = next(o for o in lon.outputs if o.enabled)
    seg = a.n("GeometryNodeInputSceneTime").outputs["Seconds"]
    vel = a.m("MULTIPLY", e["Velocidad"], a.azar(.8, 1.2, ci, 7))
    fac = a.m("FRACT", a.m("ADD", a.azar(0.0, 1.0, idx, a.m("ADD", e["Semilla"], 11)), a.m("DIVIDE", a.m("MULTIPLY", seg, vel), L)))
    sc = a.n("GeometryNodeSampleCurve", {"mode": "FACTOR", "use_all_curves": False})
    t.links.new(e["Curvas"], sc.inputs["Curves"])
    a.pon(sc, "Factor", fac)
    a.pon(sc, "Curve Index", ci)
    pos, tan = sc.outputs["Position"], sc.outputs["Tangent"]
    lat = a.n("ShaderNodeVectorMath", {"operation": "CROSS_PRODUCT"}, i0=tan, i1=(0, 0, 1)).outputs[0]
    k = a.m("MULTIPLY", a.azar(-1.0, 1.0, idx, 23), e["Lateral"])
    d1 = a.n("ShaderNodeVectorMath", {"operation": "SCALE"}, i0=lat, Scale=k).outputs[0]
    cz = a.n("ShaderNodeCombineXYZ", i2=a.m("MULTIPLY", a.azar(-1.0, 1.0, idx, 29), e["Vertical"])).outputs[0]
    p = a.n("ShaderNodeVectorMath", {"operation": "ADD"}, i0=pos, i1=a.n("ShaderNodeVectorMath", {"operation": "ADD"}, i0=d1, i1=cz).outputs[0]).outputs[0]
    pts = a.n("GeometryNodePoints", Count=e["Cantidad"], Position=p, Radius=.1).outputs[0]
    rot = a.n("FunctionNodeAlignRotationToVector", {"axis": "Y", "pivot_axis": "AUTO"})
    a.pon(rot, "Vector", tan)
    ci_ = a.n("GeometryNodeCollectionInfo", Collection=e["Vehiculos"], Separate_Children=True, Reset_Children=True).outputs[0]
    ins = a.n("GeometryNodeInstanceOnPoints", Points=pts, Instance=ci_, Pick_Instance=True)
    ri = a.n("FunctionNodeRandomValue", {"data_type": "INT"})
    en = [q for q in ri.inputs if q.enabled]
    en[0].default_value, en[1].default_value = 0, 9999
    t.links.new(idx, en[2])
    a.pon(ins, "Instance Index", next(o for o in ri.outputs if o.enabled))
    a.pon(ins, "Rotation", rot.outputs[0])
    a.pon(ins, "Scale", a.azar(e["Escala min"], e["Escala max"], idx, 31))
    t.links.new(ins.outputs[0], a.n("NodeGroupOutput").inputs[0])
    return t


def g_dispersar():
    """Instancia una colección en cada vértice según los atributos rz/esc/idx."""
    t = grupo_nuevo("GN_Dispersar", "GeometryNodeTree")
    toma(t, "Puntos", G)
    toma(t, "Coleccion", CO)
    toma(t, "Salida", G, True)
    a = _A(t)
    e = a.n("NodeGroupInput").outputs

    def attr(nombre, tipo):
        n = a.n("GeometryNodeInputNamedAttribute", {"data_type": tipo})
        n.inputs[0].default_value = nombre
        return next(o for o in n.outputs if o.enabled and o.name == "Attribute")

    ci = a.n("GeometryNodeCollectionInfo", Collection=e["Coleccion"], Separate_Children=True, Reset_Children=True).outputs[0]
    ins = a.n("GeometryNodeInstanceOnPoints", Points=e["Puntos"], Instance=ci, Pick_Instance=True)
    a.pon(ins, "Instance Index", attr("idx", "INT"))
    rot = a.n("FunctionNodeEulerToRotation")
    a.pon(rot, "Euler", a.n("ShaderNodeCombineXYZ", i2=attr("rz", "FLOAT")).outputs[0])
    a.pon(ins, "Rotation", rot.outputs[0])
    a.pon(ins, "Scale", attr("esc", "FLOAT_VECTOR"))
    t.links.new(ins.outputs[0], a.n("NodeGroupOutput").inputs[0])
    return t


def _grupo(nombre):
    return bpy.data.node_groups.get(nombre) or {"GN_Trafico": g_trafico, "GN_Dispersar": g_dispersar}[nombre]()


def _valor(m, ident, v):
    """Asigna una entrada del modificador (la API cambió en Blender 5.2)."""
    if hasattr(m, "properties") and hasattr(m.properties, "inputs"):
        getattr(m.properties.inputs, ident).value = v
    else:
        m[ident] = v


def _mod(ob, grupo, **val):
    m = ob.modifiers.new(grupo.name, "NODES")
    m.node_group = grupo
    for it in grupo.interface.items_tree:
        if it.item_type == "SOCKET" and it.in_out == "INPUT" and it.name in val:
            _valor(m, it.identifier, val[it.name])
    return m


def curvas(nombre, lineas, col):
    """Objeto curva con una spline por carril."""
    cu = bpy.data.curves.new(nombre, "CURVE")
    cu.dimensions = "3D"
    for P in lineas:
        s = cu.splines.new("POLY")
        s.points.add(len(P) - 1)
        s.points.foreach_set("co", np.column_stack([P, np.ones(len(P))]).astype(np.float32).ravel())
    ob = bpy.data.objects.new(nombre, cu)
    col.objects.link(ob)
    return ob


def trafico(nombre, lineas, vehiculos, col, cantidad, velocidad, lateral=0.0, vertical=0.0, escala=(1.0, 1.0), semilla=0):
    ob = curvas(nombre, lineas, col)
    _mod(ob, _grupo("GN_Trafico"), Vehiculos=vehiculos, Cantidad=int(cantidad), Velocidad=float(velocidad), Lateral=float(lateral),
         Vertical=float(vertical), Semilla=int(semilla), **{"Escala min": float(escala[0]), "Escala max": float(escala[1])})
    return ob


def dispersar(nombre, pos, coleccion, col, rz=0.0, esc=1.0, idx=0):
    """Nube de puntos -> instancias. `idx` sigue el orden alfabético de la colección."""
    pos = np.asarray(pos, np.float32).reshape(-1, 3)
    n = len(pos)
    me = bpy.data.meshes.new(nombre)
    me.vertices.add(n)
    me.vertices.foreach_set("co", pos.ravel())
    esc = np.asarray(esc, np.float32)
    if esc.ndim < 2:
        esc = np.repeat(np.broadcast_to(esc, (n,))[:, None], 3, 1)
    for k, t, campo, v in (("rz", "FLOAT", "value", rz), ("idx", "INT", "value", idx)):
        at = me.attributes.new(k, t, "POINT")
        at.data.foreach_set(campo, np.broadcast_to(np.asarray(v, np.int32 if t == "INT" else np.float32), (n,)).copy())
    me.attributes.new("esc", "FLOAT_VECTOR", "POINT").data.foreach_set("vector", esc.astype(np.float32).ravel())
    ob = bpy.data.objects.new(nombre, me)
    col.objects.link(ob)
    _mod(ob, _grupo("GN_Dispersar"), Coleccion=coleccion)
    return ob
