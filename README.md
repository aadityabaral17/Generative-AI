# ByteGuru — AI-Powered Computer Engineering Tutor

A console-based AI academic tutor built with LangChain and a locally-hosted LLM (Qwen 3.5 9B via LM Studio). Built as a Generative AI lab project, covering prompt engineering, chains, memory, and agentic tool use end to end.

## Features

| # | Module | Technique |
|---|--------|-----------|
| 1 | LLM API Integration | Local OpenAI-compatible client, streaming, session history |
| 2 | Topic Overview | Zero-Shot prompting |
| 3 | Quiz Mode | Few-Shot prompting |
| 4 | Step-by-Step Solver | Chain-of-Thought prompting |
| 5 | Switch Role | Role prompting (Instructor / Examiner / Coach / Expert) |
| 6 | Prompt Templates | Reusable `ChatPromptTemplate` objects |
| 7 | Full Learning Pipeline | LangChain LCEL chains (Topic → Explanation → Notes → Quiz) |
| 8 | Memory | Persistent learner profile (JSON) |
| 9 | AI Agent Tools | LangGraph ReAct agent with 5 custom tools |
| 10 | Final Integration | Single console app tying all modules together |

## Project Structure

```
CS_AI_Tutor/
├── main.py                        # Entry point — menu, session loop, Step 10 integration
├── config.py                      # LLM client setup + ByteGuru system prompt
├── data/
│   └── cs_engineering_facts.py    # Verified reference facts (prevents hallucination)
├── prompts/
│   ├── zero_shot.py                # Step 2
│   ├── few_shot.py                 # Step 3
│   ├── cot.py                      # Step 4
│   └── roles.py                    # Step 5
├── templates/
│   └── prompt_templates.py         # Step 6
├── chains/
│   └── topic_pipeline.py           # Step 7
├── memory/
│   └── memory_store.py             # Step 8
└── agents/
    ├── tools.py                    # Step 9 — tool definitions
    └── agent.py                    # Step 9 — ReAct agent
```

## Prerequisites

- Python 3.11
- [LM Studio](https://lmstudio.ai/) running locally
- Qwen 3.5 9B model loaded in LM Studio, server started on `http://localhost:1234/v1`

## Installation

```bash
pip install langchain-openai langchain-core langgraph
```

## Running

1. Start LM Studio and load the Qwen 3.5 9B model on the local server tab (default port `1234`).
2. From the project root:

```bash
python3.11 main.py
```

3. Enter your name on first run — a learner profile is created at `data/learner_profile.json` and persists across sessions.

## Tools (Step 9)

| Tool | Purpose |
|------|---------|
| `calculator` | Safe arithmetic expression evaluator (AST-based, no `eval`) |
| `complexity_estimator` | Estimates operation count for a given input size and Big-O class |
| `subnet_decoder` | Decodes CIDR notation into network/broadcast address and host range |
| `study_planner` | Generates a day-by-day study schedule across subjects |
| `topic_summarizer` | Summarizes pasted study material into bullet points |

## Known Limitations

- Requires LM Studio running locally; the app will error out on connection if it isn't.
- Response quality depends on the local model's quantization — occasional token-level artifacts are possible with smaller quantized models.
- Learner profile is stored in a single local JSON file — no multi-user support.

## Future Enhancements

- RAG integration over course textbooks/notes
- Vector database for document-based Q&A
- Web-based UI (Streamlit/Gradio) in place of the console interface
