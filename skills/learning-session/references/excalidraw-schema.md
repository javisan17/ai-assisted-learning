# guía visual y esquema de diagramas excalidraw para obsidian

el plugin `obsidian-excalidraw-plugin` guarda los dibujos en `extras/_archieves/excalidraw/` con extensión `.excalidraw.md`.

**regla de oro (prohibido "puro texto entre cajitas"):** si un diagrama puede sustituirse por una lista con viñetas en markdown sin perder comprensión, está mal diseñado. los dibujos en excalidraw existen para revelar **relaciones espaciales, causales, comparativas o geométricas** que el texto corrido no deja ver de un vistazo. la explicación extensa vive siempre en el markdown de la sesión; el excalidraw es la pizarra visual.

---

## 1. tres tipos de dibujos y dónde van

cada dibujo se guarda como **archivo individual `.excalidraw.md`** en `extras/_archieves/excalidraw/` y se embebe con `![[<nombre>.excalidraw|100%]]`:

1. **mapa de bloques / hoja de ruta** *(obligatorio en día 1; enlazado en día 2+)*
   - **archivo:** `excalidraw - YYYY-MM-DD - <tema> - mapa.excalidraw.md`
   - **ubicación en la nota:** `## 2. mapa del tema (excalidraw)`
   - **propósito:** mantener la división por bloques del tema, pero con jerarquía visual limpia y flechas de dependencia entre bloques (no bloques llenos de texto).
2. **mapa relacional o comparativo de conceptos** *(cuando el tutor vea valor o el usuario lo pida)*
   - **archivo:** `excalidraw - YYYY-MM-DD - <concepto>.excalidraw.md`
   - **ubicación en la nota:** incrustado **justo en el subapartado correspondiente de `## 3. desarrollo guiado`** (no apilado arriba en `## 2.`).
   - **propósito:** mostrar cómo se conectan ideas, por qué nace un método frente a otro, árboles de decisión o *trade-offs* en 2 ejes.
3. **slide visual explicativa (1 concepto = 1 pizarra)** *(cuando el tutor vea valor o el usuario lo pida)*
   - **archivo:** `excalidraw - YYYY-MM-DD - <concepto>.excalidraw.md`
   - **ubicación en la nota:** incrustado **justo en el subapartado exacto de `## 3. desarrollo guiado`** donde se explica ese mecanismo.
   - **propósito:** explicar una intuición o mecanismo concreto de un vistazo (nubes de puntos, fronteras, curvas, paneles antes/después, dendrogramas, arquitecturas o estados) como una diapositiva de pizarra editable.

---

## 2. catálogo de 6 patrones visuales

antes de dibujar, elegir el patrón que mejor encaja con la naturaleza del concepto:

1. **ruta por bloques (mapa general):** base transversal arriba/izquierda, ramas paralelas en una zona translúcida (`zone`) y convergencia al cierre, con flechas etiquetadas cortas indicando qué alimenta a qué.
2. **antes vs después / problema vs solución:** dos o tres paneles limpios (`panel`) lado a lado mostrando el mismo escenario bajo el enfoque ingenuo (que falla) frente al mecanismo correcto (que lo resuelve).
3. **red causal / mapa conceptual:** zonas semánticas translúcidas (`zone` con `fill_style="hachure"`, `opacity=24-32`), nodos breves (título + subtítulo de 2-4 palabras) y flechas etiquetadas con **verbos o relaciones reales** (*"resuelve"*, *"asume"*, *"caso límite (σ → 0)"*, *"falla cuando"*).
4. **espectro o cuadrante 2x2 de trade-offs:** `axes(..., quadrant=True, poles={...})` posicionando conceptos según dos ejes opuestos (ej. *duro ↔ blando*, *sesgo ↔ varianza*, *latencia ↔ throughput*).
5. **escena geométrica / matemática:** `axes()`, `point()` / `point_cloud()`, `ellipse_contour()` (elipses rotadas para covarianzas o conjuntos de venn) y `polyline()` (fronteras, curvas, árboles, líneas de corte discontinuas).
6. **flujo mecánico / árbol de decisión:** pasos con flujo real de datos o bifurcaciones explícitas con `shape="diamond"` (`¿cumple condición?` → ramas `sí` / `no`).

---

## 3. reglas de densidad, estética y estilo

- **presupuesto de texto estricto:**
  - dentro de un nodo: título breve (2-5 palabras) + subtítulo opcional (2-5 palabras). máximo ~14-16 palabras y 2-3 líneas por nodo.
  - prohibido meter párrafos, listas numeradas o 5 viñetas dentro de un rectángulo.
  - usar texto flotante (`note`) para anotaciones de pizarra y `badge` para conclusiones cortas de 1 línea.
- **estética nativa de la bóveda:**
  - fondo claro `#ffffff` (`theme: light`), tipografía `fontFamily: 5` (excalifont) para títulos/nodos y `fontFamily: 6` (sans) para subtítulos y etiquetas de flecha.
  - paleta limpia open color: `ink` (`#1e1e1e`), `blue` (`#1971c2`), `green` (`#2f9e44`), `red` (`#e03131`), `orange` (`#e8590c`), `violet` (`#6741d9`), `teal` (`#0c8599`), `yellow` (`#d97706`), `muted` (`#868e96`).
  - rellenos suaves (`soft`) o rayados translúcidos (`hachure` con `opacity: 24-35`) en lugar de cajas opacas saturadas.
- **ortografía y notación:** usar tildes correctas en español y símbolos unicode matemáticos limpios (`σ`, `ε`, `Δ`, `μ`, `→`, `↔`, `≤`, `≥`, `×`, `·`). **cero emojis ni iconos gráficos** en ningún elemento.
- **corredores de aire para flechas etiquetadas:** dejar al menos 90-130 px libres entre nodos unidos por flechas con texto para que la etiqueta respire sin chocar con los bordes ni con títulos de zonas.

---

## 4. generación mediante `scripts/excalidraw_builder.py` (flujo obligatorio)

**no escribir json de excalidraw a mano.** generar siempre cada diagrama con un script temporal en `scratch/` que importe `_agents/skills/learning-session/scripts/excalidraw_builder.py` (nunca dejar scripts ni pngs temporales dentro de la bóveda).

### primitivas principales de `Canvas`
- `c.title(text, x, y, subtitle=..., underline_w=..., accent="blue")`: cabecera de pizarra sin cajas.
- `c.note(text, x, y, color=..., font_size=15, align="left")`: texto flotante libre.
- `c.badge(text, cx, cy, color="red")`: etiqueta compacta tipo píldora para conclusiones o hitos.
- `c.zone(x, y, w, h, label=..., color="blue", fill_style="hachure", opacity=26, label_pos="top-left")`: región semántica translúcida (`label_pos`: `top-left`, `top-center`, `top-right`, `bottom-left`, `bottom-right`).
- `c.panel(x, y, w, h, title=..., subtitle=..., color="blue")`: panel limpio para comparativas lado a lado.
- `c.node(text, cx, cy, subtitle=..., shape="rectangle"|"ellipse"|"diamond", color="blue", fill="soft"|"transparent"|"hachure", w=..., h=...)`: nodo auto-dimensionado que devuelve un `ElementRef` conectable.
- `c.arrow(src, dst, label=..., color=..., dashed=False, bidirectional=False, curve=0.0, src_side="auto", dst_side="auto")`: flecha recta o curva con anclaje automático al borde y etiqueta centrada vinculada (`containerId`).
- `c.polyline(points, color=..., dashed=False, curved=False, closed=False, fill="none")`: fronteras, curvas, ramas de árbol/dendrograma, líneas de corte.
- `c.axes(x, y, w, h, xlabel=..., ylabel=..., quadrant=False, poles={...})`: ejes cartesianos en l o cuadrante 2x2.
- `c.point(cx, cy, r=6, color="blue", hollow=False, label=...)`: punto de datos o centroide.
- `c.point_cloud(points, color="blue", halo=True, label=...)`: nube de puntos + halo elíptico translúcido.
- `c.ellipse_contour(cx, cy, rx, ry, angle_deg=0, color="blue", dashed=True, opacity=32)`: elipse rotada (covarianzas, conjuntos, regiones).

### ejemplo mínimo de uso desde `scratch/`
```python
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # evita crear __pycache__ dentro de la bóveda
sys.path.insert(0, "/ruta/a/skills/learning-session/scripts")
from excalidraw_builder import Canvas

c = Canvas()
c.title("intuición rápida", subtitle="problema -> mecanismo", underline_w=820)
c.zone(40, 110, 780, 220, label="región conceptual", color="blue", opacity=24)
a = c.node("enfoque ingenuo", 210, 220, subtitle="falla con ruido", color="red")
b = c.node("enfoque robusto", 610, 220, subtitle="controla outliers", color="green")
c.arrow(a, b, label="cambia la métrica", color="ink")

print("warnings:", c.validate())
c.render_preview("/ruta/a/scratch/qa_preview.png")
# tras aprobar el qa visual con read_file:
c.save("/ruta/a/tu-boveda/extras/_archieves/excalidraw/excalidraw - YYYY-MM-DD - ejemplo.excalidraw.md")
```

---

## 5. protocolo de qa visual obligatorio

antes de guardar o entregar cualquier `.excalidraw.md` al usuario, ejecutar **siempre** estos 3 pasos:
1. **validación automática (`c.validate()`):** resolver cualquier aviso de nodos saturados de texto, solapamientos entre nodos, flechas demasiado cortas para su etiqueta, enlaces rotos o emojis.
2. **inspección visual real (`read_file`):** renderizar el png en `scratch/` con `c.render_preview(...)` y **abrirlo con `read_file`** para comprobar con los ojos:
   - cero cruces de flechas sobre etiquetas de zona o títulos.
   - cero textos recortados o apretados contra bordes.
   - equilibrio visual claro y lectura inmediata en 3 segundos.
3. **iterar si hace falta y guardar:** si hay cualquier defecto visual, corregir coordenadas/espaciado, volver a renderizar e inspeccionar; solo cuando el png quede limpio, guardar el `.excalidraw.md` definitivo en `extras/_archieves/excalidraw/` y embeberlo en la nota de sesión.

---

## 6. referencia técnica del formato v2 generado

`excalidraw_builder.py` emite automáticamente el formato nativo `excalidraw-plugin: parsed` compatible con obsidian excalidraw 2.x (obsidian lo abre editable al instante y lo comprime si el usuario lo edita después):
- frontmatter con `excalidraw-plugin: parsed` y `tags: [excalidraw]`.
- sección `## Text Elements` sincronizada con cada elemento de texto mediante `^<id>`.
- bloque `## Drawing` envuelto en comentarios `%% ... %%` con json plano v2 (`version: 2`, `appState.theme: "light"`, `viewBackgroundColor: "#ffffff"`, `fontFamily: 5`, `boundElements` y `containerId` bidireccionales, `startBinding`/`endBinding` en flechas).
- **dependencias locales esperadas:** python 3 con `pillow` y fuentes ttf locales (`segoepr.ttf` / `segoeui.ttf` en `/mnt/c/Windows/Fonts/` con fallback a `DejaVuSans.ttf`).
