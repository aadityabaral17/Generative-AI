# ByteGuru — AI-Powered Academic Tutor

A console-based AI academic tutor built with Python and LangChain, running entirely
on a locally hosted language model. Built as a Generative AI laboratory project, it
implements the full prescribed workflow — LLM API integration, four prompting
techniques, reusable templates, sequential chains, a persistent memory system and a
tool-using agent — and extends it with Retrieval Augmented Generation over the
student's own study material.

Everything runs offline. There is no API key and no request quota.

**Author:** [aadityabaral17](https://github.com/aadityabaral17)

---

## Contents

- [Laboratory workflow coverage](#laboratory-workflow-coverage)
- [Prerequisites](#prerequisites)
- [Installation](#installation)
- [Running](#running)
- [The console application](#the-console-application)
- [Retrieval Augmented Generation](#retrieval-augmented-generation)
- [Adding course materials](#adding-course-materials)
- [Web interface](#web-interface)
- [Project structure](#project-structure)
- [Generating the project report](#generating-the-project-report)
- [Known limitations](#known-limitations)

---

## Laboratory workflow coverage

| Step | Module | Technique | Code |
|------|--------|-----------|------|
| 1 | LLM API integration | OpenAI-compatible client, streaming, session history | `config.py` |
| 2 | Zero-shot prompting | Explain, summarise, simplify — no examples | `prompts/zero_shot.py` |
| 3 | Few-shot prompting | Worked examples fix the output format | `prompts/few_shot.py` |
| 4 | Chain-of-thought | Step-by-step solving and code tracing | `prompts/cot.py` |
| 5 | Role prompting | Instructor / Examiner / Coach / Expert | `prompts/roles.py` |
| 6 | Prompt templates | Reusable `ChatPromptTemplate`s with substitution | `templates/prompt_templates.py` |
| 7 | LangChain chains | LCEL pipeline: Topic → Explanation → Notes → Quiz | `chains/topic_pipeline.py` |
| 8 | Memory system | Persistent learner profile (JSON) | `memory/memory_store.py` |
| 9 | Agents and tools | ReAct agent with five custom tools | `agents/` |
| 10 | Final integration | Single console application | `main.py` |
| — | RAG extension | Grounded answers from the student's own documents | `rag/` |

Every function above is reachable from a menu option — nothing is dead code.

---

## Prerequisites

- Python 3.11 or newer
- [LM Studio](https://lmstudio.ai/) with **Qwen 3.5 9B** loaded and its local server
  started on `http://localhost:1234/v1`

Embeddings run separately and locally through `sentence-transformers`
(all-MiniLM-L6-v2, downloaded once on first use). LM Studio is used only for
generation.

## Installation

```bash
pip install -r requirements.txt
```

## Running

Console application (the main deliverable):

```bash
python main.py
```

Web interface:

```bash
python web/app.py
```

Both files can also be launched with the ▶ Run button in VS Code — `web/app.py`
starts its own server when run directly.

---

## The console application

| Menu | Mode | Step |
|------|------|------|
| 1 | Zero-shot prompting — explain / simplify / summarise | 2 |
| 2 | Career counselling | extra |
| 3 | Quiz me — few-shot examiner | 3 |
| 4 | Step-by-step reasoning — solve a problem or trace code | 4 |
| 5 | Switch role — four tutor personas | 5 |
| 6 | Prompt templates — explanation, quiz, notes, study plan | 6 |
| 7 | Full learning pipeline — topic to quiz in three chained stages | 7 |
| 8 | AI agent tools | 9 |
| 9 | Free chat — streaming, session history | 1 |
| 10 | RAG study assistant — any indexed subject | RAG |
| 11 | Generative AI (strict) — one subject only | RAG |
| 12 | My documents — add a file and ask about it | RAG |

The learner profile is loaded at startup and saved on exit, carrying the student's
name, session count, topics studied and weak areas. A returning user is greeted by
name and reminded what they studied last time.

### Agent tools (Step 9)

| Tool | Purpose |
|------|---------|
| `calculator` | Arithmetic evaluated by walking a parsed AST — never `eval` |
| `complexity_estimator` | Operation count for an input size and Big-O class |
| `subnet_decoder` | CIDR → network / broadcast address and host range |
| `study_planner` | Day-by-day schedule across subjects |
| `topic_summarizer` | Condenses pasted material into bullet points |

---

## Retrieval Augmented Generation

Two separate retrieval paths, each in its own Chroma collection so they cannot
interfere:

**Course materials** (menu 10 and 11) — answers from your indexed syllabus and
lecture notes. Menu 11 is strict: retrieval is filtered to one subject and the
prompt refuses to answer from general knowledge. The unit list, titles and
subtopics shown are parsed from your syllabus PDF, not hardcoded.

**Your own documents** (menu 12) — add any PDF, TXT or DOCX at runtime and ask
questions about that one file. Uploads are stored under a generated identifier
rather than the supplied filename, so a crafted name cannot escape the directory.

Grounding is enforced three ways: retrieval is filtered by metadata, results are
filtered a second time in application code, and the prompt instructs the model to
say plainly when the material does not cover the question rather than guessing.

## Adding course materials

Drop files into a subject folder and re-index (menu 10 → 1):

```
data/course_materials/
└── generative_ai/
    ├── [Syllabus] Generative Artificial Intelligence.pdf
    ├── 1. Introduction to Generative AI.pdf
    └── 2. Foundations of Large Language Models.pdf
```

File naming drives the metadata:

- any filename containing `syllabus` → treated as the syllabus document
- `unit1_...`, `Unit 2: ...`, `unit-3 ...` → tagged to that unit
- `1. Title...`, `2 - Title...` → the leading number is taken as the unit

Supported formats: `.pdf`, `.txt`, `.docx`. Adding a second subject folder makes it
selectable in menu 10.

> Course materials and the vector index built from them are **not** included in this
> repository — they are the lecturer's copyrighted PDFs. Add your own and re-index.

---

## Web interface

A browser interface over the same modules, added as an extension exercise. The
laboratory specification lists a web UI only as a future enhancement; the console
application remains the deliverable.

It calls the identical functions the console app uses, so the two cannot diverge.
Five sections: Tutor (streaming chat with role switcher), Study Tools, Agent,
Generative AI, and My Documents. Includes a dark/light theme toggle, an interactive
quiz with instant right/wrong marking and a final score, and chat history that
survives a page reload or server restart.

---

## Project structure

```
CS_AI_Tutor/
├── main.py                         # Console application (Step 10)
├── config.py                       # LLM client + system prompt (Step 1)
├── requirements.txt
├── data/
│   ├── cs_engineering_facts.py     # Verified reference facts
│   ├── course_materials/           # Your PDFs (not committed)
│   └── chroma_db/                  # Vector index (not committed)
├── prompts/                        # Steps 2–5
├── templates/                      # Step 6
├── chains/                         # Step 7
├── memory/                         # Step 8 + web chat persistence
├── agents/                         # Step 9
├── rag/
│   ├── document_loader.py          # Load, tag and chunk PDF/TXT/DOCX
│   ├── vector_store.py             # Local embeddings + Chroma collections
│   ├── syllabus_parser.py          # Parse syllabus into units and topics
│   ├── rag_engine.py               # Retrieval + grounded generation
│   └── uploads.py                  # RAG over user-supplied documents
├── report/                         # Report generation scripts
└── web/
    ├── app.py                      # FastAPI routes over the same modules
    └── static/                     # index.html, styles.css, app.js
```

## Generating the project report

The scripts in `report/` build the project report from the live system — the
screenshots are real captured sessions, not mock-ups.

```bash
python report/capture_outputs.py   # drives main.py via a pty, saves real output
python report/make_diagrams.py     # architecture diagram and DFD
python report/make_screenshots.py  # light-theme terminal and code figures
python report/build_report.py      # renders DOCX and PDF
```

Title-page names are read from `report/authors_local.py` if present and fall back
to placeholders otherwise. That file and all generated output are gitignored.

---

## Known limitations

- Requires LM Studio running locally; the app reports a clear error if it is not.
- Answer quality depends on the local model's quantization. Occasional formatting
  artefacts are stripped before display, and unparseable quiz items are discarded.
- Semantic search can miss passages when the question's wording differs greatly
  from the source. Scanned PDFs without a text layer cannot be indexed (no OCR).
- The learner profile is a single JSON file — no multi-user support.
- Re-indexing rebuilds a collection in full rather than incrementally.
