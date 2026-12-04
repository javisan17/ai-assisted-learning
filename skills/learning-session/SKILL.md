---
name: learning-session
description: >-
  Conduce sesiones interactivas de aprendizaje guiadas por IA en time/learning_sessions/,
  inspiradas en amosblomqvist/learn y explicaciones visuales estilo Manim desde
  primeros principios. Úsalo cuando el usuario quiera aprender o dominar un tema
  con diagnóstico inicial completo, mapa verificado en Excalidraw, quizzes
  intermedios, test final y propuesta de destilación a knowledge_base/concepts/.
---

# learning-session — protocolo de aprendizaje activo con ia

## propósito y principios rectores
este skill convierte al agente en un tutor socrático guiado por primeros principios e intuición visual (estilo *3blue1brown / manim*), manteniendo el registro completo de cada sesión diaria en una nota dentro de `time/learning_sessions/` y proponiendo al cierre los conceptos consolidados para `knowledge_base/concepts/`.

reglas clave:
- **independencia de documentación:** este flujo no sigue la metodología basada en documentación ni referencia de apis; prioriza intuición, modelos mentales claros, porqués y práctica guiada.
- **1 nota = 1 sesión diaria (`YYYY-MM-DD - <tema>.md`):** cada día de estudio genera su propia nota (sin sufijos de bloque en el nombre del archivo). **no es una nota por bloque**: una misma sesión diaria puede cubrir uno o varios bloques; si el usuario continúa el mismo día tras un cierre previo, se reabre la nota de ese día (`status: in progress`), se añade el nuevo bloque y al terminar se actualiza el test final del día y se vuelve a cerrar (`status: done`). solo cuando cambia el día (día 2+) se crea una nota nueva con la fecha de ese nuevo día.
- **bloques siempre cerrados:** nunca se deja un bloque de contenido a medias. cada sesión diaria cierra completamente los bloques que abre, finaliza con su test de consolidación del día, propone sus conceptos y pasa a `status: done`.
- **registro completo estilo `md-log` (prohibido resumir):** el usuario parte de una nota creada con `learning_session_template.md`. el agente es responsable de redactar **íntegra** en la nota toda explicación dada en consola (con ejemplos, analogías y fórmulas completas), nunca resúmenes telegráficos.
- **formato de los tests y quizzes (prioridad a selección múltiple rigurosa):** en todos los tests (diagnóstico inicial, repaso acumulativo, quizzes intermedios y test final) se pueden combinar preguntas cortas de razonamiento abierto con **preguntas tipo test de selección con opciones** (`a`, `b`, `c`, `d` — o mediante selección interactiva con `ask_question` cuando proceda). las preguntas **tipo test de selección deben ser más frecuentes** que las abiertas y deben cumplir **obligatoriamente** las reglas de diseño anti-pistas:
  1. **igualdad de longitud y detalle:** todas las opciones (`a`, `b`, `c`, `d`) deben tener una extensión y densidad técnica equivalentes (diferencia aproximada $\le 20\%$); prohibido hacer la correcta más larga, más matizada o la única con paréntesis explicativos.
  2. **distractores plausibles (cero opciones absurdas):** cada distractor debe basarse en una confusión real frecuente, un concepto vecino mal aplicado, un orden invertido de pasos o una solución válida para otro escenario distinto al preguntado; prohibido incluir opciones disparatadas que se descarten solo por sentido común.
  3. **neutralidad de estilo y léxico:** usar exactamente el mismo formato (negritas, comillas, código) y tono profesional en las 4 opciones, sin concentrar palabras delatoras (*"siempre"*, *"nunca"*, *"imposible"*) solo en los distractores ni copiar literal el apunte solo en la correcta.
  4. **rotación real de letras correctas:** distribuir la respuesta correcta de forma variada entre `a`, `b`, `c` y `d` evitando concentrarla en `a)` o `b)`.
  5. **control previo:** antes de mostrar un test, verificar que no pueda acertarse por intuición de formato ni por descarte obvio; si la correcta "destaca a simple vista", reescribir opciones hasta igualarlas.
- **estándar de bóveda:** cumplir estrictamente `_agents/rules/obsidian-style.md` (encabezados en minúsculas, cero emojis/iconos, sintaxis `[[...]]`), `_agents/rules/obsidian-properties.md` y `_agents/rules/agent-guardrails.md`.
- **notación matemática:** usar sintaxis latex (`$...$` en línea, `$$...$$` en bloque) cuando aporte precisión conceptual.
- **pizarras y slides visuales en excalidraw (prohibido "puro texto entre cajitas"):** todo dibujo excalidraw debe generarse con [excalidraw_builder.py](./scripts/excalidraw_builder.py) y pasar **qa visual obligatorio** (vista previa png en `scratch/` inspeccionada con `read_file`) siguiendo [excalidraw-schema.md](./references/excalidraw-schema.md). además del mapa general de bloques en `## 2.`, crear **archivos `.excalidraw.md` individuales** para relacionar conceptos o explicar mecanismos como slides de pizarra sueltas incrustadas justo en su apartado de `## 3.` — tanto por iniciativa del tutor cuando aporte claridad real como siempre que el usuario lo pida.
- **frontera excalidraw vs vídeo animado:** usar **excalidraw** para estructura estática, mapas de bloques, redes conceptuales, comparativas antes/después, cuadrantes 2x2, árboles de decisión y geometría de pizarra editable; activar `_agents/skills/visual-explainer-video/SKILL.md` cuando haga falta ver una **transformación o iteración en movimiento** con narración (o siempre que el usuario pida explícitamente un vídeo estilo *3blue1brown / manim*), guardando el mp4 en `extras/_archieves/videos/` y embebiéndolo en la nota de sesión con `![[YYYY-MM-DD - <tema>.mp4]]`.

---

## flujo de ejecución (6 pasos)

### paso 0: lectura previa del grafo y sesiones anteriores
antes de hacer la primera pregunta al usuario:
1. buscar en `knowledge_base/concepts/`, `knowledge_base/sources/`, `+/` y `time/learning_sessions/` notas relacionadas con el tema solicitado.
2. **si existen sesiones previas del mismo `topic` (día 2, día 3, etc.):** leerlas todas para recuperar el diagnóstico inicial, el mapa excalidraw, los bloques ya cubiertos, los conceptos destilados y los puntos débiles registrados.
3. crear (si no existe ya) la nota del día en `time/learning_sessions/YYYY-MM-DD - <tema en minúsculas>.md` usando la estructura de `extras/_templates/learning_session_template.md` y rellenar `topic` en el frontmatter.
4. definir `## objetivo medible` para la sesión del día (y si es continuación, enlazar **todas** las sesiones anteriores del mismo `topic`).

---

### paso 1: diagnóstico inicial o test de repaso acumulativo
el comportamiento del paso 1 depende de si es el **día 1** del tema o una **sesión de continuación (día 2+)**:

- **si es el día 1 (tema nuevo):**
  1. diseñar un cuestionario diagnóstico **completo y escalonado** que abarque fundamentos básicos, mecanismos intermedios y conceptos avanzados del tema objetivo, para detectar qué domina ya el usuario y **no explicarle cosas que ya sabe**.
  2. presentar las preguntas de forma ágil antes de explicar teoría y evaluar las respuestas con rigor.
  3. registrar en `## 1. diagnóstico inicial` preguntas, respuestas, evaluación, conceptos ya dominados (que se omiten) y brechas detectadas.

- **si es día 2+ (sesión de continuación sobre el mismo `topic`):**
  1. **no** repetir el diagnóstico general desde cero.
  2. lanzar un **pequeño test de repaso acumulativo** con preguntas de **todas las sesiones anteriores** de ese tema (p. ej. en la sesión 2 sobre la sesión 1; en la sesión 3 mezclando contenidos de la sesión 1 y de la sesión 2), priorizando lo que quedó más débil.
  3. registrar en `## 1. diagnóstico inicial` los enlaces a **todas** las sesiones anteriores del mismo `topic` (ej. `sesiones previas: [[YYYY-MM-DD - <tema>]], [[YYYY-MM-DD - <tema>]]...`), las preguntas de repaso, las respuestas y cualquier brecha que convenga reforzar antes de abrir el siguiente bloque.

---

### paso 2: plan verificado y mapa visual en excalidraw
1. **verificación factual (anti-alucinación):** antes de enseñar o dibujar el mapa, verificar hechos críticos, definiciones, ecuaciones o mecanismos (mediante subagente de verificación o búsqueda cuando haga falta) para evitar alucinaciones.
2. **plan por bloques:**
   - en el día 1: ordenar las brechas detectadas en bloques progresivos desde primeros principios.
   - en el día 2+: retomar directamente el siguiente bloque pendiente de la ruta.
3. **mapa general de bloques en excalidraw:**
   - en el día 1: generar el mapa de ruta por bloques en `extras/_archieves/excalidraw/excalidraw - YYYY-MM-DD - <tema> - mapa.excalidraw.md` mediante [excalidraw_builder.py](./scripts/excalidraw_builder.py) + qa visual en `scratch/` siguiendo [excalidraw-schema.md](./references/excalidraw-schema.md) (manteniendo la división por bloques limpia, con jerarquía y flechas de dependencia, sin bloques saturados de texto) y embeberlo en `## 2. mapa del tema (excalidraw)` con `![[excalidraw - YYYY-MM-DD - <tema> - mapa.excalidraw|100%]]`.
   - en el día 2+: enlazar ese mismo mapa general en `## 2. mapa del tema (excalidraw)`. los diagramas explicativos o relacionales de cada bloque **no** se amontonan en `## 2.`, sino que se incrustan inline en su subapartado exacto dentro de `## 3.`.

---

### paso 3: enseñanza intuitiva (primeros principios) y quizzes intermedios
avanzar **un bloque a la vez** y completar cada bloque abierto dentro de la sesión del día:
1. **explicación estilo manim / primeros principios:**
   - partir del problema o pregunta motivadora (*por qué existe esto* y *qué pasaría sin ello*).
   - construir la intuición visual/geométrica o causal paso a paso (apoyándose en latex y en slides excalidraw cuando aporte claridad), justificando cada afirmación.
   - **sin** alinear la explicación a documentación técnica o guías de api.
2. **slides visuales y mapas relacionales en excalidraw (inline en `## 3.`):**
   - cuando el tutor detecte que un concepto gana claridad real con un dibujo (geometría, relaciones entre conceptos, contraste problema→solución, matriz 2x2 de *trade-offs*, árbol de decisión o flujo mecánico) — y siempre que el usuario lo solicite —, generar un **archivo `.excalidraw.md` individual** en `extras/_archieves/excalidraw/excalidraw - YYYY-MM-DD - <concepto>.excalidraw.md` usando [excalidraw_builder.py](./scripts/excalidraw_builder.py) y uno de los 6 patrones de [excalidraw-schema.md](./references/excalidraw-schema.md).
   - pasar **siempre** `validate()` + inspección visual de la vista previa png en `scratch/` con `read_file` antes de guardarlo, evitando cualquier solape o caja cargada de texto.
   - embeberlo con `![[excalidraw - YYYY-MM-DD - <concepto>.excalidraw|100%]]` **directamente en el subapartado de `## 3.`** donde se explica ese concepto.
3. **mini-quiz o reto del bloque:**
   - al terminar el bloque, lanzar 1–3 preguntas de comprensión profunda, transferencia o predicción (priorizando **preguntas tipo test con opciones de selección** frente a preguntas abiertas, combinándolas cuando aporte valor, cumpliendo estrictamente las **reglas anti-pistas**: igual longitud, distractores realistas y rotación de letras) y **esperar la respuesta del usuario**.
   - dar feedback inmediato (correcto/incorrecto + explicación del porqué).
4. **registro íntegro en la nota:** volcar en `## 3. desarrollo guiado y quizzes intermedios` la explicación completa dada al usuario (con todos sus ejemplos, fórmulas y slides excalidraw embebidas, sin resumir) junto con el mini-quiz, sus respuestas y la corrección.

---

### paso 4: test final de consolidación del día
al cerrar los bloques trabajados en esa sesión diaria:
1. diseñar un test integrador sobre **todo lo visto ese día** (y en la última sesión de un tema, conectar también con los bloques de días anteriores), combinando mayoritariamente **preguntas tipo test de selección con opciones** (respetando igualdad de extensión, distractores creíbles sin opciones absurdas, neutralidad tipográfica y rotación entre `a`–`d`) y alguna pregunta corta de razonamiento si aplica.
2. evaluar las respuestas del usuario, indicando qué quedó sólido y qué puntos débiles pasan al repaso de la próxima sesión.
3. registrar el test, resultado y puntos débiles en `## 4. test final de consolidación`.
4. actualizar `status: done` en el frontmatter yaml al terminar la sesión diaria.

---

### paso 5: propuesta de destilación a knowledge_base/
al cierre de cada sesión diaria:
1. identificar qué ideas trabajadas ese día merecen una nota atómica en `knowledge_base/concepts/` (1 idea por nota) o qué notas existentes deben actualizarse/enlazarse.
2. rellenar `## 5. destilación al grafo` en la nota de sesión con:
   - `### conceptos propuestos para knowledge_base/concepts/`: título declarativo, tesis de 1–2 líneas y enlaces relacionados sugeridos.
   - `### conceptos existentes actualizados`: notas previas a enriquecer o enlazar.
   - `### fuentes vinculadas`: notas de `knowledge_base/sources/` o `+/` (o documentos fuente) relacionados.
3. **confirmación previa obligatoria:** presentar la propuesta al usuario y **esperar su visto bueno explícito** antes de crear nuevas notas en `knowledge_base/concepts/` o editar notas existentes.
4. al aprobar, crear los conceptos con `extras/_templates/concept_note_template.md`, enlazando en `## source notes` tanto la sesión diaria (`[[YYYY-MM-DD - tema]]`) como la fuente original si existe.
