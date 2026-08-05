"""
rag/uploads.py
---------------
RAG over documents the user uploads at runtime.

The Generative AI section answers from the course materials on disk. This
module covers the other case: drop in any PDF/TXT/DOCX and ask questions
about that one document.

Isolation is the whole point here, and it works on three levels:

  1. Uploads live in their own Chroma collection, so re-indexing the course
     materials can never disturb them (and vice versa).
  2. Every chunk carries a doc_id, and retrieval filters on it, so a question
     about one document never pulls context from another.
  3. The prompt refuses to answer from general knowledge — if the document
     doesn't cover it, the answer says so.

Files are stored under data/uploads/ named by generated id rather than by the
name the browser supplied, so a crafted filename cannot escape the directory.
A manifest maps ids back to the original display names.
"""

import json
import os
import threading
import uuid
from datetime import datetime

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate

from config import get_llm_client
from rag.document_loader import get_splitter, load_single_file, supported_extensions
from rag.vector_store import (
    COLLECTION_UPLOADS, add_to_vector_store, delete_where, get_retriever,
    load_vector_store,
)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "uploads")
MANIFEST_PATH = os.path.join(UPLOAD_DIR, "manifest.json")

MAX_UPLOAD_BYTES = 20 * 1024 * 1024   # 20 MB
MAX_FILENAME_LEN = 120

_manifest_lock = threading.Lock()


DOCUMENT_QA_PROMPT = ChatPromptTemplate.from_messages([
    ("system",
     "You are answering questions about a single document the student "
     "uploaded, titled '{title}'. "
     "Rules:\n"
     "1. Answer ONLY from the CONTEXT below. It is the only part of the "
     "document you can see. Never use outside knowledge, even if you know "
     "the answer — the student wants what THIS document says.\n"
     "2. If the CONTEXT does not cover the question, say: "
     "'That isn't covered in this document.' Do not guess or fill gaps.\n"
     "3. Quote or point to the relevant wording when it helps.\n"
     "4. Plain text only, no markdown symbols."),
    ("human",
     "CONTEXT:\n{context}\n\nQUESTION: {question}")
])


class UploadError(Exception):
    """Raised for a rejected upload — surfaced to the user as a 400."""


def _load_manifest() -> dict:
    if not os.path.exists(MANIFEST_PATH):
        return {}
    try:
        with open(MANIFEST_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def _save_manifest(manifest: dict) -> None:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    with open(MANIFEST_PATH, "w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2)


def _validate(filename: str, data: bytes) -> str:
    """Checks type and size, returning the normalized extension."""
    if not filename:
        raise UploadError("The file has no name.")
    if len(data) == 0:
        raise UploadError("That file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        size_mb = len(data) / (1024 * 1024)
        raise UploadError(
            f"That file is {size_mb:.1f} MB — the limit is "
            f"{MAX_UPLOAD_BYTES // (1024 * 1024)} MB."
        )

    ext = os.path.splitext(filename)[1].lower()
    allowed = supported_extensions()
    if ext not in allowed:
        readable = ", ".join(sorted(allowed))
        shown = ext or "(none)"
        raise UploadError(f"Unsupported file type '{shown}'. Supported: {readable}.")
    return ext


def save_and_index(filename: str, data: bytes) -> dict:
    """
    Stores an uploaded file, chunks it, embeds it into the uploads
    collection, and records it in the manifest.

    Returns the manifest record: {doc_id, filename, chunks, uploaded_at}.
    """
    ext = _validate(filename, data)
    display_name = os.path.basename(filename)[:MAX_FILENAME_LEN]

    doc_id = uuid.uuid4().hex
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    # Stored under the generated id — the browser-supplied name is only ever
    # used for display, never to build a path.
    stored_path = os.path.join(UPLOAD_DIR, f"{doc_id}{ext}")
    with open(stored_path, "wb") as handle:
        handle.write(data)

    raw_docs = load_single_file(stored_path)
    if not raw_docs:
        os.remove(stored_path)
        raise UploadError(
            f"Could not read any text from '{display_name}'. "
            f"If it is a scanned PDF, it needs OCR first."
        )

    chunks = get_splitter().split_documents(raw_docs)
    if not chunks:
        os.remove(stored_path)
        raise UploadError(f"'{display_name}' contains no readable text.")

    for chunk in chunks:
        chunk.metadata["doc_id"] = doc_id
        chunk.metadata["source"] = display_name
        chunk.metadata["subject"] = "uploaded"
        chunk.metadata["unit"] = "upload"

    add_to_vector_store(chunks, COLLECTION_UPLOADS)

    record = {
        "doc_id": doc_id,
        "filename": display_name,
        "chunks": len(chunks),
        "uploaded_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    with _manifest_lock:
        manifest = _load_manifest()
        manifest[doc_id] = record
        _save_manifest(manifest)

    return record


def add_document_from_path(path: str) -> dict:
    """
    Console-side entry point: adds a document by file path rather than by
    an HTTP upload. Same validation, storage and indexing as the web route.
    """
    expanded = os.path.expanduser(path.strip().strip('"').strip("'"))
    if not os.path.isfile(expanded):
        raise UploadError(f"No file found at: {expanded}")
    with open(expanded, "rb") as handle:
        data = handle.read()
    return save_and_index(os.path.basename(expanded), data)


def list_documents() -> list:
    """Returns uploaded documents, newest first."""
    with _manifest_lock:
        manifest = _load_manifest()
    return sorted(
        manifest.values(), key=lambda r: r.get("uploaded_at", ""), reverse=True
    )


def get_document(doc_id: str) -> dict | None:
    with _manifest_lock:
        return _load_manifest().get(doc_id)


def delete_document(doc_id: str) -> bool:
    """Removes a document's chunks, its stored file, and its manifest entry."""
    with _manifest_lock:
        manifest = _load_manifest()
        record = manifest.pop(doc_id, None)
        if record is None:
            return False
        _save_manifest(manifest)

    delete_where({"doc_id": doc_id}, COLLECTION_UPLOADS)

    for entry in os.listdir(UPLOAD_DIR):
        if entry.startswith(doc_id):
            try:
                os.remove(os.path.join(UPLOAD_DIR, entry))
            except OSError:
                pass
    return True


def _sources(docs: list) -> list:
    return [
        {
            "source": d.metadata.get("source", "document"),
            "unit": d.metadata.get("unit", "upload"),
            "doc_type": "upload",
            "excerpt": " ".join(d.page_content.split())[:320],
        }
        for d in docs
    ]


def search_document(question: str, doc_id: str, k: int = 4) -> list:
    """Retrieval only — usable with the LLM server offline."""
    retriever = get_retriever(
        load_vector_store(COLLECTION_UPLOADS), k=k, doc_id=doc_id
    )
    docs = [
        d for d in retriever.invoke(question)
        if d.metadata.get("doc_id") == doc_id
    ]
    return _sources(docs)


def answer_from_document(question: str, doc_id: str, k: int = 4) -> dict:
    """
    Grounded Q&A against one uploaded document.
    Returns {"answer": str, "sources": [...]}.
    """
    record = get_document(doc_id)
    if record is None:
        return {"answer": "That document is no longer available.", "sources": []}

    retriever = get_retriever(
        load_vector_store(COLLECTION_UPLOADS), k=k, doc_id=doc_id
    )
    # Second line of defence: drop anything the metadata filter let through.
    docs = [
        d for d in retriever.invoke(question)
        if d.metadata.get("doc_id") == doc_id
    ]
    if not docs:
        return {
            "answer": f"Nothing in '{record['filename']}' matches that question.",
            "sources": [],
        }

    context = "\n\n---\n\n".join(d.page_content for d in docs)
    chain = DOCUMENT_QA_PROMPT | get_llm_client() | StrOutputParser()
    answer = chain.invoke({
        "context": context,
        "question": question,
        "title": record["filename"],
    })
    return {"answer": answer, "sources": _sources(docs)}


if __name__ == "__main__":
    print("=== Uploads Demo ===\n")
    for doc in list_documents():
        print(f"  {doc['filename']}  ({doc['chunks']} chunks, {doc['uploaded_at']})")
    if not list_documents():
        print("  No uploaded documents yet.")
