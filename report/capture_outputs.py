"""
report/capture_outputs.py
--------------------------
Runs the console application with scripted input and saves the real terminal
output for each lab step. The saved text is rendered into the light-theme
screenshots used as figures in the project report.

Everything here drives main.py exactly as a student would from the keyboard —
no output is fabricated or edited afterwards.

    python report/capture_outputs.py
"""

import os
import pty
import re
import select
import subprocess
import sys
import time

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_DIR = os.path.join(PROJECT_ROOT, "report", "captures")

LAB_PDF = os.path.expanduser(
    "~/Documents/Reading Materials/Exam/Gen-AI/LAB - Unit 2 3 4.pdf"
)

# name -> (stdin script, marker to start capturing at, marker to stop at)
SESSIONS = {
    "menu": (
        "0\n",
        "BYTEGURU", "Your choice:",
    ),
    "zero_shot": (
        "1\n1\nBinary Search Tree\n\n0\n",
        "MODE 1", "Press Enter",
    ),
    "few_shot": (
        "3\n1\nC\nstop\nn\n\n0\n",
        "MODE 3", "Quiz ended",
    ),
    "cot": (
        "4\n1\nA loop runs n times and an inner loop runs n/2 times. "
        "What is the time complexity?\n\n0\n",
        "MODE 4", "Press Enter",
    ),
    "roles": (
        "5\n2\n\n9\nWhat is a deadlock?\nback\n0\n",
        "MODE 5", "You:",
    ),
    "templates": (
        "6\n3\nDatabase Normalization\n\n\n0\n",
        "MODE 6", "Press Enter",
    ),
    "pipeline": (
        "7\nHash Tables\n\n0\n",
        "MODE 7", "Press Enter",
    ),
    "agent": (
        "8\nDecode CIDR 192.168.1.0/24\n\n0\n",
        "MODE 8", "Press Enter",
    ),
    "memory": (
        "1\n1\nTCP Three-Way Handshake\n\n0\n",
        "Welcome back", "MODE 1",
    ),
    "rag_genai": (
        "11\n2\n\nWhat is chunking and why is overlap used?\n\n0\n",
        "MODE 11", "Press Enter",
    ),
    "rag_add_doc": (
        f"12\n1\n{LAB_PDF}\n\n0\n",
        "MODE 12", "Press Enter",
    ),
    "rag_ask_doc": (
        "12\n2\n1\nWhat are the four tutor roles required in Step 5?\n\n0\n",
        "Your documents:", "Press Enter",
    ),
}

# Noise from the PDF parser and HuggingFace that isn't part of the app's output.
NOISE = ("Ignoring wrong pointing object", "Loading weights:", "HF Hub",
         "Warning: You are sending", "huggingface", "TOKENIZERS_PARALLELISM")


def clean(text: str) -> str:
    return "\n".join(
        line for line in text.splitlines()
        if not any(n in line for n in NOISE)
    )


def slice_between(text: str, start: str, stop: str) -> str:
    """Keeps the interesting part of a session's output."""
    lines = clean(text).splitlines()

    begin = next((i for i, l in enumerate(lines) if start in l), 0)
    begin = max(0, begin - 2)

    end = len(lines)
    for i in range(begin + 1, len(lines)):
        if stop in lines[i]:
            end = i + 1
            break
    return "\n".join(lines[begin:end]).strip("\n")


ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07|\r")

# The cursor is sitting on an input prompt: the output ends mid-line, on a
# colon or on "continue...". A line that ends with a newline (such as the
# "Explaining..." progress message) is deliberately not matched.
AT_PROMPT_RE = re.compile(r"(?:[:>]\s?|continue\.\.\.\s?)$")


def run_in_pty(script: str, timeout: int = 900) -> str:
    """
    Runs main.py attached to a pseudo-terminal and feeds it the script one
    line at a time.

    A plain pipe would work, but the terminal's line discipline is what echoes
    typed characters back — without a pty the captured output shows prompts
    with nothing typed after them, which would look wrong in a report figure.
    """
    pid, fd = pty.fork()
    if pid == 0:                                   # child
        os.chdir(PROJECT_ROOT)
        os.environ["TERM"] = "dumb"
        os.environ["PYTHONUNBUFFERED"] = "1"
        os.execv(sys.executable, [sys.executable, "main.py"])

    pending = list(script.splitlines(keepends=True))
    chunks, deadline = [], time.time() + timeout
    idle = 0

    while time.time() < deadline:
        readable, _, _ = select.select([fd], [], [], 0.4)
        if readable:
            try:
                data = os.read(fd, 65536)
            except OSError:
                break
            if not data:
                break
            chunks.append(data.decode("utf-8", "replace"))
            idle = 0
            continue

        idle += 1
        if not chunks:
            continue

        # Only type once the app is actually sitting at a prompt. Waiting on
        # silence alone is not enough: a non-streaming mode is silent for many
        # seconds while the model composes its reply, and typing into that gap
        # leaves the keystroke echoed in the middle of the transcript.
        if pending and AT_PROMPT_RE.search("".join(chunks[-4:])):
            os.write(fd, pending.pop(0).encode())
            idle = 0
        elif not pending and idle >= 6:
            break

    os.close(fd)
    try:
        os.waitpid(pid, 0)
    except ChildProcessError:
        pass
    return ANSI_RE.sub("", "".join(chunks))


def run(name: str, script: str, start: str, stop: str) -> None:
    print(f"  capturing {name} ...", flush=True)
    body = slice_between(run_in_pty(script), start, stop)
    path = os.path.join(OUT_DIR, f"{name}.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(body)
    print(f"    -> {len(body.splitlines())} lines", flush=True)


if __name__ == "__main__":
    os.makedirs(OUT_DIR, exist_ok=True)
    only = sys.argv[1:]
    for name, (script, start, stop) in SESSIONS.items():
        if only and name not in only:
            continue
        try:
            run(name, script, start, stop)
        except Exception as exc:
            print(f"    !! {name} failed: {exc}", flush=True)
    print("done", flush=True)
