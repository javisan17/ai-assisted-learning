# Aprendizaje con IA — Sistema reproducible de estudio autodidacta

Repositorio de **skills, motores visuales y protocolos pedagógicos** para convertir a un agente de IA en un tutor autodidacta estricto, riguroso y reproducible integrado con **Obsidian**.

El objetivo es que cualquier persona pueda reproducir un flujo completo de aprendizaje profundo con IA que combine:

- **Sesiones de estudio guiadas en Obsidian** (registro íntegro, diagnóstico inicial, repaso acumulativo y destilación de conceptos al grafo de conocimiento).
- **Material visual explicativo de alta precisión**: pizarras y *slides* editables en **Excalidraw** y **vídeos animados en español** estilo *3Blue1Brown / Manim* con ecuaciones LaTeX reales y narración neural.
- **Rigor docente y protocolo anti-alucinación**: la IA actúa como un profesor exigente que verifica y contrasta sus afirmaciones antes de enseñarlas, valida visualmente cada diagrama o fotograma antes de entregarlo y evalúa la comprensión real sin atajos.

---

## Principios pedagógicos y anti-alucinación

Este proyecto parte de una premisa clara: **aprender con IA solo funciona si la IA es estricta consigo misma y con el estudiante**.

1. **Verificación previa y contraste múltiple (anti-alucinación)**
   - Antes de explicar un bloque, trazar un mapa conceptual o escribir una ecuación, el agente contrasta hechos críticos, definiciones, teoremas, signos y mecanismos (mediante subagentes de verificación o fuentes fiables) para detectar inconsistencias y evitar alucinaciones.
   - Si algo es dudoso o requiere confirmación, se verifica antes de incorporarlo a la explicación o a la nota de Obsidian.
2. **Enseñanza desde primeros principios**
   - Se prioriza el *por qué existe* un concepto, qué problema resuelve y cuál es su intuición geométrica o causal, antes que memorizar sintaxis o documentación superficial.
3. **Evaluación exigente sin pistas**
   - **Diagnóstico inicial** (día 1) para detectar qué dominas ya y no hacerte perder el tiempo repitiendo lo sabido.
   - **Repaso acumulativo** (día 2+) que mezcla conceptos de sesiones anteriores y refuerza los puntos débiles.
   - **Quizzes intermedios y test final** con reglas estrictas anti-pistas: opciones de igual longitud y densidad técnica, distractores plausibles basados en confusiones reales, neutralidad tipográfica y rotación real de respuestas correctas.
4. **QA visual obligatorio antes de entregar contenido**
   - Ningún diagrama Excalidraw ni ningún vídeo se entrega «a ciegas»: primero se validan programáticamente y se inspeccionan en vista previa PNG (fotogramas clave y hoja de contacto) para garantizar cero solapamientos, texto legible, tildes correctas y contraste limpio.
5. **Registro íntegro y conocimiento duradero**
   - Cada sesión diaria se guarda completa en Obsidian (sin resúmenes telegráficos) y, al cerrar, el agente propone notas atómicas para destilar los conceptos consolidados a tu base de conocimiento.

---

## Estructura del repositorio

```text
.
├── README.md
├── .gitignore
└── skills/
    ├── learning-session/                  # Tutor socrático en Obsidian + Excalidraw
    │   ├── SKILL.md
    │   ├── references/
    │   │   └── excalidraw-schema.md       # Patrones visuales y guía de QA para pizarras
    │   └── scripts/
    │       └── excalidraw_builder.py      # Generador y validador de archivos .excalidraw.md
    └── visual-explainer-video/            # Vídeos animados estilo 3Blue1Brown en español
        ├── SKILL.md
        ├── scripts/
        │   └── video_engine.py            # Motor de render RGBA + LaTeX + edge-tts + MP4
        └── examples/
            └── mahalanobis_example.py     # Ejemplo completo ejecutable (QA + render)
```

---

## Skills incluidas

### 1. `learning-session`
Ruta: [`skills/learning-session/SKILL.md`](skills/learning-session/SKILL.md)

Conduce sesiones interactivas de aprendizaje en Obsidian con un flujo de 6 pasos:

1. **Lectura previa del grafo** y de sesiones anteriores del mismo tema.
2. **Diagnóstico inicial** (día 1) o **test de repaso acumulativo** (día 2+).
3. **Plan verificado y mapa visual en Excalidraw**: verificación factual previa + mapa de bloques generado con `excalidraw_builder.py` y revisado visualmente.
4. **Enseñanza intuitiva bloque a bloque**: explicaciones desde primeros principios, *slides* y diagramas Excalidraw incrustados inline, y mini-quizzes tras cada bloque.
5. **Test final de consolidación** al cierre de la sesión diaria.
6. **Propuesta de destilación** de conceptos atómicos hacia `knowledge_base/concepts/` (siempre con confirmación previa del usuario).

### 2. `visual-explainer-video`
Ruta: [`skills/visual-explainer-video/SKILL.md`](skills/visual-explainer-video/SKILL.md)

Genera vídeos didácticos en MP4 (`1280×720`, 30 fps, H.264 + audio AAC normalizado en español + capítulos por escena) para explicar transformaciones, iteraciones o intuiciones geométricas y matemáticas en movimiento:

- **Estética oscura estilo 3Blue1Brown / Manim** sobre lienzo RGBA con supersampling 2x (`PlotCanvas` + `PanelBuilder` con detección automática de *overflow*).
- **Ecuaciones LaTeX reales** en `\displaystyle` compiladas con `pdflatex` (TinyTeX) + `pypdfium2`, reutilizables tanto en el panel lateral como dentro del propio gráfico.
- **Narración neural en español** con `edge-tts` (`es-ES-AlvaroNeural` o `es-ES-ElviraNeural`), normalizada con `loudnorm` y con caché por hash para iterar rápido.
- **Modo `--qa-only`** que genera en segundos 3 fotogramas clave por escena (`20%`, `58%`, `92%`) y una hoja de contacto (`qa_contact_sheet.png`) para inspección visual previa al render completo.

### Cuándo usar Excalidraw vs. Vídeo animado

| Necesidad didáctica | Herramienta recomendada |
| --- | --- |
| Mapas de bloques, redes conceptuales, comparativas antes/después, cuadrantes 2×2, árboles de decisión, pizarras editables | **Excalidraw** (`learning-session`) |
| Transformaciones geométricas, deformación de rejillas, convergencia iterativa, algoritmos paso a paso con narración hablada | **Vídeo animado MP4** (`visual-explainer-video`) |

---

## Requisitos e instalación

### 1. Dependencias de Python

Requiere **Python 3.10+** y los siguientes paquetes:

```bash
pip install edge-tts imageio-ffmpeg pillow pypdfium2
```

### 2. Compilador LaTeX (para ecuaciones en `visual-explainer-video`)

Instala `pdflatex` mediante [TinyTeX](https://yihui.org/tinytex/) (ligero, sin requerir `sudo`) o TeX Live, asegurando que `pdflatex` esté en tu `PATH` o en `~/.local/bin/pdflatex`.

> Las fuentes tipográficas usan `Segoe UI` / `Consolas` si están disponibles (por ejemplo en Windows/WSL) con *fallback* automático a `DejaVu Sans` / `DejaVu Sans Mono` en Linux.

### 3. Instalar las skills en tu agente de IA

Copia (o enlaza simbólicamente) las carpetas de `skills/` al directorio de skills de tu agente o de tu bóveda de Obsidian. Por ejemplo:

```bash
# Ejemplo para un directorio de skills global o de proyecto
cp -r skills/learning-session skills/visual-explainer-video /ruta/a/tus/skills/
```

### 4. Estructura recomendada en Obsidian

Las skills están preparadas para integrarse de forma limpia en una bóveda de Obsidian con la siguiente convención de carpetas (puedes adaptarla en cada `SKILL.md` si usas otra estructura):

```text
tu-boveda/
├── time/learning_sessions/          # Notas diarias: YYYY-MM-DD - <tema>.md
├── knowledge_base/concepts/         # Notas atómicas destiladas tras cada sesión
├── knowledge_base/sources/          # Fuentes o lecturas vinculadas
└── extras/
    ├── _templates/                  # Plantillas de sesión y de concepto
    └── _archieves/
        ├── excalidraw/              # Pizarras y mapas .excalidraw.md
        └── videos/                  # Vídeos MP4 embebidos en las sesiones
```

---

## Uso rápido

### Probar el motor de vídeo (ejemplo incluido)

Primero ejecuta el modo de inspección rápida (`--qa-only`) para generar los fotogramas de control y la hoja de contacto sin renderizar todo el vídeo:

```bash
python3 skills/visual-explainer-video/examples/mahalanobis_example.py --qa-only
```

Una vez verificado que la hoja de contacto (`qa_contact_sheet.png`) no tiene solapes ni recortes, lanza el render completo en MP4:

```bash
python3 skills/visual-explainer-video/examples/mahalanobis_example.py
```

### Iniciar una sesión de aprendizaje con tu agente

Con las skills cargadas en tu agente de IA, basta con pedirle:

> *"Quiero iniciar una `learning-session` sobre [tema]. Hazme primero el diagnóstico completo, verifica rigurosamente cada concepto antes de explicarlo y apóyate en diagramas Excalidraw y vídeos explicativos cuando ayude a ver la intuición."*

---

## Licencia

Pendiente de definir por el autor (por ejemplo, MIT).
