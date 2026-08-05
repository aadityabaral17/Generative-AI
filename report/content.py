"""
report/content.py
------------------
The full text of the project report, expressed as a list of blocks so that
the DOCX and PDF renderers produce identical documents from one source.

Block forms:
    ("chapter", "CHAPTER 1", "INTRODUCTION")
    ("h2", "1.1 Purpose of the AI Academic Tutor")
    ("h3", "2.2.1 Configuration Module")
    ("p",  "paragraph text ...")
    ("bullets", ["item", "item"])
    ("numbers", ["item", "item"])
    ("fig", "fig01_architecture.png", "System Architecture", width_inches)
    ("table", "Caption", [header_row, row, row, ...], [col widths])
    ("pagebreak",)
"""

TITLE = "AI-Powered Academic Tutor for Personalized Learning and Exam Preparation"

# Real names and roll numbers live in report/authors_local.py, which is not
# committed — this repository is public. Create that file with an AUTHORS list
# to have them appear on the title page; otherwise placeholders are used.
try:
    from authors_local import AUTHORS
except ImportError:
    AUTHORS = [
        "Student Name (Roll Number)",
        "Student Name (Roll Number)",
        "Student Name (Roll Number)",
        "Student Name (Roll Number)",
    ]

UNIVERSITY = "POKHARA UNIVERSITY"
SCHOOL = "School of Engineering"
FACULTY = "Faculty of Science and Technology"
DEGREE = "Bachelor of Computer Engineering"
SUBMISSION_DATE = "August 2026"

ABSTRACT = (
    "This project presents the design and development of an AI-Powered Academic "
    "Tutor, a console-based intelligent learning system built using Python, "
    "LangChain and a locally hosted large language model. The system assists "
    "students in learning, revision and exam preparation through intelligent "
    "conversation, structured reasoning and tool-based assistance. All ten steps "
    "of the prescribed laboratory workflow are implemented: LLM API integration "
    "with session history, zero-shot prompting, few-shot prompting, "
    "chain-of-thought reasoning, role prompting, reusable prompt templates, "
    "sequential LangChain pipelines, a persistent memory system, an AI agent with "
    "five custom tools, and final integration into a single console application. "
    "The system additionally implements Retrieval Augmented Generation, which the "
    "laboratory specification lists as a future enhancement, allowing the tutor to "
    "answer strictly from the student's own syllabus, lecture notes and any "
    "document supplied at runtime. Generation runs on Qwen 3.5 9B served locally "
    "through LM Studio, while retrieval uses a persistent Chroma vector store with "
    "384-dimensional embeddings produced locally by the all-MiniLM-L6-v2 sentence "
    "transformer, so the application runs entirely offline with no API key and no "
    "usage quota. The modular architecture keeps each laboratory step in its own "
    "package, making the system straightforward to extend and to assess. Results "
    "demonstrate that the tutor explains academic concepts accurately, generates "
    "consistently formatted quizzes, solves problems step by step, retains learner "
    "context across sessions, selects the correct tool for multi-step requests, and "
    "declines to answer questions that its indexed documents do not cover."
)

# ─────────────────────────────────────────────
# Body
# ─────────────────────────────────────────────
BODY = [

    # ── CHAPTER 1 ────────────────────────────
    ("chapter", "CHAPTER 1", "INTRODUCTION"),

    ("h2", "1.1 Purpose of the AI Academic Tutor"),
    ("p",
     "The rapid advancement of artificial intelligence has opened new possibilities "
     "in education. Traditional classroom instruction is delivered at a single pace "
     "to a large group, so a student who misses a foundational idea often carries "
     "that gap forward into later topics. Textbooks and recorded lectures are "
     "available on demand but cannot answer a specific question, and a student "
     "revising at midnight before an examination rarely has access to a teacher."),
    ("p",
     "The purpose of this project is to build a tutor that is available at any hour, "
     "answers in the student's own words, and can be interrogated repeatedly without "
     "impatience. The system explains academic concepts in simple language, generates "
     "practice quizzes, solves problems with visible reasoning, maintains context "
     "across a conversation, and retrieves answers from the student's own study "
     "material. It is delivered as a console application, which keeps the focus on "
     "the language-model techniques being studied rather than on interface design."),

    ("h2", "1.2 Importance of Personalized Learning"),
    ("p",
     "Personalized learning recognises that every student has different strengths, "
     "weaknesses and pace. A tutor that remembers what a student has already studied "
     "can avoid repeating it; a tutor that remembers where a student struggled can "
     "return to that material deliberately. This is difficult to achieve in a "
     "classroom with a high student-to-teacher ratio, but it is natural for software "
     "that keeps a profile for each learner."),
    ("p",
     "The system developed in this project stores the student's name, the number of "
     "sessions completed, the topics studied and the areas flagged as weak. This "
     "profile persists to disk between runs, so the tutor greets a returning student "
     "by name, recalls the topic of the previous session and highlights the material "
     "that still needs revision. Personalisation here is not cosmetic: the stored "
     "profile changes what the student is shown at the start of every session."),

    ("h2", "1.3 Objectives"),
    ("numbers", [
        "To design and develop a console-based AI-powered academic tutor using "
        "Python and LangChain that assists students in learning, revision and "
        "examination preparation through intelligent conversation.",

        "To implement and compare multiple prompt engineering techniques, including "
        "zero-shot, few-shot, chain-of-thought and role-based prompting, and to "
        "demonstrate the effect each technique has on the structure and accuracy of "
        "the generated response.",

        "To build reusable prompt templates and sequential LangChain pipelines so "
        "that a single topic can be transformed into an explanation, a set of "
        "revision notes and a quiz without further input from the student.",

        "To implement a persistent memory system that tracks the learner's identity, "
        "studied topics and weak areas across multiple sessions, and an AI agent "
        "capable of selecting and executing tools for multi-step requests.",

        "To implement a Retrieval Augmented Generation pipeline that grounds the "
        "tutor's answers in the student's own syllabus, lecture notes and uploaded "
        "documents, and that declines to answer when the material does not cover "
        "the question.",
    ]),

    ("pagebreak",),

    # ── CHAPTER 2 ────────────────────────────
    ("chapter", "CHAPTER 2", "SYSTEM DESIGN"),

    ("h2", "2.1 System Architecture"),
    ("p",
     "The application follows a modular, layered architecture in which each "
     "laboratory step occupies its own Python package. The console interface in "
     "main.py is the only entry point and is responsible solely for presenting the "
     "menu, collecting input and displaying results; it contains no prompt text and "
     "no model configuration of its own. Every menu option delegates to a function "
     "in the package that owns that technique."),
    ("p",
     "This separation is deliberate. It means that a reader assessing a particular "
     "laboratory step can open exactly one package to find its implementation, and "
     "it means a technique can be modified without touching the interface. A single "
     "configuration module, config.py, owns the connection to the language model, so "
     "the model or its parameters can be changed in one place."),

    ("fig", "fig01_architecture.png", "System Architecture", 6.1),

    ("h2", "2.2 Module Breakdown"),

    ("h3", "2.2.1 Configuration Module (config.py)"),
    ("p",
     "The configuration module creates the connection to the language model and "
     "defines the tutor persona. Qwen 3.5 9B is served locally by LM Studio through "
     "an OpenAI-compatible HTTP interface, so the standard ChatOpenAI client is "
     "pointed at http://localhost:1234/v1 rather than at a hosted endpoint. Because "
     "the model runs on the student's own machine there is no API key to protect and "
     "no request quota to exhaust. The module also holds the system prompt that "
     "defines the tutor's behaviour and a block of verified reference facts used to "
     "reduce hallucination on complexity classes and protocol details."),

    ("h3", "2.2.2 Prompts Module (prompts/)"),
    ("p",
     "The prompts package contains one file per prompting technique. zero_shot.py "
     "implements explanation, summarisation and simplification using instructions "
     "alone. few_shot.py embeds fully worked question-and-answer examples so that "
     "the model reproduces an exact output format, and additionally parses that "
     "format back into structured records. cot.py forces the model to expose its "
     "reasoning before committing to an answer, both for word problems and for "
     "line-by-line code tracing. roles.py defines four tutor personas as system "
     "messages and swaps the active persona into the conversation history."),

    ("h3", "2.2.3 Templates Module (templates/)"),
    ("p",
     "The templates module defines four reusable ChatPromptTemplate objects for "
     "explanations, quizzes, revision notes and study plans. Each template declares "
     "named placeholders in curly-brace syntax that are substituted at call time, "
     "separating the structure of a prompt from the values it is used with."),

    ("h3", "2.2.4 Chains Module (chains/)"),
    ("p",
     "The chains module builds a sequential pipeline using LangChain Expression "
     "Language. The pipe operator composes a prompt template, the language model and "
     "an output parser into a single runnable, and three such runnables are executed "
     "in order so that a topic becomes an explanation, the explanation becomes "
     "revision notes, and the notes become a quiz. Each stage receives the previous "
     "stage's output, so the quiz tests the explanation actually produced rather "
     "than the topic in general."),

    ("h3", "2.2.5 Memory Module (memory/)"),
    ("p",
     "The memory module implements two complementary forms of memory. "
     "memory_store.py provides persistence: the learner profile is read from a JSON "
     "file at startup and written back on exit, carrying the student's name, session "
     "count, studied topics and weak areas. Within a single run, conversation "
     "context is maintained by appending each exchange to a message list that is "
     "sent with every subsequent request, giving the model the full history when "
     "answering follow-up questions."),

    ("h3", "2.2.6 Agents Module (agents/)"),
    ("p",
     "The agents module defines five tools using the LangChain tool decorator, which "
     "derives a JSON schema from each function signature and docstring so the model "
     "knows what arguments to supply. A ReAct agent built with LangGraph receives "
     "the request together with the tool schemas, decides which tool to invoke, "
     "executes it, and composes a final answer from the returned result. The "
     "calculator evaluates arithmetic by walking a parsed abstract syntax tree "
     "rather than calling eval, so arbitrary code cannot be executed."),

    ("h3", "2.2.7 RAG Module (rag/)"),
    ("p",
     "The retrieval module implements Retrieval Augmented Generation over two "
     "separate collections. document_loader.py reads PDF, TXT and DOCX files, tags "
     "each with subject, document type and unit metadata derived from the folder and "
     "file name, and splits them into overlapping chunks. vector_store.py embeds "
     "those chunks locally and persists them in Chroma. rag_engine.py performs "
     "metadata-filtered retrieval and grounded generation over the course materials, "
     "while uploads.py provides the same capability for documents supplied at "
     "runtime, keeping them in their own collection so the two cannot interfere."),

    ("h2", "2.3 Data Flow Diagram"),
    ("p",
     "The data flow diagram traces a single interaction from the student's keystroke "
     "to the displayed answer. The student selects a menu option and enters a query. "
     "The main controller routes the request to the module that owns the selected "
     "technique. Prompt-based options construct a prompt and call the model directly. "
     "Chain and agent options run several model calls in sequence, with the agent "
     "additionally executing a tool between calls."),
    ("p",
     "Retrieval options take a different path: the question is first embedded into a "
     "vector, the Chroma index is searched under a metadata filter that restricts "
     "results to the chosen subject or document, and the retrieved passages are "
     "injected into the prompt as grounding context before generation. In every case "
     "the response is printed to the console, and the learner profile is updated with "
     "the topic studied and any weak area flagged."),

    ("fig", "fig02_dataflow.png", "Data Flow Diagram", 5.6),

    ("pagebreak",),

    # ── CHAPTER 3 ────────────────────────────
    ("chapter", "CHAPTER 3", "IMPLEMENTATION DETAILS"),

    ("h2", "3.1 LLM API Integration"),
    ("p",
     "The application connects to a Qwen 3.5 9B model served locally by LM Studio. "
     "LM Studio exposes an OpenAI-compatible HTTP interface, which allows the "
     "standard langchain-openai ChatOpenAI client to be used unchanged by pointing "
     "its base URL at the local server. This choice removes the two practical "
     "obstacles of a hosted API in a laboratory setting: there is no secret key that "
     "could be committed to version control, and there is no daily request quota to "
     "exhaust during testing."),
    ("p",
     "Session-based conversation history is maintained as a list of message "
     "dictionaries. The list opens with the system message that defines the active "
     "tutor persona, and each user message and model reply is appended in turn. The "
     "entire list is sent with every request, which is what allows the tutor to "
     "resolve follow-up questions that refer back to earlier turns. Responses are "
     "streamed token by token and printed as they arrive, so the student sees the "
     "answer forming rather than waiting for a complete reply."),

    ("fig", "fig03_main_menu.png",
     "Console startup, personalised greeting and main menu", 6.3),
    ("fig", "fig04_api_code.png",
     "config.py — connecting to the locally hosted model", 6.1),

    ("h2", "3.2 Zero-Shot Prompting"),
    ("p",
     "Zero-shot prompting supplies a clear instruction with no worked examples, "
     "relying entirely on the precision of the wording. Three functions are "
     "implemented in prompts/zero_shot.py, corresponding to the three tasks required "
     "by the laboratory specification. explain_topic asks for a definition, the "
     "reason the topic matters and one key fact, bounded to 120 words. "
     "summarize_material reduces supplied text to five examination-relevant bullet "
     "points and is instructed to use only the information given. simplify_concept "
     "requests an everyday analogy suitable for a first-year student."),
    ("p",
     "All three are reachable from the first menu option. Because summarisation "
     "operates on a body of text rather than a short phrase, the console accepts "
     "either pasted material terminated by a blank line or the path to a text file, "
     "which avoids the awkwardness of typing several paragraphs at a prompt."),

    ("fig", "fig05_zero_shot.png",
     "Zero-shot explanation generated from an instruction alone", 6.3),
    ("fig", "fig06_zeroshot_code.png",
     "prompts/zero_shot.py — the three zero-shot tasks", 6.1),

    ("h2", "3.3 Few-Shot Prompting"),
    ("p",
     "Few-shot prompting improves the consistency of output structure by embedding "
     "complete worked examples in the prompt. Two fully formatted examples are "
     "defined in prompts/few_shot.py, each showing a question, four options labelled "
     "A to D, the correct answer on its own line and a one-sentence explanation. The "
     "model reproduces this layout reliably across topics, which is the property "
     "that makes the output machine-readable."),
    ("p",
     "That property is then exploited: parse_quiz reads the generated text back into "
     "structured records of question, options, answer and explanation. The parser "
     "tolerates the small variations a locally hosted model produces, such as "
     "numbered or unnumbered question labels and explanations wrapped across several "
     "lines, and discards any question that arrives incomplete rather than "
     "presenting the student with a malformed item."),

    ("fig", "fig07_few_shot.png",
     "Few-shot quiz with the format fixed by the embedded examples", 6.3),
    ("fig", "fig08_fewshot_code.png",
     "prompts/few_shot.py — worked examples embedded in the prompt", 6.1),

    ("h2", "3.4 Chain-of-Thought Prompting"),
    ("p",
     "Chain-of-thought prompting instructs the model to articulate its reasoning "
     "before stating a conclusion. solve_problem in prompts/cot.py requires a "
     "numbered sequence of steps followed by a clearly labelled final answer, and "
     "explicitly forbids jumping straight to the result. This measurably improves "
     "accuracy on complexity analysis and multi-step arithmetic, where a model "
     "answering directly is liable to produce a plausible-looking but incorrect "
     "figure."),
    ("p",
     "The same module provides trace_execution, which applies the technique to code: "
     "the model walks a supplied function line by line, reporting the state change "
     "at each step before giving the final output. Both are available from the "
     "fourth menu option, with the code input accepting multiple lines."),

    ("fig", "fig09_cot.png",
     "Chain-of-thought reasoning with each step made explicit", 6.3),

    ("h2", "3.5 Role Prompting"),
    ("p",
     "Role prompting assigns a persona to the model through the system message. Four "
     "roles are defined in prompts/roles.py: a Programming Instructor who explains "
     "patiently with worked examples, a Technical Examiner who questions rigorously "
     "and one item at a time, a Study Coach who focuses on planning and motivation, "
     "and a Subject Expert who gives precise technical detail and states plainly "
     "when it is uncertain."),
    ("p",
     "Switching roles calls set_role, which replaces the system message at the head "
     "of the conversation history. Because the whole history is resent on each "
     "request, the new persona governs the entire conversation rather than only the "
     "next reply. The selected role is stored in the learner profile and restored on "
     "the next run, and is displayed in the menu header so the active persona is "
     "never ambiguous. The same question asked under different roles produces "
     "noticeably different answers in tone, depth and structure."),

    ("fig", "fig10_roles.png",
     "Switching to the Technical Examiner role and asking a question", 6.3),
    ("fig", "fig11_roles_code.png",
     "prompts/roles.py — personas defined as system messages", 6.1),

    ("h2", "3.6 Prompt Templates"),
    ("p",
     "Reusable prompts are defined with LangChain's ChatPromptTemplate, which "
     "declares named placeholders in curly-brace syntax and substitutes values at "
     "invocation. Four templates are provided: an explanation template taking a "
     "topic and difficulty level, a quiz template taking a topic, question count and "
     "difficulty, a revision-notes template taking a topic and examination type, and "
     "a study-plan template taking subjects, duration and daily study hours."),
    ("p",
     "Keeping prompt structure in template objects rather than in formatted strings "
     "scattered through the interface means the wording of a prompt can be improved "
     "in one place, and the same template can be reused with different values "
     "without duplication."),

    ("fig", "fig12_templates.png",
     "Revision notes produced from a reusable template", 6.3),
    ("fig", "fig13_template_code.png",
     "templates/prompt_templates.py — templates with named placeholders", 6.1),

    ("h2", "3.7 LangChain Chains"),
    ("p",
     "The sequential pipeline is built in chains/topic_pipeline.py using LangChain "
     "Expression Language. Each stage follows the pattern prompt template, model, "
     "output parser, composed with the pipe operator into a single runnable object. "
     "Three stages run in order: the explanation chain turns a topic into a plain "
     "explanation, the notes chain turns that explanation into structured revision "
     "notes, and the quiz chain turns those notes into multiple-choice questions."),
    ("p",
     "Passing each output forward as the next input is what distinguishes a chain "
     "from three unrelated calls. Because the quiz is derived from the notes, and "
     "the notes from the explanation, the questions test the material the student "
     "has just been shown rather than general knowledge of the topic."),

    ("fig", "fig14_pipeline.png",
     "Sequential pipeline: topic to explanation to notes to quiz", 6.3),
    ("fig", "fig16_chain_code.png",
     "chains/topic_pipeline.py — LCEL composition and sequential execution", 6.1),

    ("h2", "3.8 Memory System"),
    ("p",
     "Persistence is implemented in memory/memory_store.py using the JSON module. "
     "The profile records the student's name, a session counter, the list of topics "
     "studied, the areas flagged as weak and the preferred tutor role. It is loaded "
     "before the menu is shown and written back on exit, with the session counter "
     "incremented and the timestamp refreshed."),
    ("p",
     "The stored profile drives a personalised greeting: a returning student is "
     "addressed by name, told which session this is, reminded of the topic studied "
     "last time and shown the areas still marked for revision. Topics are recorded "
     "automatically whenever a topic is explained or run through the pipeline, with "
     "duplicates suppressed. Weak areas are recorded at the end of a quiz, where the "
     "student is asked whether the subject should be flagged for revision, so the "
     "profile reflects a deliberate judgement rather than a guess."),

    ("fig", "fig15_memory.png",
     "Personalised greeting reconstructed from the stored profile", 6.3),

    ("h2", "3.9 Agents and Tools"),
    ("p",
     "The agent is built with LangGraph's ReAct implementation. Five tools are "
     "declared with the LangChain tool decorator, which generates a JSON schema from "
     "each function's signature and docstring so the model can call it with correctly "
     "typed arguments. The calculator evaluates arithmetic expressions by walking a "
     "parsed abstract syntax tree and permitting only arithmetic operator nodes, "
     "which avoids the code-execution risk of eval. The complexity estimator reports "
     "the operation count for a given input size and complexity class. The subnet "
     "decoder expands CIDR notation into network address, broadcast address and "
     "usable host range. The study planner produces a day-by-day schedule, and the "
     "topic summariser condenses supplied material into bullet points."),
    ("p",
     "The execution loop is the agent pattern: the model receives the request "
     "together with the tool schemas and decides whether a tool is needed; if so the "
     "named tool is executed and its result is appended to the message history as a "
     "tool message; the model then produces a final answer grounded in that result. "
     "Arithmetic and network calculations are therefore computed rather than "
     "estimated, which is the point of giving a language model tools at all."),

    ("fig", "fig17_agent.png",
     "Agent selecting the subnet decoder tool for a CIDR request", 6.3),
    ("fig", "fig18_tools_code.png",
     "agents/tools.py — the calculator tool and its safe evaluator", 6.1),

    ("h2", "3.10 Retrieval Augmented Generation"),
    ("p",
     "Retrieval Augmented Generation grounds the model's answers in retrieved "
     "documents rather than in its parameters alone. It is listed in the laboratory "
     "specification as a future enhancement and has been implemented here in full, "
     "in two forms."),
    ("p",
     "During ingestion, document_loader.py reads PDF, TXT and DOCX files and tags "
     "every chunk with the subject taken from its folder, the document type, and the "
     "unit number inferred from the file name. Text is split into 800-character "
     "chunks with 100 characters of overlap, so a sentence spanning a boundary is "
     "not lost to either side. vector_store.py encodes each chunk into a "
     "384-dimensional vector using the all-MiniLM-L6-v2 sentence transformer running "
     "locally, and persists the vectors in a Chroma collection so that the index "
     "survives between runs and does not need rebuilding at every start."),
    ("p",
     "During retrieval the question is embedded into the same vector space and the "
     "index is searched under a metadata filter. This filter is what makes the "
     "grounding trustworthy: a question asked in the Generative AI mode can only "
     "match chunks tagged with that subject, and a question asked about an uploaded "
     "document can only match chunks carrying that document's identifier. The "
     "retrieved passages are assembled into a context block and injected into a "
     "prompt that instructs the model to answer only from that context and to say so "
     "plainly when the material does not cover the question."),
    ("p",
     "The second form allows a student to supply any document at runtime. The file "
     "is validated for type and size, stored under a generated identifier rather "
     "than the name supplied by the user, chunked and embedded into a separate "
     "collection, and recorded in a manifest. Keeping uploads in their own "
     "collection means re-indexing the course materials cannot disturb them. "
     "Questions are then answered from that one document alone."),

    ("fig", "fig19_rag_genai.png",
     "Grounded answer drawn from the indexed course materials", 6.3),
    ("fig", "fig20_rag_add.png",
     "Adding a document to the retrieval index at runtime", 6.3),
    ("fig", "fig21_rag_ask.png",
     "Question answered from the added document, with sources reported", 6.3),
    ("fig", "fig22_rag_code.png",
     "rag/uploads.py — the grounded prompt that refuses outside knowledge", 6.1),
    ("fig", "fig23_retriever_code.png",
     "rag/vector_store.py — metadata filtering that scopes retrieval", 6.1),

    ("pagebreak",),

    # ── CHAPTER 4 ────────────────────────────
    ("chapter", "CHAPTER 4", "RESULTS AND OBSERVATIONS"),

    ("h2", "4.1 Summary of Implemented Features"),
    ("p",
     "Table 4.1 lists every feature implemented, the menu option that demonstrates "
     "it and the source file that contains it."),

    ("table", "Summary of Implemented Features",
     [["Step", "Feature", "Menu", "Implementation"],
      ["1", "LLM API integration with streaming and session history", "9",
       "config.py, main.py"],
      ["2", "Zero-shot prompting: explain, simplify, summarise", "1",
       "prompts/zero_shot.py"],
      ["3", "Few-shot prompting with format parsing", "3",
       "prompts/few_shot.py"],
      ["4", "Chain-of-thought reasoning and code tracing", "4",
       "prompts/cot.py"],
      ["5", "Role prompting across four tutor personas", "5",
       "prompts/roles.py"],
      ["6", "Reusable prompt templates with substitution", "6",
       "templates/prompt_templates.py"],
      ["7", "Sequential LangChain pipeline", "7",
       "chains/topic_pipeline.py"],
      ["8", "Persistent learner profile and conversation memory", "all",
       "memory/memory_store.py"],
      ["9", "ReAct agent with five custom tools", "8",
       "agents/tools.py, agents/agent.py"],
      ["10", "Single integrated console application", "—", "main.py"],
      ["+", "RAG over course materials (beyond specification)", "10, 11",
       "rag/rag_engine.py"],
      ["+", "RAG over documents added at runtime", "12", "rag/uploads.py"]],
     [0.5, 2.6, 0.6, 2.2]),

    ("h2", "4.2 Mapping to the Evaluation Criteria"),
    ("p",
     "Table 4.2 maps each criterion in the laboratory evaluation scheme to the "
     "evidence that demonstrates it, so that each can be verified directly from a "
     "running session."),

    ("table", "Evaluation Criteria and Supporting Evidence",
     [["#", "Criterion", "Marks", "Evidence in the running system"],
      ["1", "LLM API integration", "10",
       "Menu 9. Streaming reply; follow-up question answered from history."],
      ["2", "Zero-shot prompting", "10",
       "Menu 1. All three tasks: explain, simplify, summarise."],
      ["3", "Few-shot prompting", "10",
       "Menu 3. Identical option format across topics; parsed back to records."],
      ["4", "Chain-of-thought reasoning", "10",
       "Menu 4. Numbered steps then final answer; code traced line by line."],
      ["5", "Role prompting", "10",
       "Menu 5. Four personas; same question answered differently per role."],
      ["6", "Prompt templates", "10",
       "Menu 6. Four templates; values substituted at run time."],
      ["7", "LangChain chains", "15",
       "Menu 7. Three LCEL stages; each output feeds the next."],
      ["8", "Memory system", "10",
       "Startup greeting: name, session number, last topic, weak areas."],
      ["9", "Agents and tools", "10",
       "Menu 8. Tool selected and executed; result used in the answer."],
      ["10", "Final system integration", "5",
       "One console application; twelve modes; modular packages."],
      ["", "Total", "100", ""]],
     [0.35, 1.75, 0.55, 3.25]),

    ("h2", "4.3 System Behaviour"),
    ("p",
     "The tutor behaved consistently across all twelve menu options during testing. "
     "The application starts by connecting to the local model, greets the returning "
     "student by name with the correct session number and previously studied topic, "
     "and displays the menu with the active tutor role in the header. Invalid menu "
     "input is rejected without terminating the session, and every mode returns to "
     "the menu rather than exiting."),
    ("p",
     "Because both the language model and the embedding model run locally, the "
     "system operates with no network connection and no API key. The practical cost "
     "is latency: a short zero-shot explanation returns in a few seconds, while the "
     "three-stage pipeline takes appreciably longer because it performs three model "
     "calls in sequence. The embedding model is loaded once on first use and reused "
     "thereafter."),

    ("h2", "4.4 Output Analysis"),

    ("h3", "4.4.1 Effect of Prompting Technique"),
    ("p",
     "The three prompting techniques produced clearly distinguishable output. "
     "Zero-shot prompting gave well-structured prose explanations but with some "
     "variation in layout between runs. Few-shot prompting removed that variation "
     "almost entirely: with two worked examples in the prompt, the option labels, "
     "answer line and explanation line appeared in the same positions on every "
     "topic tested, which is precisely why the output can be parsed reliably. "
     "Chain-of-thought prompting changed the content rather than the format, "
     "producing correct results on complexity questions where a direct answer was "
     "occasionally wrong."),

    ("h3", "4.4.2 Role Persona Differentiation"),
    ("p",
     "Asking the same question under each of the four roles produced measurably "
     "different answers. The Programming Instructor explained with an analogy and a "
     "worked example; the Technical Examiner answered briefly and immediately posed "
     "a follow-up question; the Study Coach framed the topic in terms of examination "
     "importance and revision strategy; the Subject Expert supplied precise "
     "technical detail. This confirms that the persona is genuinely governing the "
     "response and not merely a label."),

    ("h3", "4.4.3 Memory Persistence"),
    ("p",
     "The learner profile persisted correctly across sessions. The session counter "
     "incremented on each exit, studied topics accumulated without duplication, and "
     "a subject flagged after a quiz appeared in the following session's greeting as "
     "an area to review. Because the profile is written on exit, a session ended "
     "with an interrupt does not record its progress; this is stated explicitly to "
     "the user when it happens."),

    ("h3", "4.4.4 Agent Tool Selection"),
    ("p",
     "The agent routed requests to the correct tool in every case tested. A CIDR "
     "request invoked the subnet decoder and the reported network and broadcast "
     "addresses matched a manual calculation. Complexity estimation and study "
     "planning requests invoked their respective tools with correctly extracted "
     "arguments. General knowledge questions bypassed the tools entirely and were "
     "answered directly, which is the desired behaviour."),

    ("h3", "4.4.5 Retrieval Accuracy and Refusal"),
    ("p",
     "Retrieval quality depended noticeably on how a question was phrased. Questions "
     "written as complete sentences retrieved more relevant passages than single "
     "keywords, because the embedding of a full question is closer in vector space "
     "to the embedding of an explanatory passage than a bare term is. Restricting a "
     "query to a single unit improved precision further when the topic appeared in "
     "several units."),
    ("p",
     "The refusal behaviour was tested deliberately by asking an uploaded document a "
     "question it could not answer. The system replied that the material did not "
     "cover the question instead of answering from general knowledge, which is the "
     "behaviour that makes a grounded system trustworthy. Retrieval is additionally "
     "filtered a second time in application code after the vector search, so a "
     "chunk from another subject or document cannot reach the prompt even if the "
     "index filter were bypassed."),

    ("h3", "4.4.6 Additional Web Interface"),
    ("p",
     "Although the laboratory specification requires a console application and lists "
     "a web interface only as a future enhancement, a browser-based interface was "
     "also implemented over the same modules as an extension exercise. It calls the "
     "identical functions used by the console application, so the two interfaces "
     "cannot diverge in behaviour. The console application remains the deliverable "
     "for this laboratory and is the interface used for demonstration."),

    ("pagebreak",),

    # ── CHAPTER 5 ────────────────────────────
    ("chapter", "CHAPTER 5", "LIMITATIONS"),

    ("h2", "5.1 Dependence on the Local Model Server"),
    ("p",
     "The application requires LM Studio to be running with the Qwen 3.5 9B model "
     "loaded before it starts. If the server is unavailable the connection fails and "
     "the error message directs the user to start it. Running the model locally "
     "removes API keys and quotas, but it transfers the requirement onto the "
     "student's hardware: the model occupies several gigabytes of memory and "
     "responds more slowly than a hosted service."),

    ("h2", "5.2 Model Quality and Output Variability"),
    ("p",
     "A nine-billion-parameter quantised model is smaller than the hosted models "
     "used in commercial products, and this shows in two ways. Complex reasoning is "
     "occasionally shallow, and instruction following is imperfect, so the model "
     "sometimes emits formatting characters despite being told to produce plain "
     "text. The application compensates by stripping such markers before display and "
     "by discarding quiz items that do not parse, but the underlying variability "
     "remains."),

    ("h2", "5.3 Retrieval Constraints"),
    ("p",
     "Semantic search fails when the wording of a question differs greatly from the "
     "wording of the source material, since retrieval is based on vector similarity "
     "rather than meaning as such. Scanned PDFs without a digital text layer cannot "
     "be read, as extraction depends on embedded text and no optical character "
     "recognition is performed. Re-indexing the course materials rebuilds the "
     "collection in full, which is acceptable at the present scale but would not "
     "suit a large or frequently updated corpus."),

    ("h2", "5.4 Console Interface Limitations"),
    ("p",
     "A terminal cannot display formatted equations, diagrams or syntax-highlighted "
     "code, and it offers no file picker, so documents are supplied by typing or "
     "dragging in a path. Long answers scroll away and cannot be revisited except by "
     "scrolling back. These are accepted trade-offs of the console format required "
     "for this laboratory."),

    ("h2", "5.5 Single-User Memory Model"),
    ("p",
     "The learner profile is a single JSON file describing one student, so the "
     "application cannot serve several learners on one machine without overwriting "
     "one another's history. Conversation history within a session grows without "
     "bound and would eventually approach the model's context limit during a very "
     "long conversation. There is no facility to export or review the full learning "
     "history beyond the summary shown at startup."),

    ("pagebreak",),

    # ── CHAPTER 6 ────────────────────────────
    ("chapter", "CHAPTER 6", "FUTURE ENHANCEMENTS"),

    ("h2", "6.1 Incremental and Hybrid Retrieval"),
    ("p",
     "Retrieval could be improved by adding documents to the index incrementally "
     "instead of rebuilding it, and by combining vector similarity with keyword "
     "search so that exact terms such as protocol names or function names are "
     "matched reliably alongside semantic matches. Re-ranking the retrieved "
     "passages before they enter the prompt would further improve precision."),

    ("h2", "6.2 Automatic Weak-Area Detection"),
    ("p",
     "At present a weak area is recorded when the student confirms it at the end of "
     "a quiz. Scoring answers automatically would allow the system to identify weak "
     "areas without asking, to track a score history per topic, and to raise or "
     "lower question difficulty according to performance, moving the system towards "
     "genuinely adaptive learning."),

    ("h2", "6.3 Multimodal Input"),
    ("p",
     "Accepting images would let a student photograph handwritten notes, a printed "
     "examination question or a diagram and ask the tutor about it. Combined with "
     "optical character recognition this would also remove the present limitation on "
     "scanned PDFs, which cannot currently be indexed."),

    ("h2", "6.4 Multi-User Support"),
    ("p",
     "Replacing the single JSON profile with a small database and adding "
     "identification at startup would allow several students to use one installation "
     "while keeping separate histories. A teacher-facing summary could then "
     "aggregate weak areas across a class to show which topics need revisiting in "
     "lectures."),

    ("h2", "6.5 Evaluation Harness"),
    ("p",
     "A set of questions with known answers, run automatically against the system, "
     "would allow changes to prompts or retrieval settings to be measured rather "
     "than judged by impression. This would make it possible to compare chunk sizes, "
     "retrieval depths and prompt wordings on evidence."),

    ("pagebreak",),

    # ── CHAPTER 7 ────────────────────────────
    ("chapter", "CHAPTER 7", "CONCLUSION"),
    ("p",
     "This project set out to build a console-based academic tutor that demonstrates "
     "the full sequence of techniques covered in the laboratory, and it achieves "
     "that objective. All ten prescribed steps are implemented and each is reachable "
     "from a single menu option: the application connects to a language model and "
     "maintains conversation history, applies zero-shot, few-shot, chain-of-thought "
     "and role-based prompting, uses reusable templates, runs a three-stage "
     "sequential chain, persists a learner profile between sessions, and drives an "
     "agent that selects and executes tools."),
    ("p",
     "Beyond the specification, the system implements Retrieval Augmented Generation "
     "in two forms, over the student's indexed course materials and over any "
     "document supplied at run time. Both are scoped by metadata filtering and both "
     "refuse to answer when the material does not support an answer, which is what "
     "separates a grounded system from one that merely sounds confident."),
    ("p",
     "The clearest lesson from building the system concerns prompt design. The same "
     "model, asked the same question, produces markedly different output depending "
     "on how the request is framed: worked examples fix the structure of a response, "
     "an instruction to reason step by step improves correctness, and a system "
     "message reshapes tone and depth. Equally, grounding matters more than fluency. "
     "A model that answers from retrieved material and admits when it cannot is more "
     "useful to a student revising for an examination than one that always produces "
     "an answer, because only the former can be trusted without checking. Running "
     "the entire system locally, with no API key and no quota, made it practical to "
     "test these effects repeatedly during development."),

    ("pagebreak",),

    # ── REFERENCES ───────────────────────────
    ("chapter", "", "REFERENCES"),
    ("refs", [
        "T. B. Brown et al., \"Language Models are Few-Shot Learners,\" in "
        "Advances in Neural Information Processing Systems, vol. 33, 2020, "
        "pp. 1877–1901.",

        "J. Wei et al., \"Chain-of-Thought Prompting Elicits Reasoning in Large "
        "Language Models,\" in Advances in Neural Information Processing Systems, "
        "vol. 35, 2022, pp. 24824–24837.",

        "P. Lewis et al., \"Retrieval-Augmented Generation for Knowledge-Intensive "
        "NLP Tasks,\" in Advances in Neural Information Processing Systems, "
        "vol. 33, 2020, pp. 9459–9474.",

        "N. Reimers and I. Gurevych, \"Sentence-BERT: Sentence Embeddings using "
        "Siamese BERT-Networks,\" in Proceedings of the 2019 Conference on Empirical "
        "Methods in Natural Language Processing, 2019, pp. 3982–3992.",

        "A. Vaswani et al., \"Attention Is All You Need,\" in Advances in Neural "
        "Information Processing Systems, vol. 30, 2017, pp. 5998–6008.",

        "LangChain, \"LangChain Documentation.\" [Online]. Available: "
        "https://python.langchain.com/docs/",

        "Chroma, \"Chroma Documentation.\" [Online]. Available: "
        "https://docs.trychroma.com/",

        "LM Studio, \"LM Studio Documentation.\" [Online]. Available: "
        "https://lmstudio.ai/docs",
    ]),
]
