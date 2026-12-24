"""Mini-DSL para escribir árboles de nodos de forma compacta."""
import bpy


def _es(x):
    return isinstance(x, bpy.types.NodeSocket)


class Arbol:
    """Envuelve un NodeTree; cada método crea un nodo y devuelve su salida."""

    def __init__(self, tree):
        self.t = tree
        self._x = 0

    def nodo(self, tipo, **props):
        n = self.t.nodes.new(tipo)
        self._x += 1
        n.location = ((self._x % 14) * 190, -(self._x // 14) * 260)
        for k, v in props.items():
            setattr(n, k, v)
        return n

    def une(self, a, b):
        self.t.links.new(a, b)

    def pon(self, sock, val):
        if val is None:
            return
        if _es(val):
            self.t.links.new(val, sock)
        else:
            if sock.type == "RGBA" and hasattr(val, "__len__") and len(val) == 3:
                val = (*val, 1.0)
            sock.default_value = val

    # ---- matemáticas
    def m(self, op, a, b=None, c=None, clamp=False):
        n = self.nodo("ShaderNodeMath", operation=op, use_clamp=clamp)
        for s, v in zip(n.inputs, (a, b, c)):
            self.pon(s, v)
        return n.outputs[0]

    def suma(self, a, b): return self.m("ADD", a, b)
    def resta(self, a, b): return self.m("SUBTRACT", a, b)
    def mul(self, a, b): return self.m("MULTIPLY", a, b)
    def div(self, a, b): return self.m("DIVIDE", a, b)
    def exp(self, a): return self.m("EXPONENT", a)
    def sat(self, a): return self.m("ADD", a, 0.0, clamp=True)

    def v(self, op, a, b=None, c=None, escala=None):
        n = self.nodo("ShaderNodeVectorMath", operation=op)
        for s, x in zip(n.inputs, (a, b, c)):
            self.pon(s, x)
        if escala is not None:
            self.pon(n.inputs["Scale"], escala)
        return n.outputs["Value"] if op in ("LENGTH", "DISTANCE", "DOT_PRODUCT") else n.outputs["Vector"]

    def xyz(self, vec):
        n = self.nodo("ShaderNodeSeparateXYZ")
        self.pon(n.inputs[0], vec)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def vec(self, x=0.0, y=0.0, z=0.0):
        n = self.nodo("ShaderNodeCombineXYZ")
        for s, q in zip(n.inputs, (x, y, z)):
            self.pon(s, q)
        return n.outputs[0]

    def rango(self, x, a, b, c=0.0, d=1.0, tipo="LINEAR"):
        n = self.nodo("ShaderNodeMapRange", interpolation_type=tipo)
        for s, q in zip(n.inputs[:5], (x, a, b, c, d)):
            self.pon(s, q)
        return n.outputs[0]

    def mix(self, f, a, b, modo="MIX", clamp=True):
        """Mezcla de color."""
        n = self.nodo("ShaderNodeMix", data_type="RGBA", blend_type=modo, clamp_factor=clamp)
        self.pon(n.inputs[0], f)
        self.pon(n.inputs[6], a)
        self.pon(n.inputs[7], b)
        return n.outputs[2]

    def mixf(self, f, a, b):
        n = self.nodo("ShaderNodeMix", data_type="FLOAT")
        self.pon(n.inputs[0], f)
        self.pon(n.inputs[2], a)
        self.pon(n.inputs[3], b)
        return n.outputs[0]

    def rampa(self, f, paradas, modo="LINEAR"):
        n = self.nodo("ShaderNodeValToRGB")
        cr = n.color_ramp
        cr.interpolation = modo
        while len(cr.elements) < len(paradas):
            cr.elements.new(.5)
        for e, (p, c) in zip(cr.elements, paradas):
            e.position = p
            e.color = (*c, 1) if len(c) == 3 else c
        self.pon(n.inputs[0], f)
        return n.outputs[0]

    def blanco(self, vec, w=None):
        """Ruido blanco: devuelve (valor, color)."""
        n = self.nodo("ShaderNodeTexWhiteNoise", noise_dimensions="3D" if w is None else "4D")
        self.pon(n.inputs["Vector"], vec)
        if w is not None:
            self.pon(n.inputs["W"], w)
        return n.outputs["Value"], n.outputs["Color"]

    def ruido(self, vec, escala=1.0, det=2.0, rug=.5, dist=0.0):
        n = self.nodo("ShaderNodeTexNoise")
        self.pon(n.inputs["Vector"], vec)
        for k, q in (("Scale", escala), ("Detail", det), ("Roughness", rug), ("Distortion", dist)):
            self.pon(n.inputs[k], q)
        return n.outputs[0]

    def imagen(self, img, vec, ext="REPEAT", interp="Linear"):
        n = self.nodo("ShaderNodeTexImage", extension=ext, interpolation=interp)
        n.image = img
        self.pon(n.inputs[0], vec)
        return n.outputs["Color"]

    def grupo(self, tree, **ent):
        n = self.nodo("ShaderNodeGroup")
        n.node_tree = tree
        for k, q in ent.items():
            self.pon(n.inputs[k.replace("_", " ")], q)
        return n

    # ---- shaders
    def bsdf(self, **ent):
        n = self.nodo("ShaderNodeBsdfPrincipled")
        for k, q in ent.items():
            self.pon(n.inputs[k.replace("_", " ")], q)
        return n.outputs[0]

    def emision(self, color, fuerza=1.0):
        n = self.nodo("ShaderNodeEmission")
        self.pon(n.inputs[0], color)
        self.pon(n.inputs[1], fuerza)
        return n.outputs[0]

    def transp(self):
        return self.nodo("ShaderNodeBsdfTransparent").outputs[0]

    def mixs(self, f, a, b):
        n = self.nodo("ShaderNodeMixShader")
        self.pon(n.inputs[0], f)
        self.une(a, n.inputs[1])
        self.une(b, n.inputs[2])
        return n.outputs[0]

    def sumas(self, a, b):
        n = self.nodo("ShaderNodeAddShader")
        self.une(a, n.inputs[0])
        self.une(b, n.inputs[1])
        return n.outputs[0]


def grupo_nuevo(nombre, tipo="ShaderNodeTree"):
    viejo = bpy.data.node_groups.get(nombre)
    if viejo:
        bpy.data.node_groups.remove(viejo)
    return bpy.data.node_groups.new(nombre, tipo)


def toma(tree, nombre, tipo, salida=False, defecto=None, minimo=None, maximo=None):
    """Declara una entrada/salida en la interfaz del grupo."""
    s = tree.interface.new_socket(nombre, in_out="OUTPUT" if salida else "INPUT", socket_type=tipo)
    if defecto is not None:
        if tipo == "NodeSocketColor" and len(defecto) == 3:
            defecto = (*defecto, 1.0)
        s.default_value = defecto
    if minimo is not None:
        s.min_value = minimo
    if maximo is not None:
        s.max_value = maximo
    return s
