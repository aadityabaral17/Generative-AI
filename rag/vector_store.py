"""
rag/vector_store.py
---------------------
STEP 11 (RAG Extension) — Vector Store
Embeds document chunks locally (sentence-transformers, runs on your M3 Pro,
no LM Studio dependency) and persists them in a local Chroma index so you
don't have to re-embed every time you start the app.

Qwen 3.5 9B via LM Studio is only used for GENERATION (in rag_engine.py).
Embeddings are handled separately and locally here — this is the standard
RAG split and keeps LM Studio free to just run the chat model.
"""

import os
import threading

from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

PERSIST_DIR = os.path.join(
    os.path.dirname(__file__), "..", "data", "chroma_db"
)

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

# Course materials and ad-hoc uploads live in separate collections so that
# re-indexing the syllabus can't disturb a user's uploaded documents.
COLLECTION_COURSE = "byteguru_course_materials"
COLLECTION_UPLOADS = "byteguru_uploads"

_embeddings = None
# The web server warms this up on a background thread while the first
# request may already be asking for it — without the lock both callers see
# None and the model gets loaded (and held in memory) twice.
_embeddings_lock = threading.Lock()


def get_embeddings() -> HuggingFaceEmbeddings:
    """
    Lazily loads the local embedding model (downloads once, ~90MB,
    then cached by HuggingFace locally). Reused across calls.
    """
    global _embeddings
    with _embeddings_lock:
        if _embeddings is None:
            print("  Loading local embedding model...")
            _embeddings = HuggingFaceEmbeddings(model_name=EMBEDDING_MODEL)
        return _embeddings


def build_vector_store(chunks: list,
                       collection_name: str = COLLECTION_COURSE) -> Chroma:
    """
    Rebuilds a collection from scratch and persists it to disk.

    The existing collection is dropped first: Chroma.from_documents() APPENDS
    to a collection that already exists, so without this every re-index would
    add a second copy of every chunk and retrieval would return duplicates.
    """
    embeddings = get_embeddings()
    os.makedirs(PERSIST_DIR, exist_ok=True)

    try:
        load_vector_store(collection_name).delete_collection()
    except Exception:
        # Nothing to drop on a first run — safe to continue.
        pass

    return Chroma.from_documents(
        documents=chunks,
        embedding=embeddings,
        persist_directory=PERSIST_DIR,
        collection_name=collection_name,
    )


def load_vector_store(collection_name: str = COLLECTION_COURSE) -> Chroma:
    """
    Loads an existing persisted Chroma collection without re-embedding.
    Returns an empty-but-valid store if none exists yet.
    """
    embeddings = get_embeddings()
    return Chroma(
        persist_directory=PERSIST_DIR,
        embedding_function=embeddings,
        collection_name=collection_name,
    )


def add_to_vector_store(chunks: list, collection_name: str) -> Chroma:
    """Appends chunks to a collection, leaving whatever is already there."""
    vectorstore = load_vector_store(collection_name)
    if chunks:
        vectorstore.add_documents(chunks)
    return vectorstore


def delete_where(where: dict, collection_name: str) -> int:
    """
    Removes every chunk matching a metadata filter. Looks the ids up first
    and deletes by id, which is the supported public path.
    Returns how many chunks were removed.
    """
    vectorstore = load_vector_store(collection_name)
    found = vectorstore.get(where=where)
    ids = found.get("ids", []) or []
    if ids:
        vectorstore.delete(ids=ids)
    return len(ids)


def index_exists() -> bool:
    """Checks whether a persisted index already exists on disk."""
    return os.path.isdir(PERSIST_DIR) and len(os.listdir(PERSIST_DIR)) > 0


def get_retriever(vectorstore: Chroma, k: int = 4, unit: str | None = None,
                   subject: str | None = None, doc_id: str | None = None):
    """
    Returns a retriever, optionally scoped by subject, unit and/or document
    via Chroma metadata filtering. Multiple scopes are combined with $and so
    results must match all of them — this is what makes "Generative AI" mode
    strictly incapable of pulling in other subjects' chunks, and what pins an
    uploaded-document question to that one document.
    """
    search_kwargs = {"k": k}

    conditions = [
        {key: value}
        for key, value in (("subject", subject), ("unit", unit), ("doc_id", doc_id))
        if value is not None
    ]

    if len(conditions) == 1:
        search_kwargs["filter"] = conditions[0]
    elif len(conditions) > 1:
        search_kwargs["filter"] = {"$and": conditions}

    return vectorstore.as_retriever(search_kwargs=search_kwargs)


if __name__ == "__main__":
    print("=== Vector Store Test ===\n")
    from document_loader import load_documents

    chunks = load_documents()
    if chunks:
        vs = build_vector_store(chunks)
        print(f"\nIndex built with {len(chunks)} chunks at {PERSIST_DIR}")
    else:
        print("No chunks to index — add files to data/course_materials/ first.")