"""
prompts/few_shot.py
--------------------
STEP 3 — Few-Shot Prompting
Uses 2-3 worked examples inside the prompt so the model
copies the exact output format every time.
"""

import re

from config import get_llm_client


# These are the "few shots" — example Q&A pairs shown to the model
FEW_SHOT_QUIZ_EXAMPLES = """
Example 1:
Topic: Data Structures
Q: What is the average case time complexity of searching in a hash table?
A) O(n)
B) O(log n)
C) O(1)
D) O(n^2)
Correct: C
Explanation: A well-implemented hash table gives O(1) average case search by directly computing the bucket index from the key's hash.

Example 2:
Topic: Operating Systems
Q: Which of these is NOT one of the four necessary conditions for deadlock?
A) Mutual Exclusion
B) Hold and Wait
C) Preemption
D) Circular Wait
Correct: C
Explanation: The actual condition is "No Preemption" — a resource cannot be forcibly taken from a process holding it. "Preemption" itself is the opposite condition.
"""


def generate_quiz(topic: str, num_questions: int = 3) -> str:
    """
    Few-shot: generate a structured CS quiz.
    Examples are embedded so output format is consistent every time.
    """
    llm = get_llm_client()
    prompt = (
        f"You are a computer engineering examiner. Generate {num_questions} "
        f"multiple choice questions about: {topic}\n\n"
        f"Study these examples carefully and follow the EXACT same format:\n\n"
        f"{FEW_SHOT_QUIZ_EXAMPLES}\n"
        f"Now generate {num_questions} questions about {topic} "
        f"in the exact same format as the examples above.\n"
        f"Plain text only. No markdown symbols."
    )
    return llm.invoke(prompt).content


# ─────────────────────────────────────────────
# Structured quiz — same few-shot prompt, parsed into records
# so the web interface can score answers interactively.
# ─────────────────────────────────────────────
QUESTION_RE = re.compile(r"^\s*Q\s*\d*\s*[:.)\-]\s*(.+)$", re.IGNORECASE)
OPTION_RE = re.compile(r"^\s*([A-D])\s*[).:\-]\s*(.+)$")
CORRECT_RE = re.compile(r"^\s*Correct\s*(?:answer)?\s*[:.\-]\s*\(?([A-D])\)?", re.IGNORECASE)
EXPLANATION_RE = re.compile(r"^\s*Explanation\s*[:.\-]\s*(.*)$", re.IGNORECASE)

# Any other "Label:" line — the model often tacks on "Topic: ..." or
# "Difficulty: ..." after the explanation. Without this, such lines get
# swallowed as a continuation of the explanation text.
LABEL_RE = re.compile(r"^[A-Z][A-Za-z ]{0,24}:\s")

OPTION_KEYS = ("A", "B", "C", "D")


def _clean(text: str) -> str:
    """Strips stray markdown the model sometimes emits despite instructions."""
    return re.sub(r"\*\*|\*|`|#{1,6}\s*", "", text).strip()


def _finalize(item: dict) -> dict | None:
    """
    Validates one parsed question. Returns None if it is unusable — a
    truncated or malformed block is dropped rather than shown to the student
    with a missing option or an answer that points nowhere.
    """
    if not item.get("question") or not item.get("answer"):
        return None
    options = item.get("options", {})
    if any(key not in options for key in OPTION_KEYS):
        return None
    if item["answer"] not in OPTION_KEYS:
        return None
    return {
        "question": item["question"],
        "options": [{"key": key, "text": options[key]} for key in OPTION_KEYS],
        "answer": item["answer"],
        "explanation": item.get("explanation", "").strip(),
    }


def parse_quiz(text: str) -> list:
    """
    Parses the few-shot quiz format into structured records:

        [{"question", "options": [{"key", "text"}], "answer", "explanation"}]

    Written to tolerate the small variations a local model produces —
    "Q1:" vs "Q:", "Correct: C" vs "Correct Answer - (C)", and explanations
    that wrap onto following lines.
    """
    items, current, in_explanation = [], None, False

    for raw_line in text.splitlines():
        line = _clean(raw_line)
        if not line:
            continue

        match = QUESTION_RE.match(line)
        if match:
            if current:
                finalized = _finalize(current)
                if finalized:
                    items.append(finalized)
            current = {"question": match.group(1).strip(), "options": {}}
            in_explanation = False
            continue

        if current is None:
            continue

        match = OPTION_RE.match(line)
        if match:
            current["options"][match.group(1).upper()] = match.group(2).strip()
            in_explanation = False
            continue

        match = CORRECT_RE.match(line)
        if match:
            current["answer"] = match.group(1).upper()
            in_explanation = False
            continue

        match = EXPLANATION_RE.match(line)
        if match:
            current["explanation"] = match.group(1).strip()
            in_explanation = True
            continue

        # Continuation of a wrapped explanation line — but a new "Label:"
        # line ends the explanation rather than extending it.
        if in_explanation:
            if LABEL_RE.match(line):
                in_explanation = False
                continue
            current["explanation"] = f"{current.get('explanation', '')} {line}".strip()

    if current:
        finalized = _finalize(current)
        if finalized:
            items.append(finalized)

    return items


def generate_quiz_items(topic: str, num_questions: int = 5,
                        difficulty: str = "intermediate") -> list:
    """
    Few-shot quiz generation, returned as structured records for the
    interactive quiz. Retries once at a lower temperature if the model's
    first attempt does not parse into any usable questions.

    max_tokens scales with the question count so a longer quiz does not get
    cut off mid-question (which would drop the last block in parsing).
    """
    prompt = (
        f"You are a computer engineering examiner. Generate exactly "
        f"{num_questions} {difficulty} multiple choice questions about: {topic}\n\n"
        f"Study these examples carefully and follow the EXACT same format:\n\n"
        f"{FEW_SHOT_QUIZ_EXAMPLES}\n"
        f"Now generate {num_questions} questions about {topic}.\n"
        f"Rules:\n"
        f"- Every question needs exactly four options labelled A) B) C) D)\n"
        f"- Every question needs a 'Correct:' line with a single letter\n"
        f"- Every question needs a one-sentence 'Explanation:' line\n"
        f"- Plain text only. No markdown symbols."
    )
    budget = max(700, 260 * num_questions)

    for temperature in (0.7, 0.3):
        llm = get_llm_client(temperature=temperature, max_tokens=budget)
        items = parse_quiz(llm.invoke(prompt).content)
        if items:
            return items[:num_questions]

    return []


def compare_careers(career1: str, career2: str) -> str:
    """
    Few-shot: compare two CS careers using a consistent format.
    Example comparison shown so output structure is always the same.
    """
    llm = get_llm_client()
    few_shot_example = """
Example comparison:
Career 1: Software Engineer
Career 2: Data Scientist

TRAINING TIME: SWE — bachelor's + portfolio/projects | DS — bachelor's, often + stats/ML depth
COST: SWE — moderate (self-teaching viable) | DS — moderate to high (often needs further study)
SALARY: SWE — high, broad demand | DS — high, narrower but growing demand
CHALLENGE: SWE — system design, DSA interviews | DS — stats/math depth, messy real-world data
BEST FOR: Those who like building systems | Those who like extracting insight from data
VERDICT: SWE for broad, stable demand. DS if you enjoy math and experimentation.
"""
    prompt = (
        f"Compare these two computer engineering careers for a student.\n"
        f"Follow the EXACT format of the example below:\n\n"
        f"{few_shot_example}\n"
        f"Now compare:\n"
        f"Career 1: {career1}\n"
        f"Career 2: {career2}\n\n"
        f"Plain text only. No markdown symbols."
    )
    return llm.invoke(prompt).content


if __name__ == "__main__":
    print("=== STEP 3: Few-Shot Prompting Demo ===\n")

    print("--- QUIZ GENERATION ---")
    print(generate_quiz("Sorting algorithm complexity", num_questions=2))

    print("\n--- CAREER COMPARISON ---")
    print(compare_careers("Network Engineer", "Cybersecurity Analyst"))
