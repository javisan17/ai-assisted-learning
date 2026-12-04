# visual guide and schema for Obsidian Excalidraw diagrams

The `obsidian-excalidraw-plugin` stores drawings in your vault's configured Excalidraw folder (e.g., `attachments/excalidraw/` or `Excalidraw/`) with the `.excalidraw.md` extension.

**golden rule (no "plain text inside boxes"):** if a diagram can be replaced by a Markdown bullet list without losing comprehension, it is poorly designed. Excalidraw drawings exist to reveal **spatial, causal, comparative, or geometric relationships** that prose cannot show at a glance. Full explanations always live in the session Markdown; Excalidraw is the visual whiteboard.

---

## 1. three drawing types and where they belong

Each drawing is saved as an **individual `.excalidraw.md` file** in the vault's Excalidraw folder and embedded with `![[<name>.excalidraw|100%]]`:

1. **block roadmap / study map** *(mandatory on Day 1; linked on Day 2+)*
   - **file:** `excalidraw - YYYY-MM-DD - <topic> - map.excalidraw.md`
   - **note location:** `## 2. topic map (excalidraw)`
   - **purpose:** show the block breakdown of the topic with clean visual hierarchy and dependency arrows between blocks (not text-stuffed rectangles).
2. **relational or comparative concept map** *(whenever the tutor sees value or the user asks)*
   - **file:** `excalidraw - YYYY-MM-DD - <concept>.excalidraw.md`
   - **note location:** embedded **inline in the exact subsection of `## 3. guided walkthrough`** (not stacked up in `## 2.`).
   - **purpose:** show how ideas connect, why one method emerges to fix another, decision trees, or 2-axis *trade-offs*.
3. **explanatory visual slide (1 concept = 1 whiteboard)** *(whenever the tutor sees value or the user asks)*
   - **file:** `excalidraw - YYYY-MM-DD - <concept>.excalidraw.md`
   - **note location:** embedded **inline in the exact subsection of `## 3. guided walkthrough`** where that mechanism is explained.
   - **purpose:** convey a specific intuition or mechanism at a glance (point clouds, decision boundaries, curves, before/after panels, dendrograms, architectures, or state transitions) as an editable whiteboard slide.

---

## 2. catalog of 6 visual patterns

Before drawing, pick the pattern that best matches the nature of the concept:

1. **block roadmap (general map):** foundational layer on top/left, parallel branches inside a translucent region (`zone`), and convergence at the end, connected by short labeled arrows showing what feeds into what.
2. **before vs. after / problem vs. solution:** two or three clean panels (`panel`) side by side contrasting the same scenario under the naive approach (which fails) versus the sound mechanism (which solves it).
3. **causal network / concept map:** translucent semantic regions (`zone` with `fill_style="hachure"`, `opacity=24-32`), concise nodes (title + 2–4 word subtitle), and arrows labeled with **real verbs or relationships** (*"solves"*, *"assumes"*, *"limiting case (σ → 0)"*, *"fails when"*).
4. **spectrum or 2x2 trade-off quadrant:** `axes(..., quadrant=True, poles={...})` placing concepts along two opposing axes (e.g., *hard ↔ soft*, *bias ↔ variance*, *latency ↔ throughput*).
5. **geometric / mathematical scene:** `axes()`, `point()` / `point_cloud()`, `ellipse_contour()` (rotated ellipses for covariances or Venn regions), and `polyline()` (boundaries, curves, trees, dashed cut lines).
6. **mechanical flow / decision tree:** real data-flow steps or explicit branches using `shape="diamond"` (`condition holds?` → `yes` / `no` branches).

---

## 3. density, aesthetic, and style rules

- **strict text budget:**
  - inside a node: short title (2–5 words) + optional subtitle (2–5 words). Maximum ~14–16 words and 2–3 lines per node.
  - never put paragraphs, numbered lists, or 5 bullets inside a rectangle.
  - use floating text (`note`) for whiteboard annotations and `badge` for concise 1-line takeaways.
- **clean light-canvas aesthetic:**
  - light background `#ffffff` (`theme: light`), `fontFamily: 5` (Excalifont) for titles/nodes and `fontFamily: 6` (sans) for subtitles and arrow labels.
  - clean Open Color palette: `ink` (`#1e1e1e`), `blue` (`#1971c2`), `green` (`#2f9e44`), `red` (`#e03131`), `orange` (`#e8590c`), `violet` (`#6741d9`), `teal` (`#0c8599`), `yellow` (`#d97706`), `muted` (`#868e96`).
  - soft fills (`soft`) or translucent hatching (`hachure` with `opacity: 24-35`) instead of heavy opaque boxes.
- **spelling and notation:** use clean Unicode mathematical symbols (`σ`, `ε`, `Δ`, `μ`, `→`, `↔`, `≤`, `≥`, `×`, `·`). **zero emojis or graphic icons** in any element.
- **breathing room for labeled arrows:** leave at least 90–130 px of open space between nodes connected by labeled arrows so the label never collides with box borders or zone titles.

---

## 4. generation via `scripts/excalidraw_builder.py` (mandatory workflow)

**do not hand-write Excalidraw JSON.** Always generate each diagram from a temporary script in `scratch/` that imports `skills/learning-session/scripts/excalidraw_builder.py` (never leave temporary scripts or PNGs inside the vault).

### core `Canvas` primitives
- `c.title(text, x, y, subtitle=..., underline_w=..., accent="blue")`: box-free whiteboard header.
- `c.note(text, x, y, color=..., font_size=15, align="left")`: free floating text.
- `c.badge(text, cx, cy, color="red")`: compact pill tag for takeaways or milestones.
- `c.zone(x, y, w, h, label=..., color="blue", fill_style="hachure", opacity=26, label_pos="top-left")`: translucent semantic region (`label_pos`: `top-left`, `top-center`, `top-right`, `bottom-left`, `bottom-right`).
- `c.panel(x, y, w, h, title=..., subtitle=..., color="blue")`: clean panel for side-by-side comparisons.
- `c.node(text, cx, cy, subtitle=..., shape="rectangle"|"ellipse"|"diamond", color="blue", fill="soft"|"transparent"|"hachure", w=..., h=...)`: auto-sized node returning a connectable `ElementRef`.
- `c.arrow(src, dst, label=..., color=..., dashed=False, bidirectional=False, curve=0.0, src_side="auto", dst_side="auto")`: straight or curved arrow with automatic edge anchoring and bound centered label (`containerId`).
- `c.polyline(points, color=..., dashed=False, curved=False, closed=False, fill="none")`: boundaries, curves, tree/dendrogram branches, cut lines.
- `c.axes(x, y, w, h, xlabel=..., ylabel=..., quadrant=False, poles={...})`: L-shaped Cartesian axes or 2x2 quadrant.
- `c.point(cx, cy, r=6, color="blue", hollow=False, label=...)`: data point or centroid.
- `c.point_cloud(points, color="blue", halo=True, label=...)`: point cloud + translucent elliptical halo.
- `c.ellipse_contour(cx, cy, rx, ry, angle_deg=0, color="blue", dashed=True, opacity=32)`: rotated ellipse (covariances, sets, regions).

### minimal usage example from `scratch/`
```python
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # avoid creating __pycache__ inside the vault
sys.path.insert(0, "/path/to/skills/learning-session/scripts")
from excalidraw_builder import Canvas

c = Canvas()
c.title("quick intuition", subtitle="problem -> mechanism", underline_w=820)
c.zone(40, 110, 780, 220, label="conceptual region", color="blue", opacity=24)
a = c.node("naive approach", 210, 220, subtitle="fails under noise", color="red")
b = c.node("robust approach", 610, 220, subtitle="controls outliers", color="green")
c.arrow(a, b, label="change the metric", color="ink")

print("warnings:", c.validate())
c.render_preview("/path/to/scratch/qa_preview.png")
# after approving visual QA with read_file:
c.save("/path/to/your-vault/attachments/excalidraw/excalidraw - YYYY-MM-DD - example.excalidraw.md")
```

---

## 5. mandatory visual QA protocol

Before saving or delivering any `.excalidraw.md` file to the user, **always** run these 3 steps:
1. **automated validation (`c.validate()`):** resolve any warnings about text-heavy nodes, node overlaps, arrows too short for their label, broken bindings, or emojis.
2. **real visual inspection (`read_file`):** render the PNG in `scratch/` with `c.render_preview(...)` and **open it with `read_file`** to verify with your own eyes:
   - zero arrows crossing over zone labels or titles.
   - zero clipped text or labels squeezed against borders.
   - clean visual balance and immediate 3-second readability.
3. **iterate if needed and save:** if any visual defect appears, adjust coordinates/spacing, re-render, and re-inspect; only once the PNG is clean, save the final `.excalidraw.md` in the vault's Excalidraw folder and embed it in the session note.

---

## 6. technical reference for the generated v2 format

`excalidraw_builder.py` automatically outputs the native `excalidraw-plugin: parsed` format compatible with Obsidian Excalidraw 2.x (Obsidian opens it editable immediately and compresses it if edited later):
- YAML frontmatter with `excalidraw-plugin: parsed` and `tags: [excalidraw]`.
- `## Text Elements` section synchronized with each text element via `^<id>`.
- `## Drawing` block wrapped in `%% ... %%` comments containing plain v2 JSON (`version: 2`, `appState.theme: "light"`, `viewBackgroundColor: "#ffffff"`, `fontFamily: 5`, bidirectional `boundElements` and `containerId`, and `startBinding`/`endBinding` on arrows).
- **expected local dependencies:** Python 3 with `pillow` and local TTF fonts (`segoepr.ttf` / `segoeui.ttf` on Windows/WSL with automatic fallback to `DejaVuSans.ttf` on Linux).
