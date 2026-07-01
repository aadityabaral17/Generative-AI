"""
prompts/cot.py
---------------
STEP 4 — Chain-of-Thought Prompting
Forces the model to reason step-by-step before giving
the final answer. Used for CS math, complexity, and logic problems.
"""

from config import get_llm_client


def solve_problem(question: str) -> str:
    """
    Chain-of-Thought: solve a computer engineering problem step by step.
    Prompt explicitly asks for reasoning before final answer.
    """
    llm = get_llm_client()
    prompt = (
        f"You are a computer engineering instructor solving a problem for a student.\n"
        f"Think through this step by step before giving the final answer.\n"
        f"Show each reasoning step clearly labeled.\n\n"
        f"Problem: {question}\n\n"
        f"Format:\n"
        f"STEP 1: [first reasoning step]\n"
        f"STEP 2: [second reasoning step]\n"
        f"STEP 3: [continue as needed]\n"
        f"FINAL ANSWER: [clear conclusion]\n\n"
        f"Plain text only. No markdown symbols."
    )
    return llm.invoke(prompt).content


def trace_execution(code_snippet: str) -> str:
    """
    Chain-of-Thought: trace a short piece of code or algorithm line by line.
    Each line/operation traced as a separate reasoning step.
    """
    llm = get_llm_client()
    prompt = (
        f"Trace this code step by step, explaining what happens at each line:\n\n"
        f"CODE:\n{code_snippet}\n\n"
        f"Go through each line or operation one by one:\n"
        f"STEP 1: [line/operation] — [state change / what it does]\n"
        f"STEP 2: [line/operation] — [state change / what it does]\n"
        f"... continue for all lines ...\n"
        f"OUTPUT: final output or return value\n\n"
        f"Plain text only. No markdown symbols."
    )
    return llm.invoke(prompt).content


if __name__ == "__main__":
    print("=== STEP 4: Chain-of-Thought Prompting Demo ===\n")

    print("--- COMPLEXITY PROBLEM SOLVING ---")
    print(solve_problem(
        "A function has a for loop from 0 to n, and inside it a nested "
        "for loop from 0 to n. Inside the nested loop is a single constant "
        "time operation. What is the time complexity, and why?"
    ))

    print("\n--- CODE EXECUTION TRACE ---")
    print(trace_execution(
        "def factorial(n):\n"
        "    if n == 0:\n"
        "        return 1\n"
        "    return n * factorial(n - 1)\n\n"
        "print(factorial(4))"
    ))
