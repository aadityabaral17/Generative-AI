"""
main.py
--------
STEP 10 — Final Integration
Combines all 10 modules into one console application.
Single LLM client, shared memory, all modes accessible from menu.
"""

import re
from config import get_llm_client, BYTE_GURU_SYSTEM_PROMPT
from memory.memory_store import (
    load_profile, save_profile, add_topic, get_greeting
)
from templates.prompt_templates import (
    run_explanation, run_quiz, run_revision_notes, run_study_plan
)
from chains.topic_pipeline import run_pipeline
from prompts.roles import ROLES, set_role
from prompts.cot import solve_problem, trace_execution
from prompts.few_shot import FEW_SHOT_QUIZ_EXAMPLES
from agents.agent import run_agent


# ─────────────────────────────────────────────
# Print helpers
# ─────────────────────────────────────────────
def divider():
    print("\n" + "─" * 60 + "\n")

def header(title: str):
    print("\n" + "═" * 60)
    print(f"   {title}")
    print("═" * 60 + "\n")


# ─────────────────────────────────────────────
# Live streaming output
# ─────────────────────────────────────────────
def ask(llm, history: list, user_message: str) -> str:
    history.append({"role": "user", "content": user_message})
    try:
        print("\n" + "─" * 60)
        print("  ByteGuru:")
        print("─" * 60)
        print("  ", end="", flush=True)

        full_reply = ""
        col = 2

        for chunk in llm.stream(history):
            token = chunk.content
            if not token:
                continue
            token = re.sub(r'\*\*|\*|#{1,6}', '', token)
            for char in token:
                if char == "\n":
                    print()
                    print("  ", end="", flush=True)
                    col = 2
                else:
                    if col >= 58 and char == " ":
                        print()
                        print("  ", end="", flush=True)
                        col = 2
                    else:
                        print(char, end="", flush=True)
                        col += 1
            full_reply += token

        print("\n" + "─" * 60 + "\n")
        history.append({"role": "assistant", "content": full_reply})
        return full_reply

    except Exception as e:
        history.pop()
        msg = f"[Error: {e}]\nCheck LM Studio is running on http://localhost:1234/v1"
        print(msg)
        return msg


# ─────────────────────────────────────────────
# MODE 1 — Topic Overview (Zero-Shot)
# ─────────────────────────────────────────────
def mode_topic_overview(llm, history, profile):
    header("MODE 1 — Topic Overview")
    print("  Examples:")
    print("    • Binary Search Trees")
    print("    • How TCP three-way handshake works")
    print("    • Database normalization\n")
    divider()

    topic = input("  Enter topic (or 'back'): ").strip()
    if topic.lower() == "back":
        return

    prompt = (
        f"Give a sharp overview of: {topic}\n\n"
        f"WHAT: one sentence\n"
        f"WHY IT MATTERS: one sentence\n"
        f"KEY POINTS:\n- point 1\n- point 2\n- point 3\n"
        f"EXAMPLE: one concrete example\n"
        f"Max 180 words. Plain text only."
    )
    ask(llm, history, prompt)
    add_topic(profile, topic)
    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 2 — Career Counsellor
# ─────────────────────────────────────────────
def mode_career(llm, history):
    header("MODE 2 — CS Career Counsellor")
    print("  [1] Software Engineer")
    print("  [2] Data Scientist / ML Engineer")
    print("  [3] Network Engineer")
    print("  [4] DevOps Engineer")
    print("  [5] Cybersecurity Analyst")
    print("  [6] Help me decide\n")
    divider()

    choice = input("  Choose (1-6) or type question: ").strip()
    tracks = {
        "1": "Software Engineer: skills, portfolio, DSA interview prep, job market",
        "2": "Data Scientist / ML Engineer: math prerequisites, tools, portfolio projects",
        "3": "Network Engineer: certifications like CCNA, hands-on labs, career progression",
        "4": "DevOps Engineer: CI/CD, cloud platforms, containers, required skills",
        "5": "Cybersecurity Analyst: certifications, entry paths, day-to-day work",
        "6": "Ask clarifying questions about interests, math comfort, and preferred work style first then recommend best path",
    }
    topic = tracks.get(choice, choice)
    prompt = (
        f"Career Counsellor mode. Guidance on: {topic}\n\n"
        f"SNAPSHOT: daily work (2 sentences)\n"
        f"REQUIREMENTS:\n- req 1\n- req 2\n- req 3\n"
        f"TIMELINE: realistic estimate (say to verify current market details independently)\n"
        f"FIRST STEP: one clear action now\n"
        f"Max 200 words. Plain text only."
    )
    ask(llm, history, prompt)
    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 3 — Quiz (Few-Shot)
# ─────────────────────────────────────────────
def mode_quiz(llm, history):
    from config import get_llm_client_quiz
    header("MODE 3 — Quiz Mode  (Technical Examiner)")
    print("  [1] Data Structures  [2] Algorithms")
    print("  [3] Operating Systems [4] DBMS")
    print("  [5] Networking        [6] Mixed\n")
    divider()

    subjects = {
        "1": "Data Structures: arrays, linked lists, trees, hash tables",
        "2": "Algorithms: sorting, searching, complexity analysis",
        "3": "Operating Systems: processes, scheduling, deadlocks, memory management",
        "4": "DBMS: normalization, ACID, keys, SQL basics",
        "5": "Networking: OSI model, TCP/UDP, subnetting, common ports",
        "6": "Mixed computer engineering topics",
    }
    choice = input("  Choose subject (1-6): ").strip()
    subject = subjects.get(choice, "General computer engineering")

    print(f"\n  Subject: {subject}")
    print("  Type your answer (A/B/C/D), or 'stop'/'back'/'exit' to end.\n")
    divider()

    # Use quiz-specific LLM with tight token limit
    quiz_llm = get_llm_client_quiz()

    # Separate quiz history so it doesn't mix with main history
    quiz_history = [
        {
            "role": "system",
            "content": (
                "You are a strict computer engineering technical examiner. "
                "Ask ONE multiple choice question at a time and STOP. "
                "Wait for the student's answer before continuing. "
                "Never ask more than one question per response. "
                "Plain text only, no markdown."
            )
        }
    ]

    # First question — few-shot: real worked examples embedded so the
    # model copies their exact question/option format
    first_prompt = (
        f"Study these examples carefully and follow the EXACT same style:\n\n"
        f"{FEW_SHOT_QUIZ_EXAMPLES}\n"
        f"Now ask me Question 1 about: {subject}\n\n"
        f"Format EXACTLY like this and then STOP:\n"
        f"Question 1: [question text]\n\n"
        f"A) [option]\n"
        f"B) [option]\n"
        f"C) [option]\n"
        f"D) [option]"
    )
    ask(quiz_llm, quiz_history, first_prompt)

    QUIZ_EXIT_WORDS = {"stop", "back", "exit", "quit", "end"}

    question_num = 2
    while True:
        answer = input("  Your answer: ").strip()
        if not answer or not answer.isprintable():
            continue
        answer_clean = answer.strip("'\"., !").lower()
        if answer_clean in QUIZ_EXIT_WORDS:
            print("\n  Quiz ended. Keep studying!\n")
            break

        # Ask for feedback + next question as two separate calls
        # Call 1: get feedback on the answer
        feedback_prompt = (
            f"My answer to Question {question_num - 1} is: {answer}\n"
            f"Give me ONE sentence of feedback only. "
            f"Say if correct or incorrect and why. Then STOP."
        )
        ask(quiz_llm, quiz_history, feedback_prompt)

        # Call 2: ask next question
        next_prompt = (
            f"Now ask me Question {question_num} about {subject}.\n"
            f"Format EXACTLY like this and then STOP:\n"
            f"Question {question_num}: [question text]\n\n"
            f"A) [option]\n"
            f"B) [option]\n"
            f"C) [option]\n"
            f"D) [option]"
        )
        ask(quiz_llm, quiz_history, next_prompt)
        question_num += 1

# ─────────────────────────────────────────────
# MODE 4 — Step-by-Step Reasoning (CoT)
# ─────────────────────────────────────────────
def mode_cot(llm, history):
    header("MODE 4 — Step-by-Step Problem Solver")
    print("  Examples:")
    print("    • Time complexity of a nested loop")
    print("    • Trace execution of a recursive function\n")
    divider()

    problem = input("  Enter problem (or 'back'): ").strip()
    if problem.lower() == "back":
        return

    print("\n  Solving step by step...\n")
    result = solve_problem(problem)
    print("─" * 60)
    print("  ByteGuru:")
    print("─" * 60)
    for line in result.split("\n"):
        print(f"  {line}")
    print("─" * 60 + "\n")
    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 5 — Role Switch
# ─────────────────────────────────────────────
def mode_role_switch(llm, history, profile):
    header("MODE 5 — Switch Tutor Role")
    print("  [1] Programming Instructor  (default, explains clearly)")
    print("  [2] Technical Examiner      (tests your knowledge)")
    print("  [3] Study Coach             (motivates and plans)")
    print("  [4] Subject Expert          (precise technical answers)\n")
    divider()

    role_map = {"1": "instructor", "2": "examiner",
                "3": "coach",      "4": "expert"}
    choice = input("  Choose role (1-4): ").strip()
    role_key = role_map.get(choice)

    if not role_key:
        print("  Invalid choice.\n")
        return

    role_name = set_role(history, role_key)
    profile["preferred_role"] = role_key
    print(f"\n  Role set to: {role_name}")
    print("  Your next questions will be answered in this style.\n")
    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 6 — Prompt Templates
# ─────────────────────────────────────────────
def mode_templates(llm):
    header("MODE 6 — Prompt Templates")
    print("  [1] Generate explanation")
    print("  [2] Generate quiz")
    print("  [3] Generate revision notes")
    print("  [4] Generate study plan\n")
    divider()

    choice = input("  Choose (1-4): ").strip()

    if choice == "1":
        topic = input("  Topic: ").strip()
        level = input("  Level (beginner/intermediate/advanced): ").strip() or "beginner"
        result = run_explanation(llm, topic, level)

    elif choice == "2":
        topic = input("  Topic: ").strip()
        n = input("  Number of questions (default 3): ").strip()
        difficulty = input("  Difficulty (easy/intermediate/hard): ").strip() or "intermediate"
        result = run_quiz(llm, topic, int(n) if n.isdigit() else 3, difficulty)

    elif choice == "3":
        topic = input("  Topic: ").strip()
        exam = input("  Exam type (default Semester Exam): ").strip() or "Semester Exam"
        result = run_revision_notes(llm, topic, exam)

    elif choice == "4":
        subjects = input("  Subjects (comma separated): ").strip()
        duration = input("  Duration (e.g. 1 week): ").strip() or "1 week"
        hours = input("  Hours per day (default 2): ").strip()
        result = run_study_plan(llm, subjects, duration,
                                daily_hours=int(hours) if hours.isdigit() else 2)
    else:
        print("  Invalid choice.\n")
        return

    print("\n" + "─" * 60)
    print("  ByteGuru:")
    print("─" * 60)
    for line in result.split("\n"):
        print(f"  {line}")
    print("─" * 60 + "\n")
    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 7 — LangChain Pipeline
# ─────────────────────────────────────────────
def mode_pipeline(profile):
    header("MODE 7 — Full Learning Pipeline")
    print("  Runs: Topic → Explanation → Notes → Quiz\n")
    divider()

    topic = input("  Enter topic (or 'back'): ").strip()
    if topic.lower() == "back":
        return

    result = run_pipeline(topic)
    add_topic(profile, topic)

    sections = [
        ("EXPLANATION", result["explanation"]),
        ("REVISION NOTES", result["notes"]),
        ("QUIZ", result["quiz"]),
    ]
    for title, content in sections:
        print(f"\n  {'─'*20} {title} {'─'*20}")
        for line in content.split("\n"):
            print(f"  {line}")

    print()
    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 8 — Agent Tools
# ─────────────────────────────────────────────
def mode_agent():
    header("MODE 8 — AI Agent with Tools")
    print("  The agent picks the right tool automatically.\n")
    print("  Try asking:")
    print("    • Estimate operations for n=1000 with complexity O(n log n)")
    print("    • Decode CIDR 192.168.1.0/24")
    print("    • Study plan for DSA, OS, DBMS — 7 days, 2hrs/day\n")
    divider()

    request = input("  Your request (or 'back'): ").strip()
    if request.lower() == "back":
        return

    print("\n  Agent thinking...\n")
    try:
        result = run_agent(request)
        print("─" * 60)
        print("  ByteGuru (Agent):")
        print("─" * 60)
        for line in result.split("\n"):
            print(f"  {line}")
        print("─" * 60 + "\n")
    except Exception as e:
        print(f"  [Agent error: {e}]\n")

    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 9 — Free Chat
# ─────────────────────────────────────────────
def mode_free_chat(llm, history):
    header("MODE 9 — Free Chat")
    print("  Ask anything about computer engineering.")
    print("  Type 'back', 'exit', or '0' to return to menu.\n")
    divider()

    EXIT_WORDS = {"back", "exit", "quit", "0"}

    while True:
        user_input = input("  You: ").strip()
        if not user_input or not user_input.isprintable():
            continue
        if user_input.lower() in EXIT_WORDS:
            break
        ask(llm, history, user_input)


# ─────────────────────────────────────────────
# MAIN MENU
# ─────────────────────────────────────────────
def main():
    header("BYTEGURU — Computer Engineering Tutor")

    # Step 8: Load memory
    profile = load_profile()

    print("  Connecting to Qwen 3.5 9B via LM Studio...")
    llm = get_llm_client()
    history = [{"role": "system", "content": BYTE_GURU_SYSTEM_PROMPT}]
    print("  Connected.\n")

    # Personalized greeting from memory
    greeting = get_greeting(profile)
    print(f"  {greeting}\n")

    # Ask name if new user
    if not profile["name"]:
        name = input("  Your name: ").strip()
        if name:
            profile["name"] = name
            print(f"\n  Welcome, {name}! Let's begin.\n")

    while True:
        divider()
        role_key = profile.get("preferred_role", "instructor")
        role_name = ROLES.get(role_key, {}).get("name", "Programming Instructor")
        print(f"  MAIN MENU   [Active role: {role_name}]\n")
        print("  [1]  Topic Overview        — Zero-Shot explanation")
        print("  [2]  Career Counselling    — CS career guidance")
        print("  [3]  Quiz Me               — Few-Shot quiz generation")
        print("  [4]  Step-by-Step Solver   — Chain-of-Thought reasoning")
        print("  [5]  Switch Role           — Role prompting")
        print("  [6]  Prompt Templates      — Reusable template outputs")
        print("  [7]  Full Learning Pipeline — LangChain chains")
        print("  [8]  AI Agent Tools        — Calculator, decoder, planner")
        print("  [9]  Free Chat             — Open conversation")
        print("  [0]  Exit\n")

        choice = input("  Your choice: ").strip()

        if   choice == "1": mode_topic_overview(llm, history, profile)
        elif choice == "2": mode_career(llm, history)
        elif choice == "3": mode_quiz(llm, history)
        elif choice == "4": mode_cot(llm, history)
        elif choice == "5": mode_role_switch(llm, history, profile)
        elif choice == "6": mode_templates(llm)
        elif choice == "7": mode_pipeline(profile)
        elif choice == "8": mode_agent()
        elif choice == "9": mode_free_chat(llm, history)
        elif choice == "0":
            save_profile(profile)
            print("\n  Progress saved. Farewell! Keep coding. — ByteGuru\n")
            break
        else:
            print("\n  Please enter 0-9.\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Interrupted. Progress not saved this session.\n")