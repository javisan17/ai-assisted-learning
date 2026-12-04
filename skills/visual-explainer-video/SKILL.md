---
name: visual-explainer-video
description: >-
  Generates 3Blue1Brown / Manim-style animated explainer videos with real LaTeX
  equations and neural text-to-speech narration (edge-tts). Use whenever the user
  wants to understand a concept visually via an explainer video, mathematical or
  geometric animation, or Manim-style video—either inside a learning-session or
  standalone.
---

# visual-explainer-video — 3Blue1Brown-style animated explainer videos with TTS

## purpose and principles
This skill generates didactic MP4 videos (`1280×720`, 30 fps, H.264 + loudness-normalized AAC narration + per-scene chapters) that explain mathematical, geometric, statistical, or algorithmic intuitions from first principles by combining:
- **smooth RGBA animations** (deformable grids, glowing halos, translucent regions, vectors, level curves, step-by-step iterations, and smooth scene *crossfades*) with a dark *3Blue1Brown / Manim* aesthetic.
- **real LaTeX equations in `\displaystyle`** compiled in *Computer Modern* via `tinytex` (`pdflatex`) + `pypdfium2`, reusable both in the right-hand panel and **directly inside the left-hand plot**.
- **normalized neural TTS narration (`loudnorm`)** with a short lead-in silence (`0.35 s`) to avoid clipped audio playback in Obsidian, generated via `edge-tts` (recommended English voices: `en-US-AndrewNeural`, `en-US-AriaNeural`; any `edge-tts` language/voice is supported via the `voice` parameter).
- **local reusable engine** at `skills/visual-explainer-video/scripts/video_engine.py`, requiring neither `sudo` nor system C graphics libraries (`cairo`/`pango`).

**boundary with Excalidraw (`learning-session`):** use this skill when you need to see a **transformation, iteration, or mechanism in motion** accompanied by spoken narration; for static structure, block roadmaps, concept networks, 2x2 quadrants, or editable whiteboards, use the Excalidraw diagrams in `learning-session`.

*(If the environment also has `manim` Community Edition installed and working, `manim` may be used while preserving the same scene script, palette, audio quality, and mandatory visual QA.)*

---

## mandatory execution workflow (5 steps)

### step 1: design the visual script and spoken narration (5–8 scenes)
Before writing code, plan a concise script (~90–180 seconds total; ideally 15–25 s per scene to keep a crisp pace) built from first principles:
1. **open with a problem or paradox:** visually show why naive intuition or the classic method fails (e.g., Euclidean circles failing under correlated variables, local minima, *overfitting*, etc.).
2. **step-by-step geometric mechanism:** break the formula down into simple, visible motions (rotate, stretch, project, iterate, update weights) with one clear animated transition per scene.
3. **integrating close:** map the intuition back to the original space, connect it to the broader topic, and close with 2–3 practical rules or caveats.

Writing rules for audio and screen:
- **fact-check before scripting:** verify every equation, sign, geometric claim, and numerical example before writing narration or rendering frames so zero hallucinations enter the video.
- **natural spoken phrasing for `edge-tts`:** spell out decimals, signs, and Greek symbols the way they should be spoken (*"zero point nine five"*, *"sigma inverse"*, *"two point zero three"*, *"epsilon"*), avoiding raw acronyms or literal code/LaTeX syntax inside `narration`.
- **zero visual clutter:** the right panel shows only the scene heading, 1–2 crisp LaTeX equations, and 3–5 concise bullets or live metric readouts; all extended explanation goes in the spoken voiceover, never as dense on-screen paragraphs.
- **clean style:** keep filenames, titles, and embeds lowercase with zero emojis.

---

### step 2: build the script in `scratch/` using `video_engine.py`
Save the video-specific script inside the agent's temporary `scratch/` directory (never leave stray scripts, `.mp3`/`.wav` files, or `__pycache__` inside the vault) and include **`sys.dont_write_bytecode = True`** before importing `video_engine` (see the full working reference in `skills/visual-explainer-video/examples/mahalanobis_example.py`).

What `video_engine.py` (v2) provides out of the box:
- **2x-supersampled RGBA left canvas (`804×608` -> `1608×1216` `LANCZOS`) and `PlotCanvas`:** world→pixel coordinates (`to_px`), fixed or linearly deformable grids (`draw_grid`), ticked axes (`draw_axes`), glowing points (`draw_glow_point`), anti-overlap pill labels (`draw_pill_label`), and direct in-plot LaTeX sprite placement (`draw_latex`, passing `tex` as the optional 8th parameter of `draw_plot_fn`).
- **structured right panel (`PanelBuilder`):** heading with divider (`heading`), equation cards (`latex_box`), auto-wrapped progressive bullets (`bullet` + `sub_progress`), intuition/warning callouts (`callout`), live metric readouts (`metric_box`), and **automatic overflow detection** if content exceeds the bottom edge.
- **hash-based cache in `work_dir/cache/`:** automatically reuses `edge-tts` audio clips and `pdflatex` sprites (compiled in `\displaystyle` by default) across QA iterations whenever the text or formula has not changed.
- **transitions, audio, and compact encoding:** smooth scene *crossfades* (`0.30 s`), intro fade-in with lead-in silence (`0.35 s`), EBU R128 `loudnorm` normalization (`-16 LUFS`), **per-scene MP4 chapters**, multithreaded rendering with precached chrome, and compact export (`libx264 -crf 20 -tune animation`, `yuv420p`, `aac 112k`, `-movflags +faststart`).

---

### step 3: fast visual QA before full render (`qa_only=True`)
**never render the full MP4 blind.** Always run the script with **`qa_only=True`** first (takes ~3–5 seconds without encoding thousands of frames):
1. automatically generates 3 keyframes per scene (`20%`, `58%`, `92%`) in `work_dir/qa_frames/` and a **contact sheet** `qa_contact_sheet.png`, printing any `[QA WARN]` overflow warnings from `PanelBuilder`.
2. **mandatory inspection with `read_file`:** open `qa_contact_sheet.png` and any critical individual frames to verify:
   - zero overlaps between labels, axes, curves, or LaTeX equations (both at the start and end of every scene).
   - zero clipped text or overflow in the right panel.
   - accurate spelling, crisp `\displaystyle` equations, and strong contrast over `#0b0e14` / `#111621`.
3. if any visual defect is present, adjust coordinates or sizing and re-run `qa_only=True` until every frame is clean.

---

### step 4: final render and technical verification
Only after visual QA passes:
1. run the full render (`qa_only=False`; run asynchronously with `NotificationTimeoutSeconds` if the video exceeds ~90 s). LaTeX sprites compiled in step 3 are automatically reused from cache.
2. **stream and chapter verification:** run `ffmpeg -i <file.mp4>` to verify both streams exist (`h264 yuv420p 1280x720 30fps` + `aac 48000 Hz stereo`), scene chapters are embedded, file size is reasonable, and duration matches expectations.

---

### step 5: save and integrate into the Obsidian vault
- **output path:** save the final file in the vault's videos/attachments folder (e.g., `attachments/videos/YYYY-MM-DD - <lowercase topic>.mp4`, or the user's preferred folder).
- **embedding in Obsidian:**
  - if the video accompanies an active learning session note, embed it in the exact subsection where the concept is explained using native syntax:
    `![[YYYY-MM-DD - <lowercase topic>.mp4]]`
  - if embedding in any other existing note in the vault, do so only after explicit user confirmation.
- **final check:** confirm the edited note keeps lowercase headings, zero emojis, and no leftover temporary files or `__pycache__` inside the vault.

---

## expected local dependencies
- Python 3.10+ with `edge-tts`, `imageio-ffmpeg`, `pillow`, and `pypdfium2`.
- `pdflatex` (`tinytex` in `~/.local/bin/pdflatex` or in `PATH`).
- TTF fonts (`Segoe UI` / `Consolas` on Windows/WSL with automatic fallback to `DejaVu Sans` / `DejaVu Sans Mono` in `/usr/share/fonts/`).
