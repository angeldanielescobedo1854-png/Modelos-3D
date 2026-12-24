# Megaciudad Cyberpunk · Blender + Python

Metrópolis nocturna de **12,4 km de extremo a extremo** generada íntegramente por código: geometría real, materiales PBR,
tráfico animado y siete encuadres listos para renderizar.

![Vista cinematográfica](renders/CAM_1_Cinematografica.jpg)

| | |
|---|---|
| ![Panorámica](renders/CAM_2_Panoramica.jpg) | ![Calle](renders/CAM_3_Calle.jpg) |
| ![Entre rascacielos](renders/CAM_4_Entre_Rascacielos.jpg) | ![Aérea](renders/CAM_5_Aerea.jpg) |
| ![Distrito acuático](renders/CAM_6_Distrito_Acuatico.jpg) | ![Industrial](renders/CAM_7_Industrial.jpg) |

**Cifras de la versión `alta`:** 22 927 edificios (7 141 en el núcleo y el resto en la periferia), 64 millones de caras en escena
a partir de 2,2 millones únicas, 124 000 instancias, 35 arquetipos de edificio con 3 niveles de detalle, 67 materiales.
Se construye en unos 30 segundos.

## Abrirla

**Opción rápida:** abre `megaciudad.blend` en Blender 5.2 o posterior. Las texturas van incrustadas.
Pulsa espacio para ver moverse vehículos, trenes, barcos, drones y anuncios.

> La vista *Material Preview* o *Rendered* con toda la ciudad exige una GPU decente. Para navegar con soltura usa *Solid*
> y ejecuta `herramientas/aplicar_lod.py` con `FORZAR = 2`.

**Regenerarla** (con Blender instalado):

```bash
blender -b -P construir_ciudad.py -- --calidad alta --guardar megaciudad.blend --empaquetar
blender -b -P construir_ciudad.py -- --calidad alta --render todas          # las 7 cámaras
blender -b -P construir_ciudad.py -- --calidad cine --render CAM_1          # una sola, a 4K
```

Las imágenes de arriba se hicieron con `--calidad alta --muestras 48`: unos 6 minutos cada una en 4 núcleos de CPU.
Sin `--muestras`, la calidad `alta` usa 192 y tarda bastante más.

Para renderizar el vuelo completo (720 fotogramas; conviene una GPU):

```bash
blender -b megaciudad.blend --python-expr "import bpy; bpy.context.scene.camera = bpy.data.objects['CAM_8_Vuelo']" -o //vuelo/ -a
```

Para el recorrido por los seis distritos (`CAM_9_Recorrido`, 40 s) hay un proceso más rápido: pocas muestras por fotograma y un
acabado temporal que las acumula. Tarda unas 2 horas en 4 núcleos de CPU, y si se interrumpe continúa donde estaba.
Esta cámara se añadió después de guardar `megaciudad.blend`, así que primero hay que regenerar la escena:

```bash
pip install bpy==5.2.6 opencv-python-headless OpenEXR      # y ffmpeg
python construir_ciudad.py --calidad alta --empaquetar --guardar video.blend
python herramientas/render_video.py video.blend fotogramas
python herramientas/montar_video.py fotogramas recorrido.mp4
```

También funciona sin Blender instalado: `pip install bpy==5.2.6` (Python 3.13) y `python construir_ciudad.py --calidad media ...`

| Opción | Efecto |
|---|---|
| `--calidad` | `borrador`, `media`, `alta`, `cine`: variantes por edificio, tráfico, muestras y resolución |
| `--render` | `todas` o prefijos separados por comas (`CAM_1,CAM_3`) |
| `--fotograma N` | instante de la animación |
| `--escala P` / `--muestras N` | porcentaje de resolución / muestras de Cycles, para pruebas |

## Cámaras

| Cámara | Vista |
|---|---|
| `CAM_1_Cinematografica` | desde un muelle técnico a 360 m, frente al distrito financiero (referencia 1) |
| `CAM_2_Panoramica` | toda la metrópolis siguiendo el río (referencia 3) |
| `CAM_3_Calle` | nivel de calle en la avenida comercial, con la catedral al fondo (referencia 2) |
| `CAM_4_Entre_Rascacielos` | cañón urbano a 205 m |
| `CAM_5_Aerea` | picado desde 1 850 m |
| `CAM_6_Distrito_Acuatico` | a ras de río, entre medusas holográficas |
| `CAM_7_Industrial` | refinerías y torres de refrigeración |
| `CAM_8_Vuelo` | recorrido animado de 30 s (fotogramas 1-720): río, avenida central y vuelta al centro |
| `CAM_9_Recorrido` | recorrido animado de 40 s por los seis distritos (fotogramas 1-960) |

## Cómo está organizado

```
construir_ciudad.py          punto de entrada
megaciudad/
  config.py                  distritos, niebla, paleta, LOD y calidad: casi todo se ajusta aquí
  trazado.py                 callejero curvo, río, manzanas, parcelas y elección de edificio
  construir.py               orquestador
  nucleo/       malla.py     Kit: modelado modular vectorizado     nodos.py, geonodos.py
  materiales/   grupos.py    atmósfera, ventanas y tiempo          biblioteca.py  (materiales PBR)
  edificios/    comun.py     módulos (piel, balcones, azoteas...)  catalogo.py    (prototipos y LOD)
                financiero, comercial, residencial, industrial, tecnologico, acuatico, hitos
  infraestructura/           suelo.py (calles, río, canales)       vias.py (autopistas, monorraíl, pasarelas)
  vida/                      vehiculos.py, calle.py, hologramas.py
  escena/                    ambiente.py, camaras.py, lod.py
herramientas/                generar_texturas.py, aplicar_lod.py, render_video.py, montar_video.py
recursos/                    texturas propias, PBR CC0 y tipografías libres (ver CREDITOS.md)
```

## Ampliarla

**Un edificio nuevo.** Escribe una función en el módulo de su distrito y regístrala en `ARQUETIPOS`. El trazado empezará a
colocarla donde encaje por tamaño y altura:

```python
def mi_torre(o):
    P = rect(50, 40)
    zocalo_tiendas(o, P)
    torre(o, P, 6.2, 180, "vidrio_cian", vano=3, mont=(.4, .8, 1))   # vidrio + montantes + forjados
    azotea(o, P, 180, mastil=30)
    o.meta.update(base=(50, 40), alto=180)

ARQUETIPOS["mi_torre"] = (mi_torre, 2)      # (función, peso)
```

**Un distrito.** Añade una entrada en `DISTRITOS` (`config.py`), su módulo en `edificios/` y su lote en `Trazado.LOTE`.

**Más extensión.** Sube `RADIO_CIUDAD` y `RADIO_PERIFERIA`. **Otra ciudad.** Cambia `SEMILLA`.

**Otra atmósfera.** Edita `NIEBLA` y los `tinte` de cada distrito, o directamente los grupos `NG_Atmosfera` y
`NG_ColorNiebla` dentro del .blend: afectan a toda la ciudad a la vez.

## Decisiones técnicas

- **Instancias.** Cada arquetipo se modela una vez por variante y LOD; los edificios comparten malla y el
  shader les da ventanas distintas a cada uno a partir de su identificador.
- **LOD.** Tres niveles por distancia a la cámara más próxima (650 m y 2 100 m). La periferia son puntos con Geometry Nodes.
- **Niebla.** Es analítica (integral exponencial en altura dentro del shader), no un volumen de Cycles. No mete ruido, vale para
  reflejos y permite renderizar sin GPU. Los haces de luz son conos aditivos.
- **Rebote de calle.** Las fachadas reciben un término emisivo que aproxima la luz indirecta del neón.
- **Tráfico.** Todo depende del fotograma: no hay simulaciones que hornear.

## Límites que conviene saber

- La niebla no es un volumen simulado: no proyecta sombras volumétricas ni se arremolina con el tráfico.
- Los renders se han hecho con Cycles en CPU. EEVEE lleva ajustes básicos, pero no se ha probado.
- Los edificios no tienen interiores modelados: tras cada ventana hay una textura.
- `megaciudad.blend` está guardado con Blender 5.2 y las versiones anteriores no lo abren. Los scripts apuntan a 4.2 o posterior,
  aunque solo se han ejecutado en 5.2.
- Los edificios lejanos usan mallas simplificadas. Si mueves la cámara a otra zona, ejecuta `herramientas/aplicar_lod.py`.
  Si aun así falta detalle, añade esa cámara en `camaras.py` y regenera la ciudad.
