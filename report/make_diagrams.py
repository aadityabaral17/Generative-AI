"""
report/make_diagrams.py
------------------------
Draws the two design diagrams used in the project report:

    Figure 1  System Architecture (layered module view)
    Figure 2  Data Flow Diagram   (student -> menu -> module -> LLM -> output)

Rendered with matplotlib into white-background PNGs at print resolution so
they stay sharp in the printed report.

    python report/make_diagrams.py
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "figures")

FONT = "Times New Roman"
DPI = 220

INK = "#1a1a1a"
LINE = "#5a5a5a"

# Muted fills — the report is printed, so these must stay legible in greyscale.
FILL_UI = "#e8eef7"
FILL_CORE = "#eaf1e8"
FILL_PROMPT = "#f7f0e4"
FILL_RAG = "#f2e9f2"
FILL_EXT = "#eeeeee"


def box(ax, x, y, w, h, text, fill, fontsize=9.5, bold=False):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=1.0, edgecolor=LINE, facecolor=fill,
    ))
    ax.text(x + w / 2, y + h / 2, text,
            ha="center", va="center", fontsize=fontsize, color=INK,
            family=FONT, fontweight="bold" if bold else "normal",
            linespacing=1.45)


def arrow(ax, start, end, style="-|>", dashed=False):
    ax.add_patch(FancyArrowPatch(
        start, end, arrowstyle=style, mutation_scale=11,
        linewidth=1.0, color=LINE,
        linestyle="--" if dashed else "-",
        shrinkA=1, shrinkB=1,
    ))


def band(ax, y, h, label):
    """Faint layer label down the left-hand side."""
    ax.text(0.012, y + h / 2, label, ha="left", va="center",
            fontsize=8.5, color="#8a8a8a", family=FONT,
            rotation=90, style="italic")


def architecture():
    fig, ax = plt.subplots(figsize=(8.4, 6.9))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    # Presentation layer
    band(ax, 0.865, 0.10, "Interface")
    box(ax, 0.30, 0.865, 0.40, 0.095,
        "main.py\nConsole Interface  (Step 10)", FILL_UI, 10.5, True)

    # Configuration
    band(ax, 0.715, 0.09, "Config")
    box(ax, 0.07, 0.715, 0.34, 0.09,
        "config.py\nLLM client + system prompt\n(Step 1)", FILL_CORE, 9)
    box(ax, 0.59, 0.715, 0.34, 0.09,
        "memory/\nmemory_store.py · chat_store.py\n(Step 8)", FILL_CORE, 9)

    # Prompt engineering layer
    band(ax, 0.475, 0.185, "Prompting")
    ax.add_patch(FancyBboxPatch(
        (0.055, 0.475), 0.89, 0.185,
        boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=0.9, edgecolor="#b9b9b9", facecolor="#fbf8f2"))
    ax.text(0.50, 0.638, "prompts/  —  Prompt Engineering",
            ha="center", va="center", fontsize=9.5, family=FONT,
            fontweight="bold", color=INK)

    for i, (name, step) in enumerate([
        ("zero_shot.py", "Step 2"), ("few_shot.py", "Step 3"),
        ("cot.py", "Step 4"), ("roles.py", "Step 5"),
    ]):
        box(ax, 0.085 + i * 0.213, 0.505, 0.185, 0.095,
            f"{name}\n{step}", FILL_PROMPT, 8.8)

    # Orchestration layer
    band(ax, 0.315, 0.10, "Orchestration")
    box(ax, 0.055, 0.315, 0.27, 0.10,
        "templates/\nprompt_templates.py\n(Step 6)", FILL_CORE, 8.8)
    box(ax, 0.365, 0.315, 0.27, 0.10,
        "chains/\ntopic_pipeline.py\n(Step 7)", FILL_CORE, 8.8)
    box(ax, 0.675, 0.315, 0.27, 0.10,
        "agents/\ntools.py · agent.py\n(Step 9)", FILL_CORE, 8.8)

    # Retrieval layer
    band(ax, 0.145, 0.115, "Retrieval")
    ax.add_patch(FancyBboxPatch(
        (0.055, 0.145), 0.89, 0.115,
        boxstyle="round,pad=0.012,rounding_size=0.02",
        linewidth=0.9, edgecolor="#b9b9b9", facecolor="#faf5fa"))
    ax.text(0.50, 0.243, "rag/  —  Retrieval Augmented Generation",
            ha="center", va="center", fontsize=9.5, family=FONT,
            fontweight="bold", color=INK)
    for i, name in enumerate([
        "document_loader.py", "vector_store.py", "rag_engine.py", "uploads.py",
    ]):
        box(ax, 0.075 + i * 0.218, 0.163, 0.19, 0.062, name, FILL_RAG, 8.2)

    # External services
    band(ax, 0.025, 0.075, "External")
    box(ax, 0.10, 0.025, 0.34, 0.075,
        "LM Studio  ·  Qwen 3.5 9B\nOpenAI-compatible API", FILL_EXT, 8.8)
    box(ax, 0.56, 0.025, 0.34, 0.075,
        "Chroma vector store\nall-MiniLM-L6-v2 embeddings", FILL_EXT, 8.8)

    # Flows
    arrow(ax, (0.50, 0.865), (0.50, 0.662))
    arrow(ax, (0.30, 0.905), (0.24, 0.805))
    arrow(ax, (0.70, 0.905), (0.76, 0.805))
    arrow(ax, (0.19, 0.505), (0.19, 0.417))
    arrow(ax, (0.50, 0.505), (0.50, 0.417))
    arrow(ax, (0.81, 0.505), (0.81, 0.417))
    # Enters the RAG band left of centre so it does not run through the
    # band's title text.
    arrow(ax, (0.30, 0.315), (0.30, 0.262))
    arrow(ax, (0.27, 0.145), (0.27, 0.102))
    arrow(ax, (0.73, 0.145), (0.73, 0.102))

    fig.savefig(os.path.join(OUT_DIR, "fig01_architecture.png"),
                dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def dataflow():
    fig, ax = plt.subplots(figsize=(8.4, 7.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    box(ax, 0.36, 0.905, 0.28, 0.072, "Student", FILL_UI, 11, True)

    box(ax, 0.30, 0.775, 0.40, 0.078,
        "1.0  Console Menu\nread selection / question", FILL_CORE, 9.5)

    box(ax, 0.30, 0.645, 0.40, 0.078,
        "2.0  Main Controller (main.py)\nroute to the selected module", FILL_CORE, 9.5)

    # Three processing routes
    box(ax, 0.035, 0.475, 0.28, 0.10,
        "3.0  Prompt Builder\nzero-shot · few-shot\nCoT · role · template",
        FILL_PROMPT, 8.8)
    box(ax, 0.36, 0.475, 0.28, 0.10,
        "4.0  Chain / Agent\nsequential pipeline\ntool selection", FILL_PROMPT, 8.8)
    box(ax, 0.685, 0.475, 0.28, 0.10,
        "5.0  RAG Retriever\nembed query, search,\nfilter by subject / doc",
        FILL_RAG, 8.8)

    # Data stores (open-ended store notation)
    for x, label in [(0.685, "D1   Chroma vector index"),
                     (0.685, None)]:
        if label is None:
            continue
    ax.plot([0.685, 0.965], [0.395, 0.395], color=LINE, linewidth=1.0)
    ax.plot([0.685, 0.965], [0.345, 0.345], color=LINE, linewidth=1.0)
    ax.plot([0.685, 0.685], [0.345, 0.395], color=LINE, linewidth=1.0)
    ax.text(0.828, 0.370, "D1   Chroma vector index", ha="center", va="center",
            fontsize=8.6, family=FONT, color=INK)

    ax.plot([0.035, 0.315], [0.395, 0.395], color=LINE, linewidth=1.0)
    ax.plot([0.035, 0.315], [0.345, 0.345], color=LINE, linewidth=1.0)
    ax.plot([0.035, 0.035], [0.345, 0.395], color=LINE, linewidth=1.0)
    ax.text(0.175, 0.370, "D2   learner_profile.json", ha="center", va="center",
            fontsize=8.6, family=FONT, color=INK)

    box(ax, 0.30, 0.215, 0.40, 0.085,
        "6.0  LLM Generation\nQwen 3.5 9B via LM Studio", FILL_EXT, 9.5)

    box(ax, 0.30, 0.075, 0.40, 0.072,
        "7.0  Console Output\nformatted answer", FILL_UI, 9.5)

    # Flows
    arrow(ax, (0.50, 0.905), (0.50, 0.855))
    ax.text(0.515, 0.882, "menu choice / question", fontsize=8, family=FONT,
            color="#6a6a6a", ha="left", va="center")

    arrow(ax, (0.50, 0.775), (0.50, 0.725))
    arrow(ax, (0.42, 0.645), (0.175, 0.577))
    arrow(ax, (0.50, 0.645), (0.50, 0.577))
    arrow(ax, (0.58, 0.645), (0.825, 0.577))

    arrow(ax, (0.825, 0.475), (0.825, 0.397))
    arrow(ax, (0.865, 0.397), (0.865, 0.473))
    ax.text(0.878, 0.437, "top-k chunks", fontsize=7.8, family=FONT,
            color="#6a6a6a", ha="left", va="center")

    arrow(ax, (0.175, 0.475), (0.175, 0.397))
    arrow(ax, (0.215, 0.397), (0.215, 0.473))
    ax.text(0.228, 0.437, "profile", fontsize=7.8, family=FONT,
            color="#6a6a6a", ha="left", va="center")

    arrow(ax, (0.175, 0.475), (0.42, 0.302))
    arrow(ax, (0.50, 0.475), (0.50, 0.302))
    arrow(ax, (0.825, 0.475), (0.58, 0.302))
    ax.text(0.63, 0.392, "grounding context", fontsize=7.8, family=FONT,
            color="#6a6a6a", ha="left", va="center", rotation=-33)

    arrow(ax, (0.50, 0.215), (0.50, 0.148))
    arrow(ax, (0.30, 0.111), (0.10, 0.111))
    arrow(ax, (0.10, 0.111), (0.10, 0.941))
    arrow(ax, (0.10, 0.941), (0.36, 0.941))
    ax.text(0.088, 0.53, "displayed response", fontsize=7.8, family=FONT,
            color="#6a6a6a", ha="right", va="center", rotation=90)

    fig.savefig(os.path.join(OUT_DIR, "fig02_dataflow.png"),
                dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    architecture()
    dataflow()
    print(f"diagrams written to {OUT_DIR}")
