"""
chains/topic_pipeline.py
-------------------------
STEP 7 — LangChain Chains
LCEL sequential pipeline: Topic → Explanation → Notes → Quiz
Each stage output feeds the next stage input.
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from config import get_llm_client


def build_pipeline(llm):
    """
    Builds and returns the full Topic → Explanation → Notes → Quiz chain.
    Uses LCEL pipe (|) operator to connect stages.
    """
    parser = StrOutputParser()

    # Stage 1: Generate explanation of the topic
    explain_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are ByteGuru, a computer engineering tutor. Plain text only."),
        ("human",
         "Explain this computer engineering topic clearly in 100 words max: {topic}")
    ])

    # Stage 2: Convert explanation into revision notes
    notes_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are ByteGuru, a computer engineering tutor. Plain text only."),
        ("human",
         "Convert this explanation into 5 bullet-point revision notes:\n\n"
         "{explanation}")
    ])

    # Stage 3: Generate a quiz based on the notes
    quiz_prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a computer engineering examiner. Plain text only."),
        ("human",
         "Based on these revision notes, generate 2 multiple choice questions.\n"
         "Format: Q: / A) / B) / C) / D) / Correct: / Explanation:\n\n"
         "Notes:\n{notes}")
    ])

    # Build each individual chain
    explain_chain = explain_prompt | llm | parser
    notes_chain   = notes_prompt   | llm | parser
    quiz_chain    = quiz_prompt    | llm | parser

    return explain_chain, notes_chain, quiz_chain


def run_pipeline(topic: str) -> dict:
    """
    Runs the full pipeline for a given topic.
    Returns dict with explanation, notes, and quiz.
    """
    llm = get_llm_client()
    explain_chain, notes_chain, quiz_chain = build_pipeline(llm)

    print(f"  Running pipeline for: {topic}")
    print("  Stage 1: Generating explanation...")
    explanation = explain_chain.invoke({"topic": topic})

    print("  Stage 2: Generating revision notes...")
    notes = notes_chain.invoke({"explanation": explanation})

    print("  Stage 3: Generating quiz...")
    quiz = quiz_chain.invoke({"notes": notes})

    return {
        "topic":       topic,
        "explanation": explanation,
        "notes":       notes,
        "quiz":        quiz
    }


if __name__ == "__main__":
    print("=== STEP 7: LangChain Chains Demo ===\n")
    result = run_pipeline("Normalization in DBMS")

    print("\n--- EXPLANATION ---")
    print(result["explanation"])
    print("\n--- REVISION NOTES ---")
    print(result["notes"])
    print("\n--- QUIZ ---")
    print(result["quiz"])
