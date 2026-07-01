"""
agents/tools.py
----------------
STEP 9 — Agents & Tools
Five @tool decorated functions the agent can select and call:
  1. calculator            — general-purpose math expression evaluator
  2. complexity_estimator   — Big-O operation count estimator (bonus)
  3. subnet_decoder         — CIDR / subnet mask decoder (bonus)
  4. study_planner          — study planner tool (required)
  5. topic_summarizer       — information summarizer tool (required)
"""

import ast
import math
import operator as op

from langchain_core.tools import tool


# ── Safe arithmetic evaluator (no eval()/exec(), so no code-injection risk) ──
_ALLOWED_OPERATORS = {
    ast.Add: op.add,
    ast.Sub: op.sub,
    ast.Mult: op.mul,
    ast.Div: op.truediv,
    ast.Pow: op.pow,
    ast.Mod: op.mod,
    ast.USub: op.neg,
    ast.UAdd: op.pos,
}


def _safe_eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](
            _safe_eval(node.left), _safe_eval(node.right)
        )
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_OPERATORS:
        return _ALLOWED_OPERATORS[type(node.op)](_safe_eval(node.operand))
    raise ValueError("Unsupported or unsafe expression")


@tool
def calculator(expression: str) -> str:
    """
    Evaluates a general-purpose arithmetic expression safely (no eval/exec).
    Use this for any plain math question the student asks, e.g. GPA
    calculations, percentage scores, unit conversions written as arithmetic.
    Supports + - * / ** % and parentheses only.
    Args:
        expression: A math expression as a string, e.g. "(120 * 4) / 2"
    """
    try:
        tree = ast.parse(expression, mode="eval")
        result = _safe_eval(tree.body)
        return f"{expression} = {result}"
    except Exception:
        return (
            f"Could not evaluate '{expression}'. "
            f"Only numbers and + - * / ** % ( ) are supported."
        )


@tool
def topic_summarizer(text: str, max_points: int = 5) -> str:
    """
    Summarizes a block of study text into concise exam-relevant bullet points.
    Use this when the student pastes a paragraph, article, or notes and asks
    for a summary, key takeaways, or a TL;DR.
    Args:
        text: The raw study material to summarize
        max_points: How many bullet points to produce (default 5)
    """
    from config import get_llm_client

    llm = get_llm_client()
    prompt = (
        f"Summarize the following study material into {max_points} concise, "
        f"exam-relevant bullet points. Plain text only, no markdown symbols, "
        f"one point per line prefixed with '- '.\n\nMaterial:\n{text}"
    )
    return llm.invoke(prompt).content


@tool
def complexity_estimator(input_size: int, complexity_class: str) -> str:
    """
    Estimates the number of basic operations an algorithm performs for a
    given input size and Big-O complexity class.
    Use this when the student asks how an algorithm's runtime scales,
    or wants to compare complexity classes for a given n.
    Args:
        input_size: The input size n
        complexity_class: One of "O(1)", "O(log n)", "O(n)", "O(n log n)", "O(n^2)", "O(2^n)"
    """
    n = input_size
    ops_map = {
        "O(1)": 1,
        "O(log n)": max(1, math.log2(n)) if n > 0 else 0,
        "O(n)": n,
        "O(n log n)": n * max(1, math.log2(n)) if n > 0 else 0,
        "O(n^2)": n ** 2,
        "O(2^n)": 2 ** n if n <= 30 else float("inf"),
    }
    if complexity_class not in ops_map:
        return (
            f"Unknown complexity class '{complexity_class}'. "
            f"Supported: {', '.join(ops_map.keys())}"
        )
    ops = ops_map[complexity_class]
    ops_display = f"{ops:.0f}" if ops != float("inf") else "too large to compute"
    return (
        f"Input size: n = {n}\n"
        f"Complexity class: {complexity_class}\n"
        f"Estimated operations: {ops_display}\n"
        f"Practical impact: "
        f"{'Scales well, suitable for large n.' if complexity_class in ('O(1)', 'O(log n)', 'O(n)', 'O(n log n)') else 'Becomes impractical quickly as n grows.'}"
    )


@tool
def subnet_decoder(cidr: str) -> str:
    """
    Decodes a CIDR notation IP address (e.g. 192.168.1.0/24) into its
    network address, broadcast address, usable host range, and subnet mask.
    Use this when a student provides an IP/CIDR and wants it explained.
    Args:
        cidr: IP address in CIDR notation, e.g. "192.168.1.0/24"
    """
    try:
        ip_part, prefix_part = cidr.strip().split("/")
        prefix = int(prefix_part)
        if not (0 <= prefix <= 32):
            raise ValueError

        octets = [int(o) for o in ip_part.split(".")]
        if len(octets) != 4 or any(not (0 <= o <= 255) for o in octets):
            raise ValueError

        ip_int = (octets[0] << 24) + (octets[1] << 16) + (octets[2] << 8) + octets[3]
        mask_int = (0xFFFFFFFF << (32 - prefix)) & 0xFFFFFFFF
        network_int = ip_int & mask_int
        broadcast_int = network_int | (~mask_int & 0xFFFFFFFF)

        def to_dotted(n):
            return f"{(n >> 24) & 255}.{(n >> 16) & 255}.{(n >> 8) & 255}.{n & 255}"

        total_hosts = 2 ** (32 - prefix)
        usable_hosts = max(0, total_hosts - 2)
        first_host = to_dotted(network_int + 1) if usable_hosts > 0 else "N/A"
        last_host = to_dotted(broadcast_int - 1) if usable_hosts > 0 else "N/A"

        return (
            f"CIDR input: {cidr}\n"
            f"Subnet mask: {to_dotted(mask_int)}\n"
            f"Network address: {to_dotted(network_int)}\n"
            f"Broadcast address: {to_dotted(broadcast_int)}\n"
            f"Usable host range: {first_host} - {last_host}\n"
            f"Total usable hosts: {usable_hosts}"
        )
    except Exception:
        return f"Could not decode '{cidr}' — expected format like 192.168.1.0/24."


@tool
def study_planner(subjects: str, days_available: int,
                  hours_per_day: float) -> str:
    """
    Creates a simple study schedule across subjects.
    Use this when a student asks for a study plan.
    Args:
        subjects: Comma-separated list of subjects e.g. DSA, OS, DBMS
        days_available: Number of days available to study
        hours_per_day: Study hours available per day
    """
    subject_list = [s.strip() for s in subjects.split(",")]
    total_hours  = days_available * hours_per_day
    per_subject  = total_hours / len(subject_list) if subject_list else total_hours

    plan = [
        f"Study Plan: {days_available} days, "
        f"{hours_per_day}h/day = {total_hours:.0f} total hours\n"
    ]
    day = 1
    for subject in subject_list:
        days_for_subject = max(1, int(per_subject / hours_per_day))
        plan.append(
            f"Days {day}-{day + days_for_subject - 1}: {subject} "
            f"({per_subject:.1f} hours total)"
        )
        day += days_for_subject

    plan.append(
        f"\nFinal day: Review all subjects and practice past questions."
    )
    return "\n".join(plan)
