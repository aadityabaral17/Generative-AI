"""
agents/agent.py
----------------
STEP 9 — Agents & Tools
LangChain tool-calling agent that selects and calls
the right tool based on the student's request.
"""

from langchain_openai import ChatOpenAI
from langgraph.prebuilt import create_react_agent
from config import LM_STUDIO_BASE_URL, MODEL_NAME, DUMMY_API_KEY
from agents.tools import (
    calculator,
    complexity_estimator,
    subnet_decoder,
    study_planner,
    topic_summarizer
)

TOOLS = [
    calculator,
    complexity_estimator,
    subnet_decoder,
    study_planner,
    topic_summarizer,
]


def get_agent():
    """Build and return the tool-calling agent."""
    llm = ChatOpenAI(
        base_url=LM_STUDIO_BASE_URL,
        model=MODEL_NAME,
        api_key=DUMMY_API_KEY,
        temperature=0,          # deterministic for tool use
        max_tokens=600,
    )
    return create_react_agent(llm, TOOLS)


def run_agent_verbose(user_request: str) -> dict:
    """
    Run the agent and return both the final answer and a trace of the tool
    calls it made: {"answer": str, "steps": [{"tool", "input", "output"}]}.

    The trace is what makes the agent's multi-step reasoning visible in the
    web UI instead of only showing the final sentence.
    """
    agent = get_agent()
    result = agent.invoke({
        "messages": [{"role": "user", "content": user_request}]
    })
    messages = result["messages"]

    # Pair each requested tool call with the ToolMessage carrying its result.
    outputs = {
        getattr(m, "tool_call_id", None): m.content
        for m in messages if m.__class__.__name__ == "ToolMessage"
    }
    steps = []
    for m in messages:
        for call in getattr(m, "tool_calls", None) or []:
            steps.append({
                "tool": call.get("name", "unknown"),
                "input": call.get("args", {}),
                "output": outputs.get(call.get("id"), ""),
            })

    return {"answer": messages[-1].content, "steps": steps}


def run_agent(user_request: str) -> str:
    """
    Run the agent with a user request.
    Agent decides which tool to call and returns the result.
    """
    return run_agent_verbose(user_request)["answer"]


if __name__ == "__main__":
    print("=== STEP 9: Agents & Tools Demo ===\n")

    print("--- GENERAL CALCULATOR ---")
    print(run_agent("What is (120 * 4) / 2 plus 15?"))

    print("\n--- INFORMATION SUMMARIZER ---")
    print(run_agent(
        "Summarize this for me: A hash table stores key-value pairs using "
        "a hash function to compute an index into an array of buckets. "
        "This gives average case O(1) lookup, insert, and delete. Collisions "
        "are handled using chaining or open addressing."
    ))

    print("\n--- COMPLEXITY ESTIMATOR ---")
    print(run_agent(
        "Estimate operations for input size 1000 with complexity O(n log n)."
    ))

    print("\n--- SUBNET DECODER ---")
    print(run_agent(
        "Decode this CIDR for me: 192.168.1.0/24"
    ))

    print("\n--- STUDY PLANNER ---")
    print(run_agent(
        "Create a study plan for Data Structures, Operating Systems, DBMS "
        "with 7 days available and 2 hours per day."
    ))
