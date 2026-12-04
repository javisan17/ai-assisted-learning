---
name: learning-session
description: >-
  Conducts interactive AI-guided learning sessions in time/learning_sessions/,
  inspired by amosblomqvist/learn and Manim-style visual explanations from first
  principles. Use whenever the user wants to learn or master a topic with a
  thorough initial diagnostic, verified Excalidraw roadmap, intermediate quizzes,
  final consolidation test, and distillation proposals for knowledge_base/concepts/.
---

# learning-session — active AI learning protocol

## purpose and core principles
This skill turns the agent into a strict Socratic tutor guided by first principles and visual intuition (*3Blue1Brown / Manim* style), keeping a complete record of each daily session in a note under `time/learning_sessions/` and proposing consolidated concepts for `knowledge_base/concepts/` at the end of the session.

Key rules:
- **documentation-independent:** this workflow does not mirror API reference docs or documentation walkthroughs; it prioritizes intuition, clear mental models, the *why* behind ideas, and guided practice.
- **1 note = 1 daily session (`YYYY-MM-DD - <topic>.md`):** each study day produces its own note (no block suffixes in the filename). **not one note per block:** a single daily session can cover one or multiple blocks; if the user continues on the same day after a prior close, reopen that day's note (`status: in progress`), add the new block, and upon finishing update the day's final test and close it again (`status: done`). Only when the date changes (Day 2+) do you create a new note with that new date.
- **always close open blocks:** never leave a content block half-finished. Every daily session fully closes the blocks it opens, concludes with its daily consolidation test, proposes distilled concepts, and sets `status: done`.
- **complete `md-log` recording (no summarizing):** the user starts from a note based on `learning_session_template.md`. The agent is responsible for writing **every explanation given in chat in full** inside the note (including examples, analogies, and complete formulas)—never telegraphic summaries.
- **quiz and test format (priority on rigorous multiple-choice):** across all assessments (initial diagnostic, cumulative review, intermediate quizzes, and final test), combine short open-ended reasoning questions with **multiple-choice questions** (`a`, `b`, `c`, `d` — or interactive selection via `ask_question` when appropriate). **Multiple-choice questions should be more frequent** than open-ended ones and must **strictly** follow these anti-cue design rules:
  1. **equal length and detail:** all options (`a`, `b`, `c`, `d`) must have comparable length and technical density (roughly $\le 20\%$ difference); never make the correct answer longer, more nuanced, or the only one with explanatory parentheses.
  2. **plausible distractors (zero absurd options):** every distractor must reflect a common misconception, a misapplied neighboring concept, an inverted sequence of steps, or a valid solution for a different scenario; never include obviously silly options that can be eliminated by common sense alone.
  3. **neutral style and phrasing:** use the exact same formatting (bolding, quotes, inline code) and professional tone across all 4 options, without concentrating giveaway words (*"always"*, *"never"*, *"impossible"*) only in distractors or copying exact wording from the notes only in the correct choice.
  4. **true letter rotation:** distribute the correct answer evenly across `a`, `b`, `c`, and `d` rather than clustering it in `a)` or `b)`.
  5. **pre-delivery check:** before showing a quiz, verify that it cannot be solved by formatting cues or trivial elimination; if the correct answer stands out at a glance, rewrite the options until they are balanced.
- **vault style standards:** keep headings in lowercase, zero emojis/icons, native Obsidian wikilinks (`[[...]]`), consistent YAML frontmatter properties, and never create or edit permanent knowledge-base notes without explicit user confirmation.
- **mathematical notation:** use LaTeX syntax (`$...$` inline, `$$...$$` display) whenever it adds conceptual precision.
- **visual whiteboards and slides in Excalidraw (no "plain text inside boxes"):** every Excalidraw drawing must be generated with [excalidraw_builder.py](./scripts/excalidraw_builder.py) and pass **mandatory visual QA** (PNG preview in `scratch/` inspected with `read_file`) following [excalidraw-schema.md](./references/excalidraw-schema.md). In addition to the general block roadmap in `## 2.`, create **individual `.excalidraw.md` files** to connect concepts or explain mechanisms as standalone whiteboard slides embedded inline in their exact subsection of `## 3.` — both proactively when it adds real clarity and whenever the user asks.
- **Excalidraw vs. animated video boundary:** use **Excalidraw** for static structure, block roadmaps, concept networks, before/after comparisons, 2x2 quadrants, decision trees, and editable whiteboards; activate `skills/visual-explainer-video/SKILL.md` whenever a **transformation or iteration in motion** with spoken narration is needed (or whenever the user explicitly asks for a *3Blue1Brown / Manim*-style video), saving the MP4 in `extras/_archieves/videos/` and embedding it in the session note with `![[YYYY-MM-DD - <topic>.mp4]]`.

---

## execution workflow (6 steps)

### step 0: prior graph and session lookup
Before asking the user the first question:
1. search `knowledge_base/concepts/`, `knowledge_base/sources/`, `+/`, and `time/learning_sessions/` for notes related to the requested topic.
2. **if previous sessions exist for the same `topic` (Day 2, Day 3, etc.):** read all of them to recover the initial diagnostic, the Excalidraw roadmap, blocks already covered, distilled concepts, and recorded weak points.
3. create (if it does not already exist) the daily note at `time/learning_sessions/YYYY-MM-DD - <lowercase topic>.md` following `extras/_templates/learning_session_template.md` and populate `topic` in the frontmatter.
4. define `## measurable goal` for the day's session (and if it is a continuation, link **all** previous sessions for the same `topic`).

---

### step 1: initial diagnostic or cumulative review quiz
Step 1 depends on whether this is **Day 1** of the topic or a **continuation session (Day 2+)**:

- **if Day 1 (new topic):**
  1. design a **thorough, graduated diagnostic quiz** spanning foundational basics, intermediate mechanisms, and advanced concepts of the target topic, so you detect what the user already masters and **do not waste time explaining what they already know**.
  2. present the questions briskly before teaching any theory and grade the answers rigorously.
  3. record in `## 1. initial diagnostic` the questions, answers, evaluation, already-mastered concepts (to be skipped), and detected knowledge gaps.

- **if Day 2+ (continuation session on the same `topic`):**
  1. do **not** repeat the full initial diagnostic from scratch.
  2. run a **short cumulative review quiz** pulling questions from **all previous sessions** on that topic (e.g., in session 2 on session 1; in session 3 mixing material from sessions 1 and 2), prioritizing previously weak areas.
  3. record in `## 1. initial diagnostic` links to **all** previous sessions on the same `topic` (e.g., `previous sessions: [[YYYY-MM-DD - <topic>]], [[YYYY-MM-DD - <topic>]]...`), the review questions, the user's answers, and any gap that should be reinforced before opening the next block.

---

### step 2: verified learning plan and Excalidraw roadmap
1. **factual verification (anti-hallucination):** before teaching or drawing the roadmap, rigorously cross-check critical facts, definitions, equations, signs, edge cases, and mechanisms (using a verification subagent or authoritative sources when needed) multiple times to eliminate inconsistencies and prevent hallucinations.
2. **block-by-block plan:**
   - on Day 1: order the detected gaps into progressive blocks built from first principles.
   - on Day 2+: resume directly from the next pending block in the roadmap.
3. **general block roadmap in Excalidraw:**
   - on Day 1: generate the block roadmap at `extras/_archieves/excalidraw/excalidraw - YYYY-MM-DD - <topic> - map.excalidraw.md` using [excalidraw_builder.py](./scripts/excalidraw_builder.py) + visual QA in `scratch/` following [excalidraw-schema.md](./references/excalidraw-schema.md) (clean block hierarchy and dependency arrows, no text-stuffed boxes) and embed it in `## 2. topic map (excalidraw)` with `![[excalidraw - YYYY-MM-DD - <topic> - map.excalidraw|100%]]`.
   - on Day 2+: link that same general roadmap in `## 2. topic map (excalidraw)`. Explanatory or relational diagrams for individual blocks are **not** piled into `## 2.`; they are embedded inline in their exact subsection inside `## 3.`.

---

### step 3: intuitive teaching (first principles) and intermediate quizzes
Advance **one block at a time** and fully complete every block opened during the daily session:
1. **Manim-style / first-principles explanation:**
   - start from the motivating problem or paradox (*why this exists* and *what breaks without it*).
   - build the visual, geometric, or causal intuition step by step (supported by LaTeX and Excalidraw slides where helpful), justifying every claim.
   - do **not** frame the explanation as an API reference or documentation guide.
2. **visual slides and relational maps in Excalidraw (inline in `## 3.`):**
   - whenever the tutor sees that a concept gains real clarity from a drawing (geometry, concept relationships, problem→solution contrast, 2x2 trade-off matrix, decision tree, or mechanical flow) — and whenever the user requests one — generate an **individual `.excalidraw.md` file** at `extras/_archieves/excalidraw/excalidraw - YYYY-MM-DD - <concept>.excalidraw.md` using [excalidraw_builder.py](./scripts/excalidraw_builder.py) and one of the 6 patterns in [excalidraw-schema.md](./references/excalidraw-schema.md).
   - **always** run `validate()` + visual inspection of the PNG preview in `scratch/` with `read_file` before saving, preventing any overlap or text-heavy box.
   - embed it with `![[excalidraw - YYYY-MM-DD - <concept>.excalidraw|100%]]` **directly in the subsection of `## 3.`** where that concept is explained.
3. **block mini-quiz or challenge:**
   - upon finishing the block, ask 1–3 questions testing deep comprehension, transfer, or prediction (prioritizing **multiple-choice questions** over open-ended ones, combining both when valuable, and strictly following the **anti-cue rules**: equal length, realistic distractors, and letter rotation) and **wait for the user's answer**.
   - provide immediate feedback (correct/incorrect + clear explanation of why).
4. **full recording in the note:** write the entire explanation given to the user into `## 3. guided walkthrough and intermediate quizzes` (with all examples, formulas, and embedded Excalidraw slides, never summarized) along with the mini-quiz, user answers, and feedback.

---

### step 4: daily final consolidation test
When closing the blocks covered in that daily session:
1. design an integrative test covering **everything studied that day** (and on the final session of a topic, also bridging back to blocks from earlier days), predominantly using **multiple-choice questions** (respecting equal length, plausible distractors with zero absurd options, typographic neutrality, and rotation across `a`–`d`) plus short reasoning questions when appropriate.
2. grade the user's answers, clearly noting what is solid and which weak points carry forward to the next session's cumulative review.
3. record the test, score/outcome, and weak points in `## 4. final consolidation test`.
4. update `status: done` in the YAML frontmatter when closing the daily session.

---

### step 5: knowledge_base/ distillation proposal
At the close of each daily session:
1. identify which ideas worked on that day deserve an atomic note in `knowledge_base/concepts/` (1 idea per note) or which existing notes should be updated/linked.
2. fill in `## 5. graph distillation` in the session note with:
   - `### proposed concepts for knowledge_base/concepts/`: declarative title, 1–2 line thesis, and suggested related links.
   - `### updated existing concepts`: prior notes to enrich or link.
   - `### linked sources`: related notes in `knowledge_base/sources/` or `+/` (or source documents).
3. **mandatory prior confirmation:** present the proposal to the user and **wait for explicit approval** before creating new notes in `knowledge_base/concepts/` or editing existing ones.
4. once approved, create the concept notes using `extras/_templates/concept_note_template.md`, linking both the daily session (`[[YYYY-MM-DD - topic]]`) and the original source (if any) under `## source notes`.
