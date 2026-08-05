"""
rag/syllabus_parser.py
------------------------
RAG support module — Syllabus Structure Parser

Reads the raw text pulled from the syllabus PDF and turns it into structured
course units, so the system can say "Unit 3 (Prompt Engineering Fundamentals)
has no notes indexed yet" instead of doing blind similarity search with no
sense of the actual course structure.

Two entry points:
    parse_syllabus_units(text)   -> {"1": "Introduction to Generative AI ..."}
    parse_syllabus_outline(text) -> {"1": {"title", "hours", "topics"}, ...}

Recognized heading styles:
    Unit 1: Introduction to Generative AI and Python Fundamentals (7 hrs)
    UNIT-2 Foundations of Large Language Models
    Unit 3 - Prompt Engineering Fundamentals

PDF text extraction usually collapses the syllabus into one long line, so the
parser works on character offsets rather than lines: it locates every "Unit N"
heading, then treats the span up to the next heading as that unit's region.
"""

import re

# Start of a unit heading. Captures the unit number; the title is whatever
# follows, cleaned up by _clean_title().
UNIT_START_PATTERN = re.compile(r"\bunit[\s\-:]*?(\d+)\s*[:\-–]?\s*", re.IGNORECASE)

# "(7 hrs)" / "( 6 hours )" — marks the end of a unit title in this syllabus.
HOURS_PATTERN = re.compile(r"\(\s*(\d+)\s*(?:hrs?|hours?)\s*\)", re.IGNORECASE)

# A numbered subtopic marker like "3.5 " — the number before the dot must
# match the unit it belongs to, so this is built per-unit in _extract_topics().
SUBTOPIC_TEMPLATE = r"\b{unit}\.(\d+)\s+"

MAX_TITLE_LEN = 110
# Fallback cap when a unit has no other subtopics to calibrate against.
DEFAULT_TOPIC_LEN = 60

# Headings that mark the end of the unit-contents block. The last unit's
# region otherwise runs to the end of the document and swallows these.
SECTION_BREAK_PATTERN = re.compile(
    r"\b(list of tutorials|practical work|evaluation system|"
    r"prescribed books|student requirements|internal evaluation)\b",
    re.IGNORECASE,
)


def _normalize(text: str) -> str:
    """Collapses whitespace so offsets are predictable across PDF extractors."""
    return re.sub(r"\s+", " ", text).strip()


def _clean_title(raw: str) -> str:
    """
    Trims a raw post-heading fragment down to just the unit title.

    Cuts at the first of: the "(N hrs)" marker, the first numbered subtopic
    marker ("1.1 "), or MAX_TITLE_LEN — whichever comes first.
    """
    cut = len(raw)

    hours = HOURS_PATTERN.search(raw)
    if hours:
        cut = min(cut, hours.start())

    subtopic = re.search(r"\b\d+\.\d+\s", raw)
    if subtopic:
        cut = min(cut, subtopic.start())

    title = raw[:cut].strip(" .:-–\t")
    if len(title) > MAX_TITLE_LEN:
        title = title[:MAX_TITLE_LEN].rsplit(" ", 1)[0] + "…"
    return title


def _extract_topics(unit: str, region: str) -> list:
    """
    Pulls "N.M Title" subtopics out of one unit's region.

    The last subtopic is the awkward one: PDF text runs it straight into the
    "Specific Objectives" prose for the *next* unit, with no separator. Since
    subtopic titles are short and that prose is long, the final entry is
    trimmed at a word boundary using the longest sibling subtopic as the
    yardstick. Slight over-trimming here is harmless — the units list is
    navigation, and the real content comes from retrieval.
    """
    marker = re.compile(SUBTOPIC_TEMPLATE.format(unit=re.escape(unit)))
    matches = list(marker.finditer(region))
    if not matches:
        return []

    topics = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(region)
        topics.append({
            "number": f"{unit}.{m.group(1)}",
            "title": region[start:end].strip(" .,:;-–\t"),
        })

    if len(topics) > 1:
        limit = max(len(t["title"]) for t in topics[:-1])
    else:
        limit = DEFAULT_TOPIC_LEN

    last = topics[-1]["title"]
    if len(last) > limit:
        topics[-1]["title"] = last[:limit].rsplit(" ", 1)[0].strip(" .,:;-–")

    return topics


def parse_syllabus_outline(syllabus_text: str) -> dict:
    """
    Parses raw syllabus text into a structured outline:

        {"1": {"title": "Introduction to ...", "hours": "7",
               "topics": [{"number": "1.1", "title": "Evolution of AI ..."}]}}

    Only the first occurrence of each unit number is kept — later "unit 3"
    mentions inside prose (evaluation tables, tutorial lists) are ignored.
    """
    text = _normalize(syllabus_text)
    starts = [(m.group(1), m.end()) for m in UNIT_START_PATTERN.finditer(text)]
    if not starts:
        return {}

    outline = {}
    for i, (unit, pos) in enumerate(starts):
        if unit in outline:
            continue
        end = starts[i + 1][1] if i + 1 < len(starts) else len(text)
        region = text[pos:end]

        section_break = SECTION_BREAK_PATTERN.search(region)
        if section_break:
            region = region[:section_break.start()]

        hours = HOURS_PATTERN.search(region[:MAX_TITLE_LEN + 40])
        outline[unit] = {
            "title": _clean_title(region),
            "hours": hours.group(1) if hours else None,
            "topics": _extract_topics(unit, region),
        }
    return outline


def parse_syllabus_units(syllabus_text: str) -> dict:
    """
    Parses raw syllabus text into {unit_number: title_string}.
    Thin wrapper over parse_syllabus_outline() — used by the coverage report.
    """
    outline = parse_syllabus_outline(syllabus_text)
    return {
        num: data["title"] or "(title not detected — check syllabus formatting)"
        for num, data in outline.items()
    }


def get_syllabus_text_from_chunks(chunks: list) -> str:
    """
    Reassembles the full syllabus text from chunks tagged doc_type=syllabus.
    Chunks are already in document order from the loader, so simple
    concatenation preserves the original structure well enough for parsing.
    """
    syllabus_chunks = [
        c.page_content for c in chunks if c.metadata.get("doc_type") == "syllabus"
    ]
    return "\n".join(syllabus_chunks)


if __name__ == "__main__":
    print("=== Syllabus Parser Test ===\n")
    sample = """
    Unit 1: Data Structures and Algorithms (7 hrs)
    1.1 Arrays and Linked Lists
    1.2 Trees and Graphs

    Unit 2 - Operating Systems (6 hrs)
    2.1 Processes and Threads
    2.2 Scheduling
    """
    for num, data in sorted(parse_syllabus_outline(sample).items(), key=lambda x: int(x[0])):
        print(f"Unit {num}: {data['title']}  ({data['hours']} hrs)")
        for t in data["topics"]:
            print(f"    {t['number']} {t['title']}")
