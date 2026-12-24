"""Reajusta los LOD de los edificios a la cámara activa.

En Blender: abre este archivo en el editor de texto y pulsa Ejecutar.
FORZAR = None usa la distancia; 0, 1 o 2 fija un nivel (2 = viewport ligero)."""
import bpy

FORZAR = None
DISTANCIAS = (650.0, 2100.0)

cam = bpy.context.scene.camera.matrix_world.translation
cambios = 0
for ob in bpy.context.scene.objects:
    base = ob.get("prototipo")
    if not base:
        continue
    c = ob.matrix_world.translation.copy()
    c.z += ob.get("alto", 0) / 2
    d = (c - cam).length
    n = FORZAR if FORZAR is not None else (0 if d < DISTANCIAS[0] else 1 if d < DISTANCIAS[1] else 2)
    for k in sorted(range(3), key=lambda q: abs(q - n)):    # el nivel más cercano que exista en el archivo
        me = bpy.data.meshes.get(f"{base}_LOD{k}")
        if me:
            cambios += ob.data != me
            ob.data = me
            break
print(f"LOD: {cambios} edificios actualizados")
