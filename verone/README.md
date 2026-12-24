# AURÉVIE — «El lujo tiene una esencia»
Spot de 24,6 s · 1920×1080 · 24 fps · `AUREVIE_spot_1080p.mp4` (render en curso)

La primera versión, con el nombre VÉRONE, se conserva en `VERONE_spot_1080p.mp4`. El nombre se cambia en un solo sitio: `BRAND`, en `src/lib.py`.

| Archivo | Función |
|---|---|
| `src/lib.py` | Botella, materiales, luces, tipografía 3D (Blender `bpy` 5.3, Cycles) |
| `src/scenes.py` | Planos 2–5: cámaras, gotas, flores, iluminación animada |
| `src/render.py` | Render reanudable por fotograma (`LABEL=1`: parche de la etiqueta a 1080p) |
| `src/wave.cpp`, `src/mesh_wave.py` | Ola: simulación APIC propia y mallado |
| `src/dust.cpp`, `src/dust.py`, `src/cams.py` | Partículas con bokeh óptico |
| `src/titles.py` | Títulos en oro 3D |
| `src/score.py` | Música original sintetizada, sincronizada a los cortes |
| `src/comp.py`, `src/final.sh` | Composición, etalonaje y montaje |

Los planos 3D se trazan a 1280×720 y se escalan; etiqueta, títulos y partículas son 1080p nativos.
Tipografías: Bodoni Moda, Jost y Cinzel (SIL Open Font License).
