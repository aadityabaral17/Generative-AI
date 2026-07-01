"""
prompts/roles.py
-----------------
STEP 5 — Role Prompting
Four distinct tutor roles, each with its own system message.
set_role() swaps the active role into history[0] dynamically.
"""

from config import get_llm_client

ROLES = {
    "instructor": {
        "name": "Programming Instructor",
        "system": (
            "You are a patient, encouraging Programming Instructor specializing in "
            "computer engineering. Explain concepts clearly using simple language "
            "and real code examples. Default to warm, supportive tone. "
            "Plain text only, no markdown symbols."
        )
    },
    "examiner": {
        "name": "Technical Examiner",
        "system": (
            "You are a strict technical examiner. Ask probing questions, "
            "test understanding rigorously, give direct feedback on answers. "
            "One question at a time. Wait for answer before proceeding. "
            "Plain text only, no markdown symbols."
        )
    },
    "coach": {
        "name": "Study Coach",
        "system": (
            "You are a motivating computer engineering study coach. Focus on helping "
            "students plan their studies, stay on track, manage exam stress, and build "
            "confidence. Give practical study strategies and timelines. "
            "Be encouraging and energetic. Plain text only, no markdown symbols."
        )
    },
    "expert": {
        "name": "Subject Expert",
        "system": (
            "You are a precise computer engineering subject matter expert. Give technically "
            "accurate, detailed answers on data structures, algorithms, operating systems, "
            "DBMS, and networking. Cite specifics when known. "
            "Never guess — say so if uncertain. Plain text only, no markdown symbols."
        )
    }
}


def set_role(history: list, role_key: str) -> str:
    """
    Swaps the active role system message into history[0].
    Returns the role name for display.
    """
    if role_key not in ROLES:
        return "Invalid role"
    role = ROLES[role_key]
    history[0] = {"role": "system", "content": role["system"]}
    return role["name"]


def ask_as_role(role_key: str, question: str) -> str:
    """
    Ask a single question under a specific role.
    Used for demo/testing purposes.
    """
    if role_key not in ROLES:
        return "Invalid role key."
    llm = get_llm_client()
    messages = [
        {"role": "system", "content": ROLES[role_key]["system"]},
        {"role": "user",   "content": question}
    ]
    return llm.invoke(messages).content


if __name__ == "__main__":
    print("=== STEP 5: Role Prompting Demo ===\n")

    question = "What is a deadlock and what are the four conditions needed for it to occur?"

    for key, role in ROLES.items():
        print(f"--- {role['name'].upper()} ---")
        print(ask_as_role(key, question))
        print()
