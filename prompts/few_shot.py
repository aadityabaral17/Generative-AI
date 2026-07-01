"""
prompts/few_shot.py
--------------------
STEP 3 — Few-Shot Prompting
Uses 2-3 worked examples inside the prompt so the model
copies the exact output format every time.
"""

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
