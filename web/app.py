"""
web/app.py
-----------
FastAPI layer over the ByteGuru tutor modules.

This is a thin transport wrapper — every route delegates to the same
functions the console app (main.py) calls, so the two interfaces can never
drift apart. Route groups map one-to-one onto the lab workflow steps:

    Step 1  LLM API integration      POST /api/chat          (SSE stream)
    Step 2  Zero-shot prompting      POST /api/explain
    Step 3  Few-shot prompting       POST /api/quiz
    Step 4  Chain-of-thought         POST /api/solve
    Step 5  Role prompting           POST /api/chat {role}
    Step 6  Prompt templates         POST /api/template
    Step 7  LangChain chains         POST /api/pipeline
    Step 8  Memory system            GET|POST /api/profile
    Step 9  Agents & tools           POST /api/agent
    Step 10 Final integration        this app + the static frontend
    RAG     Generative AI section    /api/genai/*

Run it either way — both start the same server on http://localhost:8000:

    python web/app.py                       (or the Run button in VS Code)
    uvicorn web.app:app --reload --port 8000
"""

import json
import os
import sys
import threading
import urllib.error
import urllib.request
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from config import (                                          # noqa: E402
    BYTE_GURU_SYSTEM_PROMPT, LM_STUDIO_BASE_URL, MODEL_NAME,
    get_llm_client, get_llm_client_quiz,
)
from agents.agent import run_agent_verbose                    # noqa: E402
from chains.topic_pipeline import run_pipeline                # noqa: E402
from memory.chat_store import (                               # noqa: E402
    get_messages, load_sessions, save_sessions,
)
from memory.memory_store import (                             # noqa: E402
    add_topic, get_greeting, load_profile, save_profile,
)
from prompts.cot import solve_problem, trace_execution        # noqa: E402
from prompts.few_shot import generate_quiz, generate_quiz_items  # noqa: E402
from prompts.roles import ROLES                               # noqa: E402
from prompts.zero_shot import explain_topic, simplify_concept, summarize_material  # noqa: E402
from rag.rag_engine import (                                  # noqa: E402
    GENERATIVE_AI_SUBJECT, check_syllabus_coverage, generate_unit_notes,
    get_syllabus_outline, index_materials, retrieve_sources, strict_subject_query,
)
from rag.uploads import (                                     # noqa: E402
    UploadError, answer_from_document, delete_document, list_documents,
    save_and_index, search_document,
)
from rag.vector_store import get_embeddings                   # noqa: E402
from templates.prompt_templates import (                      # noqa: E402
    run_explanation, run_quiz, run_revision_notes, run_study_plan,
)

STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

OFFLINE_HINT = (
    f"Could not reach the language model at {LM_STUDIO_BASE_URL}. "
    f"Start LM Studio, load {MODEL_NAME}, and start its local server."
)

@asynccontextmanager
async def lifespan(_app: FastAPI):
    """
    Loads the sentence-transformers model in the background at boot. Without
    this the first RAG request pays a ~7s penalty while the model loads.
    """
    threading.Thread(target=get_embeddings, daemon=True).start()
    yield


# Swagger lives at /api/swagger, not the default /api/docs — that path is the
# uploaded-documents endpoint and the docs route would shadow it.
app = FastAPI(
    title="ByteGuru",
    docs_url="/api/swagger",
    redoc_url=None,
    lifespan=lifespan,
)


# ─────────────────────────────────────────────
# Session history (Step 1 — session-based conversation history)
# ─────────────────────────────────────────────
# Kept in memory, keyed by a browser-generated session id. Bounded so a long
# session can't grow the prompt past the model's context window.
MAX_TURNS = 24

# Restored from disk at import so a server restart doesn't lose the
# conversation; persisted again after every completed assistant turn.
_sessions: dict[str, list] = load_sessions()
_sessions_lock = threading.Lock()


def _get_history(session_id: str, role_key: str) -> list:
    """
    Returns the message history for a session, with history[0] set to the
    active role's system prompt — this is Step 5's role switching, applied
    the same way prompts.roles.set_role() does it for the console app.
    """
    system = ROLES.get(role_key, {}).get("system", BYTE_GURU_SYSTEM_PROMPT)
    message = {"role": "system", "content": system}
    with _sessions_lock:
        history = _sessions.setdefault(session_id, [])
        # Sessions restored from disk have no system message (it isn't
        # persisted), so insert rather than overwrite — assigning to
        # history[0] unconditionally would eat the first user turn.
        if history and history[0].get("role") == "system":
            history[0] = message
        else:
            history.insert(0, message)
        return history


def _trim(history: list) -> None:
    """Drops the oldest exchanges, always preserving the system message."""
    if len(history) > MAX_TURNS + 1:
        del history[1:len(history) - MAX_TURNS]


def _run(fn, *args, **kwargs):
    """
    Calls into an LLM-backed module, converting connection failures into a
    503 with an actionable message instead of a bare stack trace.
    """
    try:
        return fn(*args, **kwargs)
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"{OFFLINE_HINT}\n\n[{exc}]")


# ─────────────────────────────────────────────
# Request models
# ─────────────────────────────────────────────
class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: str = "default"
    role: str = "instructor"


class SessionRequest(BaseModel):
    session_id: str = "default"


class TopicRequest(BaseModel):
    topic: str = Field(min_length=1)


class TextRequest(BaseModel):
    text: str = Field(min_length=1)


class SolveRequest(BaseModel):
    problem: str = Field(min_length=1)


class CodeRequest(BaseModel):
    code: str = Field(min_length=1)


class QuizRequest(BaseModel):
    topic: str = Field(min_length=1)
    num_questions: int = Field(default=3, ge=1, le=10)
    difficulty: str = "intermediate"


class TemplateRequest(BaseModel):
    kind: str
    topic: str = ""
    level: str = "beginner"
    difficulty: str = "intermediate"
    num_questions: int = Field(default=3, ge=1, le=10)
    exam_type: str = "Semester Exam"
    subjects: str = ""
    duration: str = "1 week"
    daily_hours: int = Field(default=2, ge=1, le=12)


class AgentRequest(BaseModel):
    request: str = Field(min_length=1)


class ProfileRequest(BaseModel):
    name: str | None = None
    level: str | None = None
    preferred_role: str | None = None


class AskRequest(BaseModel):
    question: str = Field(min_length=1)
    unit: str | None = None
    k: int = Field(default=4, ge=1, le=10)


class UnitRequest(BaseModel):
    unit: str = Field(min_length=1)


# ─────────────────────────────────────────────
# System status
# ─────────────────────────────────────────────
def _probe_llm() -> dict:
    """
    Checks whether LM Studio is up and serving the configured model.

    LM Studio reports ids with a publisher prefix ("qwen/qwen3.5-9b") but
    accepts the bare name in requests, so the comparison ignores the prefix.
    """
    try:
        with urllib.request.urlopen(f"{LM_STUDIO_BASE_URL}/models", timeout=2.5) as resp:
            payload = json.loads(resp.read().decode())
        available = [m.get("id", "") for m in payload.get("data", [])]
        wanted = MODEL_NAME.rsplit("/", 1)[-1].lower()
        return {
            "online": True,
            "available_models": available,
            "model_loaded": any(m.rsplit("/", 1)[-1].lower() == wanted for m in available),
        }
    except (urllib.error.URLError, OSError, ValueError, json.JSONDecodeError):
        return {"online": False, "available_models": [], "model_loaded": False}


@app.get("/api/status")
def status():
    outline = get_syllabus_outline(GENERATIVE_AI_SUBJECT)
    return {
        "llm": _probe_llm(),
        "model": MODEL_NAME,
        "base_url": LM_STUDIO_BASE_URL,
        "indexed_chunks": outline["total_chunks"],
        "documents": len(outline["documents"]),
        "roles": {key: role["name"] for key, role in ROLES.items()},
    }


# ─────────────────────────────────────────────
# Step 1 + 5 — Chat with session history and role prompting
# ─────────────────────────────────────────────
@app.post("/api/chat")
def chat(req: ChatRequest):
    """
    Streams the reply token-by-token over SSE. The user turn is appended
    immediately; the assistant turn is committed only once the stream
    finishes cleanly, so a failed request doesn't poison the history.
    """
    history = _get_history(req.session_id, req.role)
    history.append({"role": "user", "content": req.message})
    _trim(history)
    messages = list(history)

    def event_stream():
        collected = []
        try:
            llm = get_llm_client()
            for chunk in llm.stream(messages):
                token = chunk.content
                if not token:
                    continue
                collected.append(token)
                yield f"data: {json.dumps({'token': token})}\n\n"
        except Exception as exc:
            with _sessions_lock:
                if history and history[-1]["role"] == "user":
                    history.pop()
            yield f"data: {json.dumps({'error': f'{OFFLINE_HINT} [{exc}]'})}\n\n"
            return

        reply = "".join(collected)
        with _sessions_lock:
            history.append({"role": "assistant", "content": reply})
            snapshot = dict(_sessions)
        save_sessions(snapshot)
        yield f"data: {json.dumps({'done': True})}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/api/chat/history")
def chat_history(session_id: str = Query(default="default")):
    """Replays a saved conversation so a page reload doesn't lose it."""
    with _sessions_lock:
        return {"messages": get_messages(_sessions, session_id)}


@app.post("/api/chat/reset")
def reset_chat(req: SessionRequest):
    with _sessions_lock:
        _sessions.pop(req.session_id, None)
        snapshot = dict(_sessions)
    save_sessions(snapshot)
    return {"ok": True}


# ─────────────────────────────────────────────
# Step 2 — Zero-shot prompting
# ─────────────────────────────────────────────
@app.post("/api/explain")
def explain(req: TopicRequest):
    return {"result": _run(explain_topic, req.topic)}


@app.post("/api/simplify")
def simplify(req: TopicRequest):
    return {"result": _run(simplify_concept, req.topic)}


@app.post("/api/summarize")
def summarize(req: TextRequest):
    return {"result": _run(summarize_material, req.text)}


# ─────────────────────────────────────────────
# Step 3 — Few-shot prompting
# ─────────────────────────────────────────────
@app.post("/api/quiz")
def quiz(req: QuizRequest):
    return {"result": _run(generate_quiz, req.topic, req.num_questions)}


@app.post("/api/quiz/game")
def quiz_game(req: QuizRequest):
    """
    Same few-shot prompt as /api/quiz, but parsed into structured questions
    so the interface can score answers one at a time.
    """
    items = _run(generate_quiz_items, req.topic, req.num_questions, req.difficulty)
    if not items:
        raise HTTPException(
            status_code=502,
            detail=("The model's quiz output could not be parsed into questions. "
                    "Try again, or use a narrower topic."),
        )
    return {"items": items, "topic": req.topic, "difficulty": req.difficulty}


# ─────────────────────────────────────────────
# Step 4 — Chain-of-thought reasoning
# ─────────────────────────────────────────────
@app.post("/api/solve")
def solve(req: SolveRequest):
    return {"result": _run(solve_problem, req.problem)}


@app.post("/api/trace")
def trace(req: CodeRequest):
    return {"result": _run(trace_execution, req.code)}


# ─────────────────────────────────────────────
# Step 6 — Prompt templates
# ─────────────────────────────────────────────
@app.post("/api/template")
def template(req: TemplateRequest):
    llm = get_llm_client()
    if req.kind == "explanation":
        result = _run(run_explanation, llm, req.topic, req.level)
    elif req.kind == "quiz":
        result = _run(run_quiz, llm, req.topic, req.num_questions, req.difficulty)
    elif req.kind == "notes":
        result = _run(run_revision_notes, llm, req.topic, req.exam_type)
    elif req.kind == "plan":
        result = _run(run_study_plan, llm, req.subjects, req.duration, req.daily_hours)
    else:
        raise HTTPException(status_code=400, detail=f"Unknown template kind: {req.kind}")
    return {"result": result}


# ─────────────────────────────────────────────
# Step 7 — LangChain sequential pipeline
# ─────────────────────────────────────────────
@app.post("/api/pipeline")
def pipeline(req: TopicRequest):
    result = _run(run_pipeline, req.topic)
    profile = load_profile()
    add_topic(profile, req.topic)
    save_profile(profile)
    return result


# ─────────────────────────────────────────────
# Step 8 — Memory system
# ─────────────────────────────────────────────
@app.get("/api/profile")
def get_profile():
    profile = load_profile()
    return {"profile": profile, "greeting": get_greeting(profile)}


@app.post("/api/profile")
def update_profile(req: ProfileRequest):
    profile = load_profile()
    for field in ("name", "level", "preferred_role"):
        value = getattr(req, field)
        if value:
            profile[field] = value
    save_profile(profile)
    return {"profile": profile, "greeting": get_greeting(profile)}


# ─────────────────────────────────────────────
# Step 9 — Agents & tools
# ─────────────────────────────────────────────
@app.post("/api/agent")
def agent(req: AgentRequest):
    return _run(run_agent_verbose, req.request)


# ─────────────────────────────────────────────
# RAG — Generative AI section (strictly the student's own documents)
# ─────────────────────────────────────────────
@app.get("/api/genai/outline")
def genai_outline():
    return get_syllabus_outline(GENERATIVE_AI_SUBJECT)


@app.get("/api/genai/coverage")
def genai_coverage():
    return {"result": check_syllabus_coverage(GENERATIVE_AI_SUBJECT)}


@app.post("/api/genai/ask")
def genai_ask(req: AskRequest):
    return _run(
        strict_subject_query, req.question, GENERATIVE_AI_SUBJECT,
        unit=req.unit, k=req.k,
    )


@app.post("/api/genai/search")
def genai_search(req: AskRequest):
    """Retrieval only — works with the LLM server offline."""
    return {
        "sources": retrieve_sources(
            req.question, GENERATIVE_AI_SUBJECT, unit=req.unit, k=req.k
        )
    }


@app.post("/api/genai/notes")
def genai_notes(req: UnitRequest):
    return {"result": _run(generate_unit_notes, req.unit, GENERATIVE_AI_SUBJECT)}


@app.post("/api/genai/reindex")
def genai_reindex():
    count = index_materials()
    return {
        "chunks": count,
        "outline": get_syllabus_outline(GENERATIVE_AI_SUBJECT, refresh=True),
    }


# ─────────────────────────────────────────────
# RAG — user-uploaded documents (ask one specific document)
# ─────────────────────────────────────────────
class DocumentAskRequest(BaseModel):
    question: str = Field(min_length=1)
    doc_id: str = Field(min_length=1)
    k: int = Field(default=4, ge=1, le=10)


@app.get("/api/docs")
def docs_list():
    return {"documents": list_documents()}


@app.post("/api/docs/upload")
def docs_upload(file: UploadFile = File(...)):
    """
    Accepts a PDF/TXT/DOCX, chunks and embeds it into the uploads collection.
    Embedding is local, so this works whether or not LM Studio is running.
    """
    try:
        data = file.file.read()
        return save_and_index(file.filename or "", data)
    except UploadError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    finally:
        file.file.close()


@app.delete("/api/docs/{doc_id}")
def docs_delete(doc_id: str):
    if not delete_document(doc_id):
        raise HTTPException(status_code=404, detail="No such document.")
    return {"ok": True}


@app.post("/api/docs/ask")
def docs_ask(req: DocumentAskRequest):
    return _run(answer_from_document, req.question, req.doc_id, req.k)


@app.post("/api/docs/search")
def docs_search(req: DocumentAskRequest):
    """Retrieval only — works with the LLM server offline."""
    return {"sources": search_document(req.question, req.doc_id, req.k)}


# ─────────────────────────────────────────────
# Static frontend
# ─────────────────────────────────────────────
@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))


app.mount("/", StaticFiles(directory=STATIC_DIR), name="static")


if __name__ == "__main__":
    # Lets the file be run directly — "python web/app.py", or VS Code's Run
    # button with this file open. Without this, running the file just imports
    # the module and exits without ever starting a server.
    import uvicorn

    PORT = int(os.environ.get("PORT", "8000"))
    print(f"\n  ByteGuru  ->  http://localhost:{PORT}\n")
    # Passed as an import string so --reload-style workers can re-import it.
    uvicorn.run("web.app:app", host="127.0.0.1", port=PORT, reload=False)
