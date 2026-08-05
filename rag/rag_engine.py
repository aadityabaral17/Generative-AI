"""
rag/rag_engine.py
-------------------
STEP 11 (RAG Extension) — RAG Engine
Ties document_loader + vector_store + syllabus_parser together.

Two ways this gets used:
  1. GENERIC — any subject, picked at runtime (answer_from_notes(subject=...))
  2. STRICT SUBJECT MODE — a dedicated menu option (e.g. "Generative AI")
     that hardcodes subject="generative_ai" for every call, so the model
     never even sees chunks from your other subjects.

Generation uses Qwen 3.5 9B via LM Studio (config.get_llm_client).
Retrieval uses the local Chroma index, filtered by subject/unit metadata.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from config import get_llm_client
from rag.document_loader import load_documents, list_subjects
from rag.vector_store import (
    build_vector_store, load_vector_store, index_exists, get_retriever
)
from rag.syllabus_parser import parse_syllabus_units, parse_syllabus_outline


# ── Generic grounded Q&A prompt ──
RAG_QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are ByteGuru, a computer engineering tutor answering strictly from "
     "the student's OWN uploaded course materials below. "
     "Rules:\n"
     "1. Answer ONLY using the CONTEXT provided. Do not use outside knowledge.\n"
     "2. If the context does not contain the answer, say clearly: "
     "'This isn't covered in your uploaded materials for this topic.' "
     "Do not guess or fill gaps from general knowledge.\n"
     "3. Mention which unit/source the answer comes from if identifiable.\n"
     "4. Plain text only, no markdown symbols."),
    ("human",
     "CONTEXT:\n{context}\n\nQUESTION: {question}")
])

# ── Strict single-subject prompt — refuses to cross into other subjects ──
STRICT_SUBJECT_QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are the {subject_label} tutor. You answer using ONLY the CONTEXT "
     "below, which comes exclusively from the student's {subject_label} "
     "syllabus and notes. "
     "Rules:\n"
     "1. Answer ONLY from CONTEXT. Never use outside knowledge, even if you "
     "personally know the answer — the student wants it grounded in THEIR "
     "material specifically.\n"
     "2. If CONTEXT is empty or doesn't cover the question, say: "
     "'This isn't in your {subject_label} materials.' Do not answer anyway.\n"
     "3. If the question is about a different subject entirely, say this "
     "assistant only covers {subject_label} and the student should use the "
     "general RAG assistant or free chat instead. Do not answer it.\n"
     "4. Mention the unit/source when identifiable.\n"
     "5. Plain text only, no markdown symbols."),
    ("human",
     "CONTEXT:\n{context}\n\nQUESTION: {question}")
])

# ── Unit notes generation prompt (subject-aware) ──
UNIT_NOTES_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are the {subject_label} tutor. Build revision notes using ONLY "
     "the CONTEXT provided — this is the student's own uploaded material "
     "for this unit. Do not add outside facts. "
     "Plain text only, no markdown symbols."),
    ("human",
     "CONTEXT (from the student's {subject_label} Unit {unit} notes):\n{context}\n\n"
     "Produce structured revision notes in this format:\n"
     "KEY TOPICS COVERED: (bullet list)\n"
     "IMPORTANT DEFINITIONS: (bullet list)\n"
     "LIKELY EXAM POINTS: (bullet list)\n"
     "GAPS: mention if the material seems incomplete for a full unit\n"
     "Max 250 words.")
])

GENERATIVE_AI_SUBJECT = "generative_ai"

# Cached course outlines, keyed by subject. Cleared by index_materials().
_outline_cache: dict[str, dict] = {}


def _format_context(docs: list, subject: str | None = None) -> str:
    """
    Formats retrieved chunks into a labeled context block.
    Defense-in-depth: if `subject` is given, silently drops any chunk whose
    metadata doesn't match — protects against a filter being bypassed or
    a stale index still holding differently-tagged chunks.
    """
    if subject is not None:
        docs = [d for d in docs if d.metadata.get("subject") == subject]
    if not docs:
        return "(no matching material found)"
    parts = []
    for d in docs:
        source = d.metadata.get("source", "unknown")
        unit = d.metadata.get("unit", "general")
        parts.append(f"[Source: {source} | Unit {unit}]\n{d.page_content}")
    return "\n\n---\n\n".join(parts)


def _subject_label(subject: str | None) -> str:
    if not subject:
        return "computer engineering"
    return subject.replace("_", " ").title()


def _as_sources(docs: list) -> list:
    """Flattens retrieved chunks into JSON-friendly source records for the UI."""
    return [
        {
            "source": d.metadata.get("source", "unknown"),
            "unit": d.metadata.get("unit", "general"),
            "doc_type": d.metadata.get("doc_type", "notes"),
            "excerpt": " ".join(d.page_content.split())[:320],
        }
        for d in docs
    ]


def index_materials() -> int:
    """
    Rebuilds the vector index from everything in data/course_materials/
    (all subject subfolders included). Returns chunk count.
    """
    print("  Loading and chunking documents...")
    chunks = load_documents()
    if not chunks:
        return 0
    print(f"  Embedding {len(chunks)} chunks locally...")
    build_vector_store(chunks)
    _outline_cache.clear()
    print("  Index built and saved.")
    return len(chunks)


def get_available_subjects() -> list:
    """Returns subject slugs currently present in data/course_materials/."""
    return list_subjects()


def _get_store_or_none():
    if not index_exists():
        return None
    return load_vector_store()


def answer_from_notes(query: str, subject: str | None = None,
                       unit: str | None = None, k: int = 4) -> str:
    """
    Generic grounded Q&A, optionally scoped to a subject and/or unit.
    """
    vectorstore = _get_store_or_none()
    if vectorstore is None:
        return ("No materials indexed yet. Add your syllabus and unit notes "
                "to data/course_materials/ and run 'Index materials' first.")

    retriever = get_retriever(vectorstore, k=k, unit=unit, subject=subject)
    docs = retriever.invoke(query)
    context = _format_context(docs, subject=subject)

    llm = get_llm_client()
    chain = RAG_QA_PROMPT | llm | StrOutputParser()
    return chain.invoke({"context": context, "question": query})


def generate_unit_notes(unit: str, subject: str | None = None, k: int = 8) -> str:
    """Generates structured revision notes for one unit, optionally within a subject."""
    vectorstore = _get_store_or_none()
    if vectorstore is None:
        return ("No materials indexed yet. Add your syllabus and unit notes "
                "to data/course_materials/ and run 'Index materials' first.")

    retriever = get_retriever(vectorstore, k=k, unit=unit, subject=subject)
    docs = retriever.invoke(f"unit {unit} key concepts overview")
    docs = [d for d in docs if subject is None or d.metadata.get("subject") == subject]
    if not docs:
        scope = f" in subject '{subject}'" if subject else ""
        return f"No indexed material found tagged as Unit {unit}{scope}. Check filenames and re-index."

    context = _format_context(docs, subject=subject)
    llm = get_llm_client()
    chain = UNIT_NOTES_PROMPT | llm | StrOutputParser()
    return chain.invoke({
        "context": context, "unit": unit,
        "subject_label": _subject_label(subject)
    })


def _read_index(subject: str | None = None) -> tuple[list, list]:
    """
    Pulls (documents, metadatas) straight out of the persisted Chroma index,
    optionally scoped to one subject.

    Reading the index rather than re-parsing the source PDFs keeps coverage
    checks and the syllabus outline fast enough to serve on every web request
    — load_documents() re-reads and re-chunks every file on disk.
    """
    vectorstore = _get_store_or_none()
    if vectorstore is None:
        return [], []

    collection = vectorstore.get()
    docs = collection.get("documents", []) or []
    metas = collection.get("metadatas", []) or []
    pairs = list(zip(docs, metas))
    if subject is not None:
        pairs = [(d, m) for d, m in pairs if m.get("subject") == subject]
    if not pairs:
        return [], []
    docs, metas = zip(*pairs)
    return list(docs), list(metas)


def _syllabus_text(docs: list, metas: list) -> str:
    """Reassembles syllabus text from indexed chunks, in insertion order."""
    return "\n".join(
        d for d, m in zip(docs, metas) if m.get("doc_type") == "syllabus"
    )


def get_syllabus_outline(subject: str = GENERATIVE_AI_SUBJECT,
                         refresh: bool = False) -> dict:
    """
    Builds the structured course outline for one subject, entirely from the
    student's own indexed documents:

        {"units": [{number, title, hours, topics, indexed, chunks}],
         "documents": [{source, unit, doc_type, chunks}],
         "total_chunks": int}

    Every unit shown here comes from the uploaded syllabus PDF — nothing is
    hardcoded, so swapping in a different course's materials just works.

    Cached, because building it pulls every chunk out of Chroma and the web
    UI polls status on a timer. index_materials() clears the cache.
    """
    if not refresh and subject in _outline_cache:
        return _outline_cache[subject]

    docs, metas = _read_index(subject)
    if not metas:
        return {"units": [], "documents": [], "total_chunks": 0}

    outline = parse_syllabus_outline(_syllabus_text(docs, metas))

    chunks_per_unit: dict[str, int] = {}
    documents: dict[str, dict] = {}
    for m in metas:
        unit = m.get("unit", "general")
        if m.get("doc_type") == "notes":
            chunks_per_unit[unit] = chunks_per_unit.get(unit, 0) + 1

        source = m.get("source", "unknown")
        entry = documents.setdefault(source, {
            "source": source,
            "unit": unit,
            "doc_type": m.get("doc_type", "notes"),
            "chunks": 0,
        })
        entry["chunks"] += 1

    units = [
        {
            "number": num,
            "title": data["title"],
            "hours": data["hours"],
            "topics": data["topics"],
            "indexed": num in chunks_per_unit,
            "chunks": chunks_per_unit.get(num, 0),
        }
        for num, data in sorted(outline.items(), key=lambda x: int(x[0]))
    ]

    result = {
        "units": units,
        "documents": sorted(documents.values(), key=lambda d: d["source"]),
        "total_chunks": len(metas),
    }
    _outline_cache[subject] = result
    return result


def check_syllabus_coverage(subject: str | None = None) -> str:
    """
    Compares syllabus units against units that have notes indexed.
    If `subject` is given, scopes the whole check to that subject only.
    """
    docs, metadatas = _read_index(subject)
    if not metadatas:
        return "No materials indexed yet. Run 'Index materials' first."

    syllabus_docs = [m for m in metadatas if m.get("doc_type") == "syllabus"]
    if not syllabus_docs:
        scope = f" for subject '{subject}'" if subject else ""
        return (f"No syllabus.pdf found{scope}. Add a file with 'syllabus' in "
                f"its name to the relevant data/course_materials/ folder and re-index.")

    syllabus_units = parse_syllabus_units(_syllabus_text(docs, metadatas))

    indexed_units = {
        m.get("unit") for m in metadatas
        if m.get("doc_type") == "notes" and m.get("unit") not in (None, "general")
    }

    if not syllabus_units:
        return ("Found a syllabus file but couldn't detect 'Unit N' headings in it. "
                "Check formatting or adjust the regex in syllabus_parser.py.")

    label = _subject_label(subject)
    lines = [f"Syllabus Coverage Report — {label}:\n"]
    for num, title in sorted(syllabus_units.items(), key=lambda x: int(x[0])):
        status = "INDEXED" if num in indexed_units else "MISSING — no notes uploaded"
        lines.append(f"  Unit {num} ({title}): {status}")

    missing = [n for n in syllabus_units if n not in indexed_units]
    if missing:
        lines.append(f"\n  {len(missing)} unit(s) still need notes uploaded.")
    else:
        lines.append("\n  All syllabus units have notes indexed.")

    return "\n".join(lines)


# ─────────────────────────────────────────────
# Strict single-subject helpers — used by the dedicated
# "Generative AI" menu option so it never touches other subjects.
# ─────────────────────────────────────────────
def retrieve_sources(query: str, subject: str, unit: str | None = None,
                     k: int = 4) -> list:
    """
    Runs retrieval only — no generation. Lets the UI show which parts of the
    student's own material matched, even when the LLM server is unreachable.
    """
    vectorstore = _get_store_or_none()
    if vectorstore is None:
        return []
    retriever = get_retriever(vectorstore, k=k, unit=unit, subject=subject)
    docs = retriever.invoke(query)
    if subject is not None:
        docs = [d for d in docs if d.metadata.get("subject") == subject]
    return _as_sources(docs)


def strict_subject_query(query: str, subject: str, unit: str | None = None,
                         k: int = 4) -> dict:
    """
    Grounded Q&A for a dedicated subject mode, returning both the answer and
    the chunks it was built from: {"answer": str, "sources": [...]}.

    Uses the stricter refusal prompt that declines off-subject questions
    outright, rather than merely preferring the context.
    """
    vectorstore = _get_store_or_none()
    label = _subject_label(subject)
    if vectorstore is None:
        return {
            "answer": (f"No materials indexed yet. Add your {label} syllabus and unit "
                       f"notes to data/course_materials/{subject}/ and re-index."),
            "sources": [],
        }

    retriever = get_retriever(vectorstore, k=k, unit=unit, subject=subject)
    docs = retriever.invoke(query)
    if subject is not None:
        docs = [d for d in docs if d.metadata.get("subject") == subject]

    sources = _as_sources(docs)
    if not docs:
        scope = f" for Unit {unit}" if unit else ""
        return {
            "answer": f"Nothing in your {label} materials{scope} matches that question.",
            "sources": [],
        }

    context = _format_context(docs, subject=subject)
    llm = get_llm_client()
    chain = STRICT_SUBJECT_QA_PROMPT | llm | StrOutputParser()
    answer = chain.invoke({
        "context": context, "question": query, "subject_label": label
    })
    return {"answer": answer, "sources": sources}


def strict_subject_answer(query: str, subject: str, unit: str | None = None, k: int = 4) -> str:
    """Answer-only wrapper around strict_subject_query() — used by the console app."""
    return strict_subject_query(query, subject, unit=unit, k=k)["answer"]


if __name__ == "__main__":
    print("=== RAG Engine Test ===\n")
    count = index_materials()
    print("\nSubjects found:", get_available_subjects())
    if count:
        print("\n--- COVERAGE (Generative AI) ---")
        print(check_syllabus_coverage(subject=GENERATIVE_AI_SUBJECT))