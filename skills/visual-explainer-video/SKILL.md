---
name: visual-explainer-video
description: >-
  Genera vídeos explicativos animados estilo 3Blue1Brown / Manim con ecuaciones
  LaTeX reales y narración en español mediante text-to-speech (edge-tts). Úsalo
  siempre que el usuario pida entender un concepto de forma visual, mediante una
  explicación en vídeo, animación matemática/geométrica o vídeo estilo Manim,
  tanto dentro de una learning-session como de forma independiente.
---

# visual-explainer-video — vídeos explicativos animados estilo 3blue1brown con tts

## propósito y principios
esta skill genera vídeos didácticos en mp4 (`1280×720`, 30 fps, h.264 + audio aac normalizado en español + capítulos por escena) que explican intuiciones matemáticas, geométricas, estadísticas o algorítmicas desde primeros principios, combinando:
- **animaciones continuas suavizadas en rgba** (rejillas deformables, halos luminosos, regiones translúcidas, vectores, curvas de nivel, iteraciones paso a paso y transiciones *crossfade* suaves entre escenas) con estética oscura estilo *3blue1brown / manim*.
- **ecuaciones latex reales en `\displaystyle`** compiladas en tipografía *computer modern* mediante `tinytex` (`pdflatex`) + `pypdfium2`, reutilizables tanto en el panel derecho como **dentro del propio gráfico izquierdo**.
- **narración neural en español normalizada (`loudnorm`)** con micro-silencio inicial (`0.35 s`) para evitar cortes al reproducir en obsidian, generada con `edge-tts` (voz recomendada: `es-ES-AlvaroNeural`, alternativa femenina: `es-ES-ElviraNeural`).
- **motor reutilizable local** en `_agents/skills/visual-explainer-video/scripts/video_engine.py`, sin depender de `sudo` ni librerías c del sistema (`cairo`/`pango`).

**frontera con excalidraw (`learning-session`):** usar esta skill cuando haga falta ver una **transformación, iteración o mecanismo en movimiento** acompañado de narración; para estructura estática, mapas de bloques, redes conceptuales, cuadrantes 2x2 o pizarras editables, usar los diagramas excalidraw de `learning-session`.

*(si en el futuro el entorno cuenta además con `manim` community instalado y operativo, se puede usar `manim` manteniendo el mismo guion por escenas, la misma paleta, la misma calidad de audio y el mismo qa visual obligatorio).*

---

## flujo de ejecución obligatorio (6 pasos)

### paso 1: diseñar el guion visual y la narración hablada (5–8 escenas)
antes de escribir código, planificar un guion conciso (~90–180 segundos en total; idealmente 15–25 s por escena para mantener ritmo vivo) estructurado desde primeros principios:
1. **apertura con problema o paradoja:** mostrar visualmente por qué la intuición ingenua o el método clásico falla (ej. círculo euclídeo equivocándose con variables correlacionadas, mínimos locales, *overfitting*, etc.).
2. **mecanismo geométrico paso a paso:** descomponer la fórmula en movimientos simples y visibles (rotar, estirar, proyectar, iterar, actualizar pesos) con una transición animada por escena.
3. **cierre integrador:** devolver la intuición al espacio original, conectar con el resto del temario y cerrar con 2–3 reglas prácticas o precauciones.

reglas de redacción para audio y pantalla:
- **tildes obligatorias en español (narración y pantalla):** escribir **siempre** tildes y eñes correctas tanto en `narration` (sin tildes `edge-tts` pronuncia mal palabras como *están*, *engañan* o *atípico*) como en los textos visibles en pantalla.
- **voz natural en español para `edge-tts`:** escribir números decimales, signos y símbolos griegos tal como deben pronunciarse (*"cero coma noventa y cinco"*, *"sigma a la menos uno"*, *"dos coma cero tres"*, *"épsilon"*), evitando siglas crudas o fórmulas literales dentro del texto del tts.
- **cero saturación visual:** el panel derecho muestra únicamente el título de la escena, 1–2 ecuaciones latex limpias y 3–5 líneas breves o indicadores numéricos en vivo; toda explicación extensa va en la voz narrada, nunca como párrafos densos en pantalla.
- **sin emojis ni encabezados en mayúsculas** en nombres de archivo, títulos ni embeds, siguiendo `_agents/rules/obsidian-style.md`.

---

### paso 2: preparar el script en `scratch/` usando `video_engine.py`
guardar el script específico del vídeo dentro del directorio temporal `scratch/` del agente (nunca dejar scripts sueltos, `.mp3`/`.wav` ni `__pycache__` dentro de la bóveda) e incluir **`sys.dont_write_bytecode = True`** antes de importar `video_engine` (ver referencia funcional completa en `_agents/skills/visual-explainer-video/examples/mahalanobis_example.py`).

qué ofrece automáticamente `video_engine.py` (v2):
- **lienzo izquierdo rgba (`804×608`) con supersampling 2x** (`1608×1216` -> `LANCZOS`) y clase **`PlotCanvas`**: coordenadas mundo→píxel (`to_px`), rejilla fija o linealmente deformable (`draw_grid`), ejes con marcas (`draw_axes`), puntos con brillo/halo (`draw_glow_point`), etiquetas con píldora oscura anti-solape (`draw_pill_label`) y pegado directo de sprites latex en el gráfico (`draw_latex`, pasando `tex` como 8.º parámetro opcional de `draw_plot_fn`).
- **panel derecho estructurado (`PanelBuilder`)**: cabecera con separador (`heading`), cajas de ecuación (`latex_box`), bullets con *word-wrap* automático y aparición progresiva (`bullet` + `sub_progress`), tarjetas de alerta/intuición (`callout`), lecturas en vivo (`metric_box`) y **detección automática de *overflow*** si el contenido rebasa el borde inferior.
- **caché por hash en `work_dir/cache/`:** reutiliza automáticamente clips `edge-tts` y sprites `pdflatex` (compilados con `\displaystyle` por defecto) entre iteraciones de qa si el texto o la fórmula no cambiaron.
- **transiciones, audio y compresión óptima:** *crossfade* suave entre escenas (`0.30 s`), *fade-in* con micro-silencio inicial (`0.35 s`), normalización `loudnorm` (`-16 LUFS`), **capítulos mp4 por escena**, render multihilo con cromo precacheado y exportación compacta (`libx264 -crf 20 -tune animation`, `yuv420p`, `aac 112k`, `-movflags +faststart`).

---

### paso 3: qa visual rápido antes del render completo (`qa_only=True`)
**no renderizar el mp4 completo a ciegas.** ejecutar primero el script con **`qa_only=True`** (tarda ~3–5 segundos, sin codificar miles de frames):
1. genera automáticamente 3 fotogramas clave por escena (`20%`, `58%`, `92%`) en `work_dir/qa_frames/` y una **hoja de contacto** `qa_contact_sheet.png`, además de imprimir cualquier aviso `[QA WARN]` de *overflow* de `PanelBuilder`.
2. **inspección obligatoria con `read_file`:** abrir `qa_contact_sheet.png` y los fotogramas individuales críticos para comprobar:
   - cero solapamiento entre etiquetas, ejes, curvas o ecuaciones latex (tanto al inicio como al cierre de cada escena).
   - cero texto recortado ni *overflow* en el panel derecho.
   - tildes correctas, ecuaciones legibles en `\displaystyle` y buen contraste sobre `#0b0e14` / `#111621`.
3. si hay cualquier defecto visual, ajustar coordenadas o tamaños y repetir `qa_only=True` hasta que todos los fotogramas estén limpios.

---

### paso 4: renderizado final y verificación técnica
solo tras aprobar el qa visual:
1. lanzar el render completo (`qa_only=False`; usar ejecución en segundo plano con `NotificationTimeoutSeconds` si supera ~90 s de vídeo). los sprites latex ya compilados en el paso 3 se reutilizan automáticamente desde la caché.
2. **verificación de streams y capítulos:** comprobar con `ffmpeg -i <archivo.mp4>` que existen ambas pistas (`h264 yuv420p 1280x720 30fps` + `aac 48000 Hz stereo`), capítulos de escena embebidos, tamaño razonable y duración coherente.

---

### paso 5: guardado e integración en la bóveda
- **ruta oficial:** guardar el archivo final en:
  `extras/_archieves/videos/YYYY-MM-DD - <tema en minúsculas>.mp4`
- **embebido en obsidian:**
  - si el vídeo acompaña a una sesión activa en `time/learning_sessions/`, embeberlo en el subapartado exacto donde se explica el concepto mediante sintaxis nativa:
    `![[YYYY-MM-DD - <tema en minúsculas>.mp4]]`
  - si el usuario solicita embeberlo en una nota de `knowledge_base/concepts/`, hacerlo únicamente tras su confirmación explícita según `_agents/rules/agent-guardrails.md`.
- **validación final:** verificar que la nota editada mantiene todos los encabezados en minúsculas, cero emojis y que no queda ningún archivo temporal ni `__pycache__` dentro de la bóveda.

---

## dependencias locales esperadas
- python 3 con `edge-tts`, `imageio-ffmpeg`, `pillow` y `pypdfium2`.
- `pdflatex` (`tinytex` en `~/.local/bin/pdflatex` o en `PATH`).
- fuentes ttf (`Segoe UI` / `Consolas` en `/mnt/c/Windows/Fonts/` con fallback automático a `DejaVu Sans` / `DejaVu Sans Mono` en `/usr/share/fonts/`).
