"""
report/make_screenshots.py
---------------------------
Renders the report figures that are "screenshots":

  * terminal figures  — the captured console sessions in report/captures/
  * code figures      — excerpts of the project source

Both are drawn on a LIGHT theme, as the lab submission rules require code to
be included in light theme, and printed reports are read on white paper.

    python report/make_screenshots.py
"""

import os
import re

from PIL import Image, ImageDraw, ImageFont

BASE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BASE)
CAPTURES = os.path.join(BASE, "captures")
FIGURES = os.path.join(BASE, "figures")

MONO = "/System/Library/Fonts/Menlo.ttc"
MONO_BOLD_INDEX = 1

SCALE = 2                      # render at 2x for a crisp print result
FONT_SIZE = 13 * SCALE
LINE_H = int(FONT_SIZE * 1.5)
PAD = 18 * SCALE
CHROME_H = 30 * SCALE
RADIUS = 9 * SCALE

# Light terminal palette
BG = "#ffffff"
CHROME_BG = "#eceff3"
CHROME_LINE = "#d7dce3"
BORDER = "#c8cdd6"
TEXT = "#1c1f24"
DIM = "#6b7280"
RULE = "#9aa3af"
PROMPT = "#0b5cad"
HEADING = "#8a3ffc"
OK = "#116329"

# Light code palette
CODE_BG = "#ffffff"
GUTTER_BG = "#f4f6f8"
GUTTER_TEXT = "#98a1ad"
KEYWORD = "#a626a4"
STRING = "#116329"
COMMENT = "#7d8590"
DECORATOR = "#953800"
FUNC = "#0550ae"

BOX_CHARS = set("═─│┌┐└┘├┤┬┴┼╔╗╚╝║ ")

KEYWORDS = {
    "def", "class", "return", "import", "from", "if", "elif", "else", "for",
    "while", "in", "not", "and", "or", "is", "None", "True", "False", "try",
    "except", "finally", "with", "as", "pass", "raise", "yield", "lambda",
    "global", "async", "await", "break", "continue",
}


def font(size=FONT_SIZE, bold=False):
    return ImageFont.truetype(MONO, size, index=MONO_BOLD_INDEX if bold else 0)


def measure(draw, text, fnt):
    return draw.textbbox((0, 0), text, font=fnt)[2]


def rounded_window(width, height, title, chrome_bg=CHROME_BG):
    """Draws a window frame with traffic lights and a title bar."""
    img = Image.new("RGB", (width, height), "#f7f8fa")
    d = ImageDraw.Draw(img)

    d.rounded_rectangle([0, 0, width - 1, height - 1], RADIUS,
                        fill=BG, outline=BORDER, width=max(1, SCALE))
    d.rounded_rectangle([0, 0, width - 1, CHROME_H + RADIUS], RADIUS,
                        fill=chrome_bg)
    d.rectangle([0, CHROME_H - 1, width - 1, CHROME_H], fill=CHROME_LINE)
    d.rectangle([1, CHROME_H, width - 2, CHROME_H + 2], fill=BG)

    r = 5 * SCALE
    for i, colour in enumerate(("#ec6a5f", "#f4bf4f", "#61c454")):
        cx = PAD + i * (r * 3.2)
        cy = CHROME_H / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)

    tf = font(int(FONT_SIZE * 0.85))
    d.text((width / 2 - measure(d, title, tf) / 2, CHROME_H / 2 - FONT_SIZE * 0.5),
           title, font=tf, fill="#4b5563")
    return img, d


def terminal_colour(line):
    """Picks a colour for one line of captured console output."""
    stripped = line.strip()
    if not stripped:
        return TEXT
    if set(stripped) <= set("═"):
        return HEADING
    if set(stripped) <= set("─"):
        return RULE
    if re.match(r"^\s*\[\d+\]", line) or re.match(r"^\s*\[\d+\)", line):
        return TEXT
    if stripped.endswith(":") and stripped.isupper():
        return HEADING
    if "ByteGuru" in stripped or "MAIN MENU" in stripped or "MODE " in stripped:
        return HEADING
    if re.search(r"(Choose|choice|Topic|Your request|question|answer|path)\s*"
                 r"[:\(].*?:\s*\S", line):
        return PROMPT
    if stripped.startswith(("Added", "Connected", "Indexed", "Welcome back")):
        return OK
    return TEXT


def wrap(text, limit):
    """Soft-wraps long lines so nothing runs off the right edge."""
    out = []
    for raw in text.splitlines():
        if len(raw) <= limit:
            out.append(raw)
            continue
        indent = " " * (len(raw) - len(raw.lstrip()) + 2)
        current = raw
        while len(current) > limit:
            cut = current.rfind(" ", 0, limit)
            if cut <= len(indent):
                cut = limit
            out.append(current[:cut])
            current = indent + current[cut:].lstrip()
        out.append(current)
    return out


def render_terminal(text, out_path, title="ByteGuru — Terminal", cols=104):
    lines = wrap(text, cols)
    fnt = font()
    fnt_b = font(bold=True)

    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    width = int(measure(probe, "M" * cols, fnt)) + PAD * 2
    height = CHROME_H + PAD * 2 + LINE_H * len(lines)

    img, d = rounded_window(width, height, title)

    y = CHROME_H + PAD
    for line in lines:
        colour = terminal_colour(line)
        use_bold = colour is HEADING or "ByteGuru" in line
        # Menlo Bold has no box-drawing glyphs — they come out as empty tofu
        # rectangles. Rule lines are always drawn with the regular weight.
        if use_bold and set(line.strip()) <= BOX_CHARS:
            use_bold = False
        d.text((PAD, y), line.rstrip(), font=fnt_b if use_bold else fnt, fill=colour)
        y += LINE_H

    img.save(out_path)
    return out_path


def render_code(code, out_path, title, cols=96, start_line=1):
    lines = wrap(code.rstrip("\n"), cols)
    fnt = font()
    fnt_b = font(bold=True)

    probe = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    gutter_w = int(measure(probe, "9999 ", fnt)) + PAD // 2
    width = gutter_w + int(measure(probe, "M" * cols, fnt)) + PAD * 2
    height = CHROME_H + PAD * 2 + LINE_H * len(lines)

    img, d = rounded_window(width, height, title, chrome_bg="#f0f2f5")
    d.rectangle([1, CHROME_H + 1, gutter_w, height - 2], fill=GUTTER_BG)

    y = CHROME_H + PAD
    for i, line in enumerate(lines):
        num = str(start_line + i)
        d.text((gutter_w - measure(d, num, fnt) - PAD // 3, y), num,
               font=fnt, fill=GUTTER_TEXT)

        x = gutter_w + PAD // 2
        stripped = line.strip()

        if stripped.startswith("#"):
            d.text((x, y), line, font=fnt, fill=COMMENT)
        elif stripped.startswith("@"):
            d.text((x, y), line, font=fnt, fill=DECORATOR)
        else:
            # Token-wise colouring, preserving original spacing.
            for token in re.split(r"(\s+|[(),:\[\]{}=|.])", line):
                if not token:
                    continue
                colour, bold = TEXT, False
                if token in KEYWORDS:
                    colour, bold = KEYWORD, True
                elif token.startswith(('"', "'")) or token.endswith(('"', "'")):
                    colour = STRING
                elif re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", token or ""):
                    colour = TEXT
                d.text((x, y), token, font=fnt_b if bold else fnt, fill=colour)
                x += measure(d, token, fnt_b if bold else fnt)
        y += LINE_H

    img.save(out_path)
    return out_path


def read_capture(name):
    with open(os.path.join(CAPTURES, f"{name}.txt"), encoding="utf-8") as fh:
        return fh.read()


def extract(rel_path, first, last):
    """Pulls an inclusive line range (1-indexed) out of a source file."""
    with open(os.path.join(PROJECT_ROOT, rel_path), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    return "\n".join(lines[first - 1:last]), first


# ─────────────────────────────────────────────
# Figure manifest
# Figures 1 and 2 (the diagrams) come from make_diagrams.py.
# ─────────────────────────────────────────────
TERMINAL_FIGURES = [
    ("fig03_main_menu",   "menu",        "ByteGuru — Console (Step 10)"),
    ("fig05_zero_shot",   "zero_shot",   "Zero-Shot Prompting (Step 2)"),
    ("fig07_few_shot",    "few_shot",    "Few-Shot Quiz (Step 3)"),
    ("fig09_cot",         "cot",         "Chain-of-Thought (Step 4)"),
    ("fig10_roles",       "roles",       "Role Prompting (Step 5)"),
    ("fig12_templates",   "templates",   "Prompt Templates (Step 6)"),
    ("fig14_pipeline",    "pipeline",    "LangChain Pipeline (Step 7)"),
    ("fig15_memory",      "memory",      "Memory System (Step 8)"),
    ("fig17_agent",       "agent",       "Agent and Tools (Step 9)"),
    ("fig19_rag_genai",   "rag_genai",   "RAG — Course Materials"),
    ("fig20_rag_add",     "rag_add_doc", "RAG — Adding a Document"),
    ("fig21_rag_ask",     "rag_ask_doc", "RAG — Grounded Answer"),
]

CODE_FIGURES = [
    ("fig04_api_code",      "config.py",                     12, 33,
     "config.py — LLM API integration"),
    ("fig06_zeroshot_code", "prompts/zero_shot.py",          12, 41,
     "prompts/zero_shot.py — zero-shot functions"),
    ("fig08_fewshot_code",  "prompts/few_shot.py",           15, 37,
     "prompts/few_shot.py — worked examples"),
    ("fig11_roles_code",    "prompts/roles.py",              11, 30,
     "prompts/roles.py — role definitions"),
    ("fig13_template_code", "templates/prompt_templates.py", 13, 43,
     "templates/prompt_templates.py — reusable templates"),
    ("fig16_chain_code",    "chains/topic_pipeline.py",      14, 51,
     "chains/topic_pipeline.py — LCEL chain"),
    ("fig18_tools_code",    "agents/tools.py",               45, 66,
     "agents/tools.py — calculator tool"),
    ("fig22_rag_code",      "rag/uploads.py",                49, 63,
     "rag/uploads.py — grounded prompt"),
    ("fig23_retriever_code", "rag/vector_store.py",         117, 141,
     "rag/vector_store.py — metadata-filtered retriever"),
]


if __name__ == "__main__":
    os.makedirs(FIGURES, exist_ok=True)

    for name, capture, title in TERMINAL_FIGURES:
        path = os.path.join(CAPTURES, f"{capture}.txt")
        if not os.path.exists(path):
            print(f"  !! missing capture: {capture}")
            continue
        out = render_terminal(read_capture(capture),
                              os.path.join(FIGURES, f"{name}.png"), title)
        print(f"  {os.path.basename(out)}")

    for name, rel, first, last, title in CODE_FIGURES:
        code, start = extract(rel, first, last)
        out = render_code(code, os.path.join(FIGURES, f"{name}.png"),
                          title, start_line=start)
        print(f"  {os.path.basename(out)}")

    print("figures written to", FIGURES)
