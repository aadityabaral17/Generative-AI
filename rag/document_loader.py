"""
rag/document_loader.py
------------------------
STEP 11 (RAG Extension) — Document Ingestion
Loads syllabus + unit-wise notes from data/course_materials/<subject>/ and
tags every chunk with BOTH subject and unit metadata, so retrieval can be
strictly scoped — e.g. "Generative AI" mode only ever sees chunks tagged
subject="generative_ai", regardless of how semantically close other
subjects' content might be.

FOLDER + FILE NAMING CONVENTION:
    data/course_materials/
    ├── generative_ai/
    │   ├── syllabus.pdf                  -> subject=generative_ai, doc_type=syllabus, unit=all
    │   ├── unit1_intro_to_genai.pdf       -> subject=generative_ai, doc_type=notes,    unit=1
    │   ├── 2. Foundations of LLMs.pdf     -> subject=generative_ai, doc_type=notes,    unit=2
    │   └── unit2_transformers.pdf         -> subject=generative_ai, doc_type=notes,    unit=2
    ├── networking/
    │   └── unit1_osi_model.pdf            -> subject=networking,    doc_type=notes,    unit=1
    └── some_loose_file.pdf                -> subject=general (files not inside a subject folder)

Two unit-naming styles are recognized in filenames:
    "unitN_..." / "unit N: ..." / "unit-N ..."
    "N. Title..." / "N - Title..." / "N) Title..."  (leading number)
Any file with "syllabus" in its name (case-insensitive) is always treated
as the syllabus document, regardless of numbering.

The subject slug is the folder name, lowercased with spaces/hyphens
collapsed to underscores (so "Generative AI" or "generative-ai" folders
both normalize to "generative_ai").

Supported formats: .pdf, .txt, .docx
"""

import os
import re
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
    Docx2txtLoader,
)
from langchain_text_splitters import RecursiveCharacterTextSplitter

DATA_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "course_materials"
)

UNIT_PATTERN = re.compile(r"unit[\s_-]?(\d+)", re.IGNORECASE)
# Fallback: files named like "1. Introduction to Generative AI.pdf" or
# "2 - Foundations.pdf" — a leading small number followed by . ) or -
LEADING_NUMBER_PATTERN = re.compile(r"^\s*\[?\s*(\d{1,2})\s*[\.\)\-]")

_LOADERS = {
    ".pdf": PyPDFLoader,
    ".txt": TextLoader,
    ".docx": Docx2txtLoader,
}


def slugify_subject(name: str) -> str:
    """Normalizes a folder name into a consistent subject slug."""
    slug = name.strip().lower()
    slug = re.sub(r"[\s\-]+", "_", slug)
    slug = re.sub(r"[^a-z0-9_]", "", slug)
    return slug or "general"


def _tag_for_filename(filename: str) -> tuple[str, str]:
    """
    Returns (doc_type, unit) based on filename convention.
    Recognizes two unit-naming styles:
      - "unit1_...", "unit-2 ...", "Unit 3: ..."
      - "1. Introduction...", "2 - Foundations...", "7. Advanced..."
    Falls back to unit="general" if neither pattern matches.
    """
    lower = filename.lower()
    if "syllabus" in lower:
        return "syllabus", "all"

    match = UNIT_PATTERN.search(lower)
    if match:
        return "notes", match.group(1)

    leading = LEADING_NUMBER_PATTERN.match(filename)
    if leading:
        return "notes", leading.group(1)

    return "notes", "general"


def supported_extensions() -> set:
    """File types the loaders can handle — used to validate uploads."""
    return set(_LOADERS)


def get_splitter() -> RecursiveCharacterTextSplitter:
    """
    The shared chunking strategy. Uploaded documents are chunked exactly the
    same way as course materials so retrieval behaves identically for both.
    """
    return RecursiveCharacterTextSplitter(
        chunk_size=800,
        chunk_overlap=100,
        separators=["\n\n", "\n", ". ", " ", ""],
    )


def load_single_file(path: str):
    """Loads one file using the loader matching its extension."""
    ext = os.path.splitext(path)[1].lower()
    loader_cls = _LOADERS.get(ext)
    if loader_cls is None:
        return []
    try:
        loader = loader_cls(path)
        return loader.load()
    except Exception as e:
        print(f"  [Skipped] Could not read {os.path.basename(path)}: {e}")
        return []


def list_subjects(data_dir: str = DATA_DIR) -> list:
    """Returns the list of subject slugs found as subfolders of data_dir."""
    if not os.path.isdir(data_dir):
        return []
    subjects = []
    for entry in sorted(os.listdir(data_dir)):
        full = os.path.join(data_dir, entry)
        if os.path.isdir(full):
            subjects.append(slugify_subject(entry))
    return subjects


def load_documents(data_dir: str = DATA_DIR) -> list:
    """
    Walks data_dir (including subject subfolders), loads every supported
    file, tags each with subject/doc_type/unit metadata, then splits into
    overlapping chunks ready for embedding.
    """
    if not os.path.isdir(data_dir):
        os.makedirs(data_dir, exist_ok=True)
        print(f"  Created {data_dir} — add a subject subfolder (e.g. generative_ai/) "
              f"with your syllabus + unit notes and re-index.")
        return []

    splitter = get_splitter()

    all_chunks = []
    found_any = False

    for root, _dirs, filenames in os.walk(data_dir):
        rel = os.path.relpath(root, data_dir)
        # Files directly in data_dir (rel == ".") have no subject folder -> "general"
        subject = "general" if rel == "." else slugify_subject(os.path.basename(root))

        for filename in filenames:
            ext = os.path.splitext(filename)[1].lower()
            if ext not in _LOADERS:
                continue
            found_any = True
            path = os.path.join(root, filename)
            doc_type, unit = _tag_for_filename(filename)

            raw_docs = load_single_file(path)
            if not raw_docs:
                continue

            chunks = splitter.split_documents(raw_docs)
            for chunk in chunks:
                chunk.metadata["source"] = filename
                chunk.metadata["subject"] = subject
                chunk.metadata["doc_type"] = doc_type
                chunk.metadata["unit"] = unit
            all_chunks.extend(chunks)

            print(f"  Indexed {filename}  ->  subject={subject}, doc_type={doc_type}, "
                  f"unit={unit}, chunks={len(chunks)}")

    if not found_any:
        print(f"  No .pdf/.txt/.docx files found under {data_dir}")

    return all_chunks


if __name__ == "__main__":
    print("=== Document Loader Test ===\n")
    chunks = load_documents()
    print(f"\nTotal chunks loaded: {len(chunks)}")
    print("Subjects found:", list_subjects())
    if chunks:
        print("\nSample chunk metadata:", chunks[0].metadata)
        print("Sample chunk text:\n", chunks[0].page_content[:300])