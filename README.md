# AI Learning — Reproducible Self-Directed Study System

A repository of **AI agent skills, visual engines, and pedagogical protocols** designed to turn an AI agent into a strict, rigorous, self-directed tutor integrated with **Obsidian**.

The goal is to make deep, AI-assisted self-learning fully reproducible by combining:

- **Guided learning sessions in Obsidian** (complete session logs, initial diagnostics, cumulative spaced review, and distillation of atomic concepts into your knowledge graph).
- **High-precision visual learning materials**: editable **Excalidraw** whiteboards/slides and **animated explainer videos** in the style of *3Blue1Brown / Manim* with real LaTeX equations and neural text-to-speech narration.
- **Strict teaching standards and anti-hallucination protocol**: the AI behaves like a demanding instructor that cross-checks and verifies its claims before teaching them, visually QA-checks every diagram and video frame before delivery, and tests real understanding without shortcuts.

---

## Pedagogical & Anti-Hallucination Principles

This project is built on a simple premise: **learning with AI only works when the AI is strict with itself and with the learner**.

1. **Pre-teaching fact verification & cross-checking (anti-hallucination)**
   - Before teaching a concept block, drawing a concept map, or writing an equation, the agent cross-checks critical facts, definitions, theorems, signs, and mechanisms (via verification subagents or authoritative sources) to catch inconsistencies and prevent hallucinations.
   - Uncertain claims are verified before entering the explanation or the Obsidian note.
2. **First-principles teaching**
   - Explanations prioritize *why* a concept exists, what problem breaks without it, and its geometric or causal intuition rather than memorizing documentation or API syntax.
3. **Rigorous, cue-free assessment**
   - **Initial diagnostic** (Day 1) to map what you already master and skip redundant explanations.
   - **Cumulative review** (Day 2+) blending concepts from all prior sessions on the topic and targeting recorded weak spots.
   - **Intermediate quizzes and final tests** following strict anti-cue rules: equal option length and technical density, plausible distractors rooted in real misconceptions, uniform formatting/tone, and genuine rotation of correct answer letters.
4. **Mandatory visual QA before delivery**
   - No Excalidraw diagram or video is ever delivered "blind": every asset is programmatically validated and visually inspected via PNG previews (multi-point keyframes and contact sheets) to guarantee zero overlaps, crisp legibility, accurate math notation, and clean contrast.
5. **Complete session logs & durable knowledge**
   - Each daily session is recorded in full in Obsidian (no telegraphic summaries), and at the end of the session the agent proposes atomic concept notes to distill consolidated ideas into your knowledge base.

---

## Repository Structure

```text
.
├── README.md
├── .gitignore
└── skills/
    ├── learning-session/                  # Socratic tutor in Obsidian + Excalidraw
    │   ├── SKILL.md
    │   ├── references/
    │   │   └── excalidraw-schema.md       # Visual patterns & mandatory QA guide
    │   └── scripts/
    │       └── excalidraw_builder.py      # .excalidraw.md generator & validator
    └── visual-explainer-video/            # 3Blue1Brown-style animated explainer videos
        ├── SKILL.md
        ├── scripts/
        │   └── video_engine.py            # RGBA + LaTeX + edge-tts + MP4 render engine
        └── examples/
            └── mahalanobis_example.py     # End-to-end runnable example (QA + render)
```

---

## Included Skills

### 1. `learning-session`
Path: [`skills/learning-session/SKILL.md`](skills/learning-session/SKILL.md)

Conducts interactive learning sessions in Obsidian through a structured 6-step workflow:

1. **Prior graph & session lookup**: reads related notes and previous sessions on the same topic.
2. **Initial diagnostic** (Day 1) or **cumulative review quiz** (Day 2+).
3. **Verified learning plan & Excalidraw roadmap**: factual verification first, then a block roadmap generated with `excalidraw_builder.py` and visually inspected.
4. **First-principles block-by-block teaching**: intuitive explanations, inline Excalidraw whiteboard slides/diagrams, and mini-quizzes after each block.
5. **Final consolidation test** at the close of each daily session.
6. **Knowledge graph distillation proposal** for atomic notes in `knowledge_base/concepts/` (always requiring explicit user confirmation).

### 2. `visual-explainer-video`
Path: [`skills/visual-explainer-video/SKILL.md`](skills/visual-explainer-video/SKILL.md)

Generates didactic MP4 videos (`1280×720`, 30 fps, H.264 + normalized AAC narration + per-scene MP4 chapters) to explain transformations, iterations, or geometric and algorithmic intuitions in motion:

- **Dark 3Blue1Brown / Manim aesthetic** on a 2x-supersampled RGBA canvas (`PlotCanvas` + `PanelBuilder` with automatic overflow detection).
- **Real LaTeX equations** in `\displaystyle` compiled via `pdflatex` (TinyTeX) + `pypdfium2`, usable both in the side panel and directly inside the plot.
- **Neural TTS narration** via `edge-tts` (default `en-US-AndrewNeural`, easily configurable to any `edge-tts` voice such as `en-US-AriaNeural` or `es-ES-AlvaroNeural`), EBU R128 `loudnorm` audio normalization, and hash-based caching for fast iteration.
- **Fast `--qa-only` mode** that renders 3 keyframes per scene (`20%`, `58%`, `92%`) and a contact sheet (`qa_contact_sheet.png`) in seconds for visual inspection before encoding the full video.

### When to Use Excalidraw vs. Animated Video

| Pedagogical Need | Recommended Tool |
| --- | --- |
| Block roadmaps, concept networks, before/after comparisons, 2×2 trade-off matrices, decision trees, editable whiteboards | **Excalidraw** (`learning-session`) |
| Geometric transformations, grid warping, iterative convergence, step-by-step algorithms with spoken narration | **Animated MP4 Video** (`visual-explainer-video`) |

---

## Requirements & Setup

### 1. Python Dependencies

Requires **Python 3.10+** and the following packages:

```bash
pip install edge-tts imageio-ffmpeg pillow pypdfium2
```

### 2. LaTeX Compiler (for equations in `visual-explainer-video`)

Install `pdflatex` via [TinyTeX](https://yihui.org/tinytex/) (lightweight, no `sudo` required) or TeX Live, making sure `pdflatex` is available in your `PATH` or at `~/.local/bin/pdflatex`.

> Font rendering uses `Segoe UI` / `Consolas` when available (e.g., Windows/WSL) with automatic fallback to `DejaVu Sans` / `DejaVu Sans Mono` on Linux.

### 3. Install the Skills in Your AI Agent

Copy (or symlink) the folders inside `skills/` into your AI agent's or Obsidian vault's skills directory:

```bash
cp -r skills/learning-session skills/visual-explainer-video /path/to/your/skills/
```

### 4. Recommended Obsidian Vault Structure

The skills follow this Obsidian folder convention out of the box (you can customize the paths in each `SKILL.md` to match your own vault):

```text
your-vault/
├── time/learning_sessions/          # Daily notes: YYYY-MM-DD - <topic>.md
├── knowledge_base/concepts/         # Atomic concept notes distilled after each session
├── knowledge_base/sources/          # Linked reference sources
└── extras/
    ├── _templates/                  # Session and concept note templates
    └── _archieves/
        ├── excalidraw/              # .excalidraw.md whiteboards and maps
        └── videos/                  # MP4 explainer videos embedded in sessions
```

---

## Quick Start

### Test the Video Engine (Included Example)

First run the fast visual QA mode (`--qa-only`) to generate keyframes and the contact sheet without encoding the full video:

```bash
python3 skills/visual-explainer-video/examples/mahalanobis_example.py --qa-only
```

Once you have inspected `qa_contact_sheet.png` and confirmed there are no overlaps or clipped labels, render the full MP4:

```bash
python3 skills/visual-explainer-video/examples/mahalanobis_example.py
```

### Start a Learning Session with Your Agent

With both skills loaded in your AI agent, prompt:

> *"Let's start a `learning-session` on [topic]. Run a thorough initial diagnostic first, strictly fact-check every concept before explaining it, and generate Excalidraw diagrams or animated explainer videos whenever visual intuition helps."*

---

## License

TBD (e.g., MIT).
