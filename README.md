# AI Learning

A reproducible self-directed learning setup built around AI agent skills, **Obsidian** session notes, **Excalidraw** visual diagrams, and *3Blue1Brown / Manim*-style animated explainer videos. The agent acts as a strict first-principles tutor that cross-checks facts to prevent hallucinations, visually QAs every diagram and video before delivery, and tests real understanding with cue-free quizzes.

## Included Skills

- **[`learning-session`](skills/learning-session/SKILL.md)** — Conducts interactive learning sessions in Obsidian with an initial diagnostic (or cumulative review on Day 2+), factual verification before teaching, Excalidraw roadmaps and inline slides (`excalidraw_builder.py`), intermediate anti-cue quizzes, and a final consolidation test.
- **[`visual-explainer-video`](skills/visual-explainer-video/SKILL.md)** — Generates 720p animated MP4 explainer videos (`video_engine.py`) with real LaTeX equations (`pdflatex` + `pypdfium2`), neural TTS narration (`edge-tts`), per-scene chapters, and a fast `--qa-only` visual contact sheet check before full rendering.

## Requirements

- **Python 3.10+** with:
  ```bash
  pip install edge-tts imageio-ffmpeg pillow pypdfium2
  ```
- **LaTeX (`pdflatex`)**: [TinyTeX](https://yihui.org/tinytex/) or TeX Live available in `PATH` or `~/.local/bin/pdflatex`.
- **Obsidian** (with the [Excalidraw](https://github.com/zsviczian/obsidian-excalidraw-plugin) plugin for editable diagrams).
- Copy `skills/learning-session` and `skills/visual-explainer-video` into your AI agent's skills directory.

## Start a Learning Session with Your Agent

With both skills loaded in your AI agent, prompt:

> *"Let's start a `learning-session` on [topic]. Run a thorough initial diagnostic first, strictly fact-check every concept before explaining it, and generate Excalidraw diagrams or animated explainer videos whenever visual intuition helps."*

## License

This project is licensed under the [MIT License](LICENSE).