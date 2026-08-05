"""
main.py
--------
STEP 10 — Final Integration
Combines all 10 modules into one console application.
Single LLM client, shared memory, all modes accessible from menu.
"""

import os
import re
from config import get_llm_client, BYTE_GURU_SYSTEM_PROMPT
from memory.memory_store import (
    load_profile, save_profile, add_topic, add_weak_area, get_greeting
)
from templates.prompt_templates import (
    run_explanation, run_quiz, run_revision_notes, run_study_plan
)
from chains.topic_pipeline import run_pipeline
from prompts.roles import ROLES, set_role
from prompts.cot import solve_problem, trace_execution
from prompts.zero_shot import explain_topic, simplify_concept, summarize_material
from prompts.few_shot import FEW_SHOT_QUIZ_EXAMPLES
from agents.agent import run_agent
from rag.rag_engine import (
    index_materials, answer_from_notes, generate_unit_notes,
    check_syllabus_coverage, get_available_subjects,
    strict_subject_answer, GENERATIVE_AI_SUBJECT
)
from rag.uploads import (
    UploadError, add_document_from_path, answer_from_document,
    delete_document, list_documents
)


# ─────────────────────────────────────────────
# Print helpers
# ─────────────────────────────────────────────
def divider():
    print("\n" + "─" * 60 + "\n")

def header(title: str):
    print("\n" + "═" * 60)
    print(f"   {title}")
    print("═" * 60 + "\n")

def strip_markdown(text: str) -> str:
    """
    Removes markdown markers the model sometimes emits despite being told
    plain text only.

    Only *paired* emphasis and leading list/heading markers are removed. A
    lone asterisk is left alone on purpose — in this app it is far more often
    a multiplication sign (n * f(n-1), O(n * log n)) than stray markdown, and
    stripping those turned traced code into nonsense.
    """
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)          # **bold**
    text = re.sub(r"__(.+?)__", r"\1", text)              # __bold__
    text = re.sub(r"`([^`]*)`", r"\1", text)              # `code`
    text = re.sub(r"^#{1,6}\s*", "", text, flags=re.M)    # ## headings
    text = re.sub(r"^(\s*)\*\s+", r"\1- ", text, flags=re.M)  # * bullets
    return text


def show(title: str, body: str):
    """Prints a titled, indented result block."""
    print("\n" + "─" * 60)
    print(f"  {title}:")
    print("─" * 60)
    for line in strip_markdown(body).split("\n"):
        print(f"  {line}")
    print("─" * 60 + "\n")

def read_block(prompt: str) -> str:
    """
    Reads a multi-line block from the terminal. The student can either paste
    text and finish with a blank line, or type the path to a .txt file —
    pasting several paragraphs into input() one line at a time is painful.
    """
    print(f"  {prompt}")
    print("  (paste text then press Enter on a blank line, or type a .txt file path)\n")

    lines = []
    while True:
        try:
            line = input("  > ")
        except EOFError:
            break
        if not line.strip():
            break
        lines.append(line)

    text = "\n".join(lines).strip()

    # A single line that points at a real file is treated as a file path.
    if len(lines) == 1:
        candidate = os.path.expanduser(text.strip('"').strip("'"))
        if os.path.isfile(candidate):
            try:
                with open(candidate, "r", encoding="utf-8", errors="replace") as handle:
                    print(f"\n  Read {os.path.basename(candidate)}.\n")
                    return handle.read()
            except OSError as e:
                print(f"\n  Could not read that file: {e}\n")
    return text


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
            # Tokens arrive split, so paired matching isn't possible here.
            # Drop the ** and ## markers only; a lone * is left in place
            # because it is usually a multiplication sign, not markdown.
            token = re.sub(r'\*\*|#{1,6}', '', token)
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
# MODE 1 — Zero-Shot Prompting (STEP 2)
# All three Step 2 tasks, each calling prompts/zero_shot.py:
#   explain a topic, simplify a concept, summarize material.
# ─────────────────────────────────────────────
def mode_zero_shot(profile):
    header("MODE 1 — Zero-Shot Prompting")
    print("  No examples in the prompt — instructions only.\n")
    print("  [1] Explain a topic")
    print("  [2] Simplify a complex concept")
    print("  [3] Summarize study material\n")
    divider()

    choice = input("  Choose (1-3, or 'back'): ").strip().lower()
    if choice == "back":
        return

    if choice == "1":
        topic = input("  Topic: ").strip()
        if not topic:
            print("\n  No topic entered.\n")
            return
        print("\n  Explaining...\n")
        show("ByteGuru (zero-shot explanation)", explain_topic(topic))
        add_topic(profile, topic)

    elif choice == "2":
        concept = input("  Concept: ").strip()
        if not concept:
            print("\n  No concept entered.\n")
            return
        print("\n  Simplifying...\n")
        show("ByteGuru (simplified)", simplify_concept(concept))
        add_topic(profile, concept)

    elif choice == "3":
        material = read_block("Study material to summarize:")
        if not material:
            print("\n  Nothing to summarize.\n")
            return
        print("\n  Summarizing...\n")
        show("ByteGuru (summary)", summarize_material(material))

    else:
        print("\n  Invalid choice.\n")
        return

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
def mode_quiz(llm, history, profile):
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
            # STEP 8: record the subject as a weak area so the profile builds
            # a real learning history, not just a list of topics seen.
            topic_label = subject.split(":")[0]
            flag = input(f"  Mark '{topic_label}' as a weak area to revise? (y/n): ").strip().lower()
            if flag.startswith("y"):
                add_weak_area(profile, topic_label)
                print(f"\n  Added '{topic_label}' to your weak areas.\n")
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
    header("MODE 4 — Step-by-Step Reasoning (Chain-of-Thought)")
    print("  [1] Solve a problem step by step")
    print("  [2] Trace code execution line by line\n")
    divider()

    choice = input("  Choose (1-2, or 'back'): ").strip().lower()
    if choice == "back":
        return

    if choice == "1":
        print("\n  Examples:")
        print("    • Time complexity of a nested loop")
        print("    • How many comparisons does binary search need for n=1024\n")
        problem = input("  Enter problem: ").strip()
        if not problem:
            print("\n  No problem entered.\n")
            return
        print("\n  Solving step by step...\n")
        show("ByteGuru (chain-of-thought)", solve_problem(problem))

    elif choice == "2":
        code = read_block("Code to trace:")
        if not code:
            print("\n  No code entered.\n")
            return
        print("\n  Tracing execution...\n")
        show("ByteGuru (execution trace)", trace_execution(code))

    else:
        print("\n  Invalid choice.\n")
        return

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
        show("ByteGuru (Agent)", run_agent(request))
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
# MODE 10 — RAG Study Assistant (any subject, picked at runtime)
# ─────────────────────────────────────────────
def _pick_subject() -> str:
    """
    Lists subject folders found under data/course_materials/ and lets
    the user pick one, or search across all subjects.
    Returns a subject slug, or None for "search everything".
    """
    subjects = get_available_subjects()
    if not subjects:
        print("  No subject folders found yet — files will be treated as 'general'.\n")
        return None

    print("  Subjects found in data/course_materials/:")
    for i, s in enumerate(subjects, start=1):
        print(f"    [{i}] {s.replace('_', ' ').title()}")
    print(f"    [0] All subjects (no filter)\n")

    choice = input("  Choose subject (or Enter for all): ").strip()
    if not choice or choice == "0":
        return None
    if choice.isdigit() and 1 <= int(choice) <= len(subjects):
        return subjects[int(choice) - 1]
    print("  Invalid choice — searching all subjects.\n")
    return None


def mode_rag():
    header("MODE 10 — RAG Study Assistant (Your Syllabus + Notes)")
    print("  [1] Index / re-index my materials  (run after adding files)")
    print("  [2] Ask a question from my notes   (grounded, no hallucination)")
    print("  [3] Generate notes for a unit")
    print("  [4] Check syllabus coverage\n")
    divider()

    choice = input("  Choose (1-4): ").strip()

    if choice == "1":
        print("\n  Organize files as data/course_materials/<subject>/syllabus.pdf,")
        print("  data/course_materials/<subject>/unit1_....pdf, etc.\n")
        count = index_materials()
        if count:
            print(f"\n  Indexed {count} chunks.\n")
        else:
            print("\n  Nothing indexed — check data/course_materials/ has files.\n")

    elif choice == "2":
        subject = _pick_subject()
        unit = input("  Limit to a specific unit number? (blank = any unit): ").strip()
        query = input("  Your question: ").strip()
        if not query:
            print("\n  No question entered.\n")
        else:
            print("\n  Searching your materials...\n")
            result = answer_from_notes(query, subject=subject, unit=unit or None)
            print("─" * 60)
            print("  ByteGuru (from your notes):")
            print("─" * 60)
            for line in result.split("\n"):
                print(f"  {line}")
            print("─" * 60 + "\n")

    elif choice == "3":
        subject = _pick_subject()
        unit = input("  Unit number: ").strip()
        if not unit.isdigit():
            print("\n  Enter a numeric unit, e.g. 3\n")
        else:
            print(f"\n  Generating notes for Unit {unit}...\n")
            result = generate_unit_notes(unit, subject=subject)
            print("─" * 60)
            print(f"  Unit {unit} — Revision Notes:")
            print("─" * 60)
            for line in result.split("\n"):
                print(f"  {line}")
            print("─" * 60 + "\n")

    elif choice == "4":
        subject = _pick_subject()
        print("\n  Checking coverage...\n")
        print(check_syllabus_coverage(subject=subject))
        print()

    else:
        print("\n  Invalid choice.\n")

    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 11 — Generative AI Assistant (STRICT, single subject only)
# ─────────────────────────────────────────────
def mode_generative_ai():
    header("MODE 11 — Generative AI Assistant (Strict Mode)")
    print("  This mode ONLY searches your Generative AI syllabus + notes.")
    print("  It will refuse to answer from other subjects or general knowledge.\n")
    print("  Files expected in: data/course_materials/generative_ai/\n")
    print("  [1] Index / re-index materials (run after adding files)")
    print("  [2] Ask a question")
    print("  [3] Generate notes for a unit")
    print("  [4] Check syllabus coverage\n")
    divider()

    choice = input("  Choose (1-4): ").strip()

    if choice == "1":
        print("\n  Place syllabus.pdf, unit1_..., unit2_... under")
        print("  data/course_materials/generative_ai/ before running this.\n")
        count = index_materials()
        if count:
            print(f"\n  Indexed {count} chunks across all subjects.\n")
        else:
            print("\n  Nothing indexed — check the folder has files.\n")

    elif choice == "2":
        unit = input("  Limit to a specific unit number? (blank = any unit): ").strip()
        query = input("  Your Generative AI question: ").strip()
        if not query:
            print("\n  No question entered.\n")
        else:
            print("\n  Searching your Generative AI materials only...\n")
            result = strict_subject_answer(query, subject=GENERATIVE_AI_SUBJECT, unit=unit or None)
            print("─" * 60)
            print("  Generative AI Tutor:")
            print("─" * 60)
            for line in result.split("\n"):
                print(f"  {line}")
            print("─" * 60 + "\n")

    elif choice == "3":
        unit = input("  Unit number: ").strip()
        if not unit.isdigit():
            print("\n  Enter a numeric unit, e.g. 2\n")
        else:
            print(f"\n  Generating Generative AI Unit {unit} notes...\n")
            result = generate_unit_notes(unit, subject=GENERATIVE_AI_SUBJECT)
            print("─" * 60)
            print(f"  Generative AI — Unit {unit} Revision Notes:")
            print("─" * 60)
            for line in result.split("\n"):
                print(f"  {line}")
            print("─" * 60 + "\n")

    elif choice == "4":
        print("\n  Checking Generative AI syllabus coverage...\n")
        print(check_syllabus_coverage(subject=GENERATIVE_AI_SUBJECT))
        print()

    else:
        print("\n  Invalid choice.\n")

    input("  Press Enter to continue...")


# ─────────────────────────────────────────────
# MODE 12 — My Documents (RAG over a document you add yourself)
# Same engine as Mode 10/11, but scoped to one document at a time.
# ─────────────────────────────────────────────
def _pick_document():
    """Lists added documents and returns the one chosen, or None."""
    documents = list_documents()
    if not documents:
        print("\n  No documents added yet — use option 1 first.\n")
        return None

    print("\n  Your documents:")
    for i, doc in enumerate(documents, start=1):
        print(f"    [{i}] {doc['filename']}  ({doc['chunks']} chunks, {doc['uploaded_at']})")
    print()

    choice = input("  Choose a document number: ").strip()
    if choice.isdigit() and 1 <= int(choice) <= len(documents):
        return documents[int(choice) - 1]
    print("\n  Invalid choice.\n")
    return None


def mode_documents():
    header("MODE 12 — My Documents (Ask Your Own File)")
    print("  Add any PDF, TXT or DOCX and ask questions about that file only.")
    print("  Answers come from the document — never from general knowledge.\n")
    print("  [1] Add a document")
    print("  [2] Ask a question about a document")
    print("  [3] List my documents")
    print("  [4] Remove a document\n")
    divider()

    choice = input("  Choose (1-4): ").strip()

    if choice == "1":
        print("\n  Enter the full path to the file.")
        print("  Tip: drag the file into this terminal to paste its path.\n")
        path = input("  File path: ").strip()
        if not path:
            print("\n  No path entered.\n")
        else:
            try:
                print("\n  Reading and embedding...\n")
                record = add_document_from_path(path)
                print(f"  Added '{record['filename']}' — {record['chunks']} chunks indexed.\n")
            except UploadError as e:
                print(f"\n  {e}\n")

    elif choice == "2":
        doc = _pick_document()
        if doc:
            question = input(f"\n  Your question about '{doc['filename']}': ").strip()
            if not question:
                print("\n  No question entered.\n")
            else:
                print("\n  Searching that document...\n")
                result = answer_from_document(question, doc["doc_id"])
                show(f"ByteGuru (from {doc['filename']})", result["answer"])
                if result["sources"]:
                    print(f"  Based on {len(result['sources'])} passage(s) from that document.\n")

    elif choice == "3":
        documents = list_documents()
        if not documents:
            print("\n  No documents added yet.\n")
        else:
            print()
            for doc in documents:
                print(f"    {doc['filename']}  ({doc['chunks']} chunks, {doc['uploaded_at']})")
            print()

    elif choice == "4":
        doc = _pick_document()
        if doc:
            confirm = input(f"\n  Remove '{doc['filename']}'? (y/n): ").strip().lower()
            if confirm.startswith("y"):
                delete_document(doc["doc_id"])
                print(f"\n  Removed '{doc['filename']}'.\n")
            else:
                print("\n  Kept.\n")

    else:
        print("\n  Invalid choice.\n")

    input("  Press Enter to continue...")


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
        print("  [1]  Zero-Shot Prompting   — Explain / simplify / summarize   (Step 2)")
        print("  [2]  Career Counselling    — CS career guidance")
        print("  [3]  Quiz Me               — Few-Shot quiz generation          (Step 3)")
        print("  [4]  Step-by-Step Reasoning— Solve or trace code               (Step 4)")
        print("  [5]  Switch Role           — Role prompting                    (Step 5)")
        print("  [6]  Prompt Templates      — Reusable template outputs         (Step 6)")
        print("  [7]  Full Learning Pipeline— LangChain chains                  (Step 7)")
        print("  [8]  AI Agent Tools        — Calculator, decoder, planner      (Step 9)")
        print("  [9]  Free Chat             — Open conversation                 (Step 1)")
        print("  [10] RAG Study Assistant   — Ask from any indexed subject")
        print("  [11] Generative AI (Strict)— Only your Generative AI notes")
        print("  [12] My Documents          — Add a file and ask about it")
        print("  [0]  Exit\n")

        choice = input("  Your choice: ").strip()

        if   choice == "1": mode_zero_shot(profile)
        elif choice == "2": mode_career(llm, history)
        elif choice == "3": mode_quiz(llm, history, profile)
        elif choice == "4": mode_cot(llm, history)
        elif choice == "5": mode_role_switch(llm, history, profile)
        elif choice == "6": mode_templates(llm)
        elif choice == "7": mode_pipeline(profile)
        elif choice == "8": mode_agent()
        elif choice == "9": mode_free_chat(llm, history)
        elif choice == "10": mode_rag()
        elif choice == "11": mode_generative_ai()
        elif choice == "12": mode_documents()
        elif choice == "0":
            save_profile(profile)
            print("\n  Progress saved. Farewell! Keep coding. — ByteGuru\n")
            break
        else:
            print("\n  Please enter a number from 0 to 12.\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n  Interrupted. Progress not saved this session.\n")