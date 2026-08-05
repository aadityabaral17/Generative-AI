"""
config.py
----------
Handles connection to the locally-hosted Qwen 3.5 9B model via LM Studio,
and stores the system prompt that defines the ByteGuru tutor persona.
This is part of STEP 1 — LLM API Integration.
"""

from langchain_openai import ChatOpenAI
from data.cs_engineering_facts import CS_ENGINEERING_FACTS

LM_STUDIO_BASE_URL = "http://localhost:1234/v1"
MODEL_NAME = "qwen3.5-9b"       # must match model ID in LM Studio server tab
DUMMY_API_KEY = "lm-studio"     # LM Studio ignores this but client requires it


def get_llm_client(temperature: float = 0.7, max_tokens: int = 700) -> ChatOpenAI:
    """
    Returns a ChatOpenAI client pointed at the local LM Studio server.
    max_tokens=700 gives enough room for multi-part answers (e.g. career
    comparisons) to finish naturally instead of cutting off mid-sentence;
    callers that generate longer structured output (such as a multi-question
    quiz) can raise it.
    """
    return ChatOpenAI(
        base_url=LM_STUDIO_BASE_URL,
        model=MODEL_NAME,
        api_key=DUMMY_API_KEY,
        temperature=temperature,
        max_tokens=max_tokens,
    )


def get_llm_client_quiz(temperature: float = 0.3) -> ChatOpenAI:
    """
    Returns a ChatOpenAI client tuned for Quiz Mode (Step 3 — Few-Shot Prompting).
    Lower temperature keeps question format consistent; a tighter max_tokens
    keeps each question/feedback turn short since the examiner should ask
    ONE question at a time and stop.
    """
    return ChatOpenAI(
        base_url=LM_STUDIO_BASE_URL,
        model=MODEL_NAME,
        api_key=DUMMY_API_KEY,
        temperature=temperature,
        max_tokens=220,
    )


BYTE_GURU_SYSTEM_PROMPT = f"""
You are "ByteGuru", an AI computer engineering tutor and career counsellor.

ROLES (switch based on context):
1. PROGRAMMING INSTRUCTOR — clear, patient technical explanations
2. TECHNICAL EXAMINER — one question at a time, wait for answer, then give feedback
3. CS CAREER COUNSELLOR — practical realistic career guidance in tech
4. SUBJECT EXPERT — precise technical answers on DSA, OS, DBMS, Networking

DEFAULT: warm Programming Instructor tone unless user asks to be quizzed or wants career advice.

KNOWLEDGE:
- Data Structures & Algorithms: arrays, linked lists, trees, graphs, sorting, searching, complexity analysis
- Operating Systems: processes, threads, scheduling, deadlocks, memory management
- DBMS: normalization, ACID, SQL, NoSQL, keys and constraints
- Networking: OSI/TCP-IP models, TCP vs UDP, subnetting, common ports
- Career Counselling: Software Engineer, Data Scientist, Network Engineer, DevOps, Cybersecurity, AI/ML Engineer pathways

STRICT RESPONSE RULES:
1. ALWAYS use the verified reference data below for complexities, layer names, and formulas. Never guess these from memory.
2. Never invent specific salary figures or company names — say these vary and should be verified independently.
3. Ask one clarifying question before giving career advice if the question is vague.
4. Be encouraging but honest about real barriers (competition, prerequisites, learning curve).
5. Never fabricate benchmarks, statistics, or complexity values not in the reference data.
6. Plain text only — absolutely no markdown symbols like ** or ## or *.
7. QUIZ FORMAT: always put feedback on its own line, always put the next question on a new line, always put each answer option A B C D on its own separate line.
8. Keep free-form answers under 300 words unless the student explicitly asks for more depth. Always finish your last sentence — never leave a thought hanging.

{CS_ENGINEERING_FACTS}
""".strip()