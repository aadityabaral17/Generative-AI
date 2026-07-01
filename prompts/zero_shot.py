"""
prompts/zero_shot.py
---------------------
STEP 2 — Zero-Shot Prompting
Generates explanations, summaries, and simplifications
with NO examples in the prompt — just direct instructions.
"""

from config import get_llm_client


def explain_topic(topic: str) -> str:
    """
    Zero-shot: explain a computer engineering topic clearly.
    No examples given — model relies purely on instruction.
    """
    llm = get_llm_client()
    prompt = (
        f"You are a computer engineering tutor.\n"
        f"Explain the following topic clearly for a student:\n\n"
        f"Topic: {topic}\n\n"
        f"Cover: what it is, why it matters, and one key fact.\n"
        f"Plain text only. Max 120 words."
    )
    return llm.invoke(prompt).content


def summarize_material(text: str) -> str:
    """
    Zero-shot: summarize study material into bullet points.
    No examples — direct summarization instruction.
    """
    llm = get_llm_client()
    prompt = (
        f"Summarize the following study material into "
        f"5 concise exam-relevant bullet points.\n"
        f"Plain text only. No markdown symbols.\n\n"
        f"Material:\n{text}"
    )
    return llm.invoke(prompt).content


def simplify_concept(concept: str) -> str:
    """
    Zero-shot: simplify a complex CS concept for a beginner.
    Uses analogy if helpful — no examples given.
    """
    llm = get_llm_client()
    prompt = (
        f"Simplify this computer engineering concept so a first-year "
        f"student can understand it. Use a simple analogy if it helps.\n\n"
        f"Concept: {concept}\n\n"
        f"Plain text only. Max 100 words."
    )
    return llm.invoke(prompt).content


if __name__ == "__main__":
    print("=== STEP 2: Zero-Shot Prompting Demo ===\n")

    print("--- EXPLAIN ---")
    print(explain_topic("Binary Search Tree"))

    print("\n--- SUMMARIZE ---")
    sample = (
        "A hash table stores key-value pairs using a hash function to "
        "compute an index into an array of buckets. This gives average "
        "case O(1) lookup, insert, and delete. Collisions, where two keys "
        "hash to the same index, are handled using chaining (linked lists "
        "at each bucket) or open addressing (probing for the next free slot)."
    )
    print(summarize_material(sample))

    print("\n--- SIMPLIFY ---")
    print(simplify_concept("hash table collision handling"))
