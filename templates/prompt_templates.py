"""
templates/prompt_templates.py
------------------------------
STEP 6 — Prompt Templates
Reusable LangChain ChatPromptTemplate objects with
dynamic variable substitution. Used by all other modules.
"""

from langchain_core.prompts import ChatPromptTemplate


# ── Explanation template ──────────────────────────────────────
EXPLANATION_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system",
     "You are ByteGuru, a computer engineering tutor. "
     "Plain text only, no markdown symbols."),
    ("human",
     "Explain {topic} clearly for a {level} student.\n"
     "Cover: what it is, why it matters, one key fact.\n"
     "Max 120 words.")
])


# ── Quiz generation template ──────────────────────────────────
QUIZ_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system",
     "You are a computer engineering examiner. "
     "Plain text only, no markdown symbols."),
    ("human",
     "Generate {num_questions} multiple choice questions about {topic}.\n"
     "Difficulty: {difficulty}\n"
     "Format each question exactly like this:\n"
     "Q: question text\n"
     "A) option\n"
     "B) option\n"
     "C) option\n"
     "D) option\n"
     "Correct: X\n"
     "Explanation: one sentence\n")
])


# ── Revision notes template ───────────────────────────────────
REVISION_NOTES_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system",
     "You are ByteGuru, a computer engineering tutor. "
     "Plain text only, no markdown symbols."),
    ("human",
     "Create concise revision notes for: {topic}\n"
     "Target exam: {exam_type}\n"
     "Format:\n"
     "KEY DEFINITIONS: (3 bullet points)\n"
     "IMPORTANT FACTS: (3 bullet points)\n"
     "COMMON EXAM TRAPS: (2 bullet points)\n"
     "REMEMBER: one sentence summary\n"
     "Max 200 words.")
])


# ── Study plan template ───────────────────────────────────────
STUDY_PLAN_TEMPLATE = ChatPromptTemplate.from_messages([
    ("system",
     "You are a computer engineering study coach. "
     "Plain text only, no markdown symbols."),
    ("human",
     "Create a {duration} study plan for: {subjects}\n"
     "Student level: {level}\n"
     "Daily study time available: {daily_hours} hours\n"
     "Format as a day-by-day schedule with specific topics per day.\n"
     "Max 200 words.")
])


def run_explanation(llm, topic: str, level: str = "beginner") -> str:
    """Fill and run the explanation template."""
    chain = EXPLANATION_TEMPLATE | llm
    return chain.invoke({"topic": topic, "level": level}).content


def run_quiz(llm, topic: str, num_questions: int = 3,
             difficulty: str = "intermediate") -> str:
    """Fill and run the quiz generation template."""
    chain = QUIZ_TEMPLATE | llm
    return chain.invoke({
        "topic": topic,
        "num_questions": num_questions,
        "difficulty": difficulty
    }).content


def run_revision_notes(llm, topic: str,
                       exam_type: str = "Semester Exam") -> str:
    """Fill and run the revision notes template."""
    chain = REVISION_NOTES_TEMPLATE | llm
    return chain.invoke({"topic": topic, "exam_type": exam_type}).content


def run_study_plan(llm, subjects: str, duration: str = "1 week",
                   level: str = "beginner", daily_hours: int = 2) -> str:
    """Fill and run the study plan template."""
    chain = STUDY_PLAN_TEMPLATE | llm
    return chain.invoke({
        "subjects": subjects,
        "duration": duration,
        "level": level,
        "daily_hours": daily_hours
    }).content


if __name__ == "__main__":
    from config import get_llm_client
    llm = get_llm_client()

    print("=== STEP 6: Prompt Templates Demo ===\n")

    print("--- EXPLANATION TEMPLATE ---")
    print(run_explanation(llm, "Binary Search Trees", level="beginner"))

    print("\n--- QUIZ TEMPLATE ---")
    print(run_quiz(llm, "Operating System scheduling", num_questions=2,
                   difficulty="intermediate"))

    print("\n--- REVISION NOTES TEMPLATE ---")
    print(run_revision_notes(llm, "Database Normalization", exam_type="Semester Exam"))

    print("\n--- STUDY PLAN TEMPLATE ---")
    print(run_study_plan(llm, "Data Structures and Operating Systems",
                         duration="3 days", daily_hours=2))
