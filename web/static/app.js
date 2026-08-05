/* ─────────────────────────────────────────────
   ByteGuru — frontend
   No framework, no build step. Talks to the FastAPI
   routes in web/app.py, which delegate to the same
   modules the console app uses.
   ───────────────────────────────────────────── */

const $ = (sel) => document.querySelector(sel);
const el = (tag, cls, text) => {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
};

async function api(path, body) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await res.json().catch(() => ({ detail: "Unexpected server response." }));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

async function apiGet(path) {
  const res = await fetch(path);
  const data = await res.json().catch(() => ({ detail: "Unexpected server response." }));
  if (!res.ok) throw new Error(data.detail || res.statusText);
  return data;
}

/* Inline SVG marks — a tick and a cross, sized by the class on the node. */
function markIcon(kind, cls) {
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("fill", "none");
  svg.setAttribute("stroke", "currentColor");
  svg.setAttribute("stroke-width", "2.6");
  svg.setAttribute("stroke-linecap", "round");
  svg.setAttribute("stroke-linejoin", "round");
  svg.setAttribute("class", cls);
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute("d", kind === "tick" ? "M4 12.5l5.5 5.5L20 6.5" : "M6 6l12 12M18 6L6 18");
  svg.appendChild(path);
  return svg;
}

/* ── Theme ─────────────────────────────────── */
const THEME_KEY = "byteguru-theme";

function applyTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem(THEME_KEY, theme);
}

applyTheme(
  localStorage.getItem(THEME_KEY) ||
    (window.matchMedia("(prefers-color-scheme: light)").matches ? "light" : "dark")
);

$("#theme-toggle").addEventListener("click", () => {
  applyTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark");
});

/* ── Enter to submit ───────────────────────────
   Text inputs submit their form on Enter for free; textareas don't. This
   delegated handler gives every textarea the same behaviour, so typing a
   question and pressing Enter runs it.

   Shift+Enter still inserts a newline. Fields holding genuinely multi-line
   content (pasted material, code) opt out via data-multiline and submit with
   Cmd/Ctrl+Enter instead, so Enter can still break a line.
   ───────────────────────────────────────────── */
document.addEventListener("keydown", (e) => {
  if (e.key !== "Enter" || e.target.tagName !== "TEXTAREA") return;

  const node = e.target;
  // The chat box has its own handler that also guards against sending while
  // a reply is still streaming.
  if (node.id === "chat-input") return;

  const form = node.closest("form");
  if (!form) return;

  const multiline = node.dataset.multiline === "true";
  const submitting = multiline ? e.metaKey || e.ctrlKey : !e.shiftKey;
  if (!submitting) return;

  e.preventDefault();
  form.requestSubmit();
});

/* ── Navigation ────────────────────────────── */
const VIEWS = {
  tutor: ["Tutor", "Ask anything. Answers stream live from the local model."],
  tools: ["Study Tools", "Explanations, quizzes, reasoning, templates and chained workflows."],
  agent: ["Agent", "Multi-step requests, solved with tools."],
  genai: ["Generative AI", "Grounded strictly in your own syllabus and lecture notes."],
  docs: ["My Documents", "Upload a document and ask questions about it."],
};

$("#nav").addEventListener("click", (e) => {
  const btn = e.target.closest(".nav-item");
  if (!btn) return;
  const view = btn.dataset.view;

  document.querySelectorAll(".nav-item").forEach((n) => n.classList.toggle("is-active", n === btn));
  document.querySelectorAll(".view").forEach((v) => v.classList.toggle("is-active", v.id === `view-${view}`));

  $("#view-title").textContent = VIEWS[view][0];
  $("#view-sub").textContent = VIEWS[view][1];

  if (view === "genai" && !unitsLoaded) loadOutline();
  if (view === "docs") loadDocuments();
});

/* ── Status (Step 1 — is the LLM reachable?) ── */
async function refreshStatus() {
  const dot = $("#status .dot");
  const label = $("#status .status-text");
  try {
    const s = await apiGet("/api/status");
    if (s.llm.online && s.llm.model_loaded) {
      dot.className = "dot dot-ok";
      label.textContent = `${s.model} · ${s.indexed_chunks} chunks`;
    } else if (s.llm.online) {
      dot.className = "dot dot-off";
      label.textContent = `${s.model} not loaded in LM Studio`;
    } else {
      dot.className = "dot dot-off";
      label.textContent = "LM Studio offline";
    }
  } catch {
    dot.className = "dot dot-off";
    label.textContent = "Server unreachable";
  }
}

/* ── Profile (Step 8 — memory) ─────────────── */
async function loadProfile() {
  try {
    const { profile, greeting } = await apiGet("/api/profile");
    $("#profile-name").value = profile.name || "";
    $("#profile-meta").textContent = profile.name
      ? `${profile.sessions} sessions · ${profile.topics_covered.length} topics`
      : greeting;
  } catch {
    /* leave the placeholder in place */
  }
}

$("#profile-name").addEventListener("change", async (e) => {
  const name = e.target.value.trim();
  if (!name) return;
  const { profile } = await api("/api/profile", { name });
  $("#profile-meta").textContent =
    `${profile.sessions} sessions · ${profile.topics_covered.length} topics`;
});

/* ── Tutor chat (Steps 1 + 5) ──────────────── */
const SESSION_KEY = "byteguru-session";
let sessionId = localStorage.getItem(SESSION_KEY);
if (!sessionId) {
  sessionId = `s-${Date.now()}-${Math.random().toString(36).slice(2, 8)}`;
  localStorage.setItem(SESSION_KEY, sessionId);
}

let activeRole = localStorage.getItem("byteguru-role") || "instructor";
let streaming = false;

function renderRoles(roles) {
  const wrap = $("#role-chips");
  wrap.innerHTML = "";
  Object.entries(roles).forEach(([key, name]) => {
    const chip = el("button", "chip", name);
    chip.type = "button";
    chip.classList.toggle("is-active", key === activeRole);
    chip.addEventListener("click", () => {
      activeRole = key;
      localStorage.setItem("byteguru-role", key);
      wrap.querySelectorAll(".chip").forEach((c) => c.classList.toggle("is-active", c === chip));
      api("/api/profile", { preferred_role: key }).catch(() => {});
    });
    wrap.appendChild(chip);
  });
}

function chatEmptyState() {
  const empty = el("div", "empty");
  empty.id = "chat-empty";
  empty.appendChild(el("p", null, "Start a conversation."));
  empty.appendChild(el("p", "muted-sm", "Switching role changes how the tutor answers."));
  return empty;
}

async function restoreChat() {
  try {
    const { messages } = await apiGet(
      `/api/chat/history?session_id=${encodeURIComponent(sessionId)}`
    );
    if (!messages.length) return;
    messages.forEach((m) =>
      addMessage(m.role === "user" ? "You" : "ByteGuru", m.content)
    );
  } catch {
    /* an unreachable server is already surfaced by the status indicator */
  }
}

function addMessage(who, text, variant) {
  $("#chat-empty")?.remove();
  const msg = el("div", `msg ${who === "You" ? "msg-user" : ""} ${variant || ""}`.trim());
  msg.appendChild(el("span", "msg-role", who));
  const body = el("div", "msg-body", text);
  msg.appendChild(body);
  $("#chat").appendChild(msg);
  $("#chat").scrollTop = $("#chat").scrollHeight;
  return body;
}

async function sendChat(message) {
  addMessage("You", message);
  const body = addMessage("ByteGuru", "");
  const cursor = el("span", "cursor");
  body.appendChild(cursor);

  streaming = true;
  $("#chat-send").disabled = true;

  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message, session_id: sessionId, role: activeRole }),
    });
    if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail || res.statusText);

    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";
    let text = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });

      const frames = buffer.split("\n\n");
      buffer = frames.pop();
      for (const frame of frames) {
        const line = frame.trim();
        if (!line.startsWith("data:")) continue;
        const payload = JSON.parse(line.slice(5).trim());

        if (payload.error) throw new Error(payload.error);
        if (payload.token) {
          text += payload.token;
          body.textContent = text;
          body.appendChild(cursor);
          $("#chat").scrollTop = $("#chat").scrollHeight;
        }
      }
    }
    body.textContent = text || "(empty response)";
  } catch (err) {
    body.textContent = err.message;
    body.parentElement.classList.add("msg-error");
  } finally {
    cursor.remove();
    streaming = false;
    $("#chat-send").disabled = false;
  }
}

$("#chat-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const input = $("#chat-input");
  const message = input.value.trim();
  if (!message || streaming) return;
  input.value = "";
  input.style.height = "auto";
  sendChat(message);
});

$("#chat-input").addEventListener("input", (e) => {
  e.target.style.height = "auto";
  e.target.style.height = `${Math.min(e.target.scrollHeight, 160)}px`;
});

$("#chat-input").addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    $("#chat-form").requestSubmit();
  }
});

$("#chat-reset").addEventListener("click", async () => {
  await api("/api/chat/reset", { session_id: sessionId });
  $("#chat").innerHTML = "";
  $("#chat").appendChild(chatEmptyState());
});

/* ── Study Tools (Steps 2, 3, 4, 6, 7) ─────── */
const TOOLS = [
  {
    id: "explain",
    label: "Explain",
    technique: "Step 2 — Zero-shot prompting. Instructions only, no examples in the prompt.",
    // The three zero-shot tasks the lab asks for share one panel.
    endpoint: (v) => `/api/${v.mode}`,
    submit: "Run",
    fields: [
      { name: "mode", label: "Task", type: "select", value: "explain", reflow: true,
        options: [
          ["explain", "Explain a topic"],
          ["simplify", "Simplify a concept"],
          ["summarize", "Summarize material"],
        ] },
      { name: "topic", label: "Topic", type: "text", placeholder: "Transformer attention",
        showIf: (v) => v.mode !== "summarize" },
      { name: "text", label: "Material to summarize", type: "textarea",
        placeholder: "Paste study material here…", multiline: true,
        showIf: (v) => v.mode === "summarize" },
    ],
    render: (d) => [["Result", d.result]],
  },
  {
    id: "quiz",
    label: "Quiz",
    technique: "Step 3 — Few-shot prompting. Answer one question at a time and get scored.",
    endpoint: "/api/quiz/game",
    submit: "Start quiz",
    fields: [
      { name: "topic", label: "Topic", type: "text", placeholder: "Vector embeddings" },
      { name: "num_questions", label: "Questions", type: "number", value: 5, min: 1, max: 10 },
      { name: "difficulty", label: "Difficulty", type: "select", value: "intermediate",
        options: [["easy", "Easy"], ["intermediate", "Intermediate"], ["hard", "Hard"]] },
    ],
    // Rendered by the quiz game rather than the generic output blocks.
    play: (data) => startQuiz(data),
  },
  {
    id: "solve",
    label: "Solve",
    technique: "Step 4 — Chain-of-thought prompting. The model reasons step by step.",
    endpoint: (v) => (v.mode === "trace" ? "/api/trace" : "/api/solve"),
    submit: "Solve step by step",
    fields: [
      { name: "mode", label: "Task", type: "select", value: "solve", reflow: true,
        options: [
          ["solve", "Solve a problem"],
          ["trace", "Trace code execution"],
        ] },
      { name: "problem", label: "Problem", type: "textarea",
        placeholder: "Time complexity of a nested loop over n and n/2",
        showIf: (v) => v.mode !== "trace" },
      { name: "code", label: "Code", type: "textarea", multiline: true,
        placeholder: "def factorial(n):\n    return 1 if n == 0 else n * factorial(n - 1)",
        showIf: (v) => v.mode === "trace" },
    ],
    render: (d) => [["Solution", d.result]],
  },
  {
    id: "template",
    label: "Templates",
    technique: "Step 6 — Reusable prompt templates with dynamic input substitution.",
    endpoint: "/api/template",
    submit: "Run template",
    fields: [
      {
        name: "kind",
        label: "Template",
        type: "select",
        value: "explanation",
        reflow: true,
        options: [
          ["explanation", "Explanation"],
          ["quiz", "Quiz"],
          ["notes", "Revision notes"],
          ["plan", "Study plan"],
        ],
      },
      { name: "topic", label: "Topic", type: "text", placeholder: "Prompt engineering",
        showIf: (v) => v.kind !== "plan" },
      { name: "level", label: "Level", type: "select", value: "beginner",
        options: [["beginner", "Beginner"], ["intermediate", "Intermediate"], ["advanced", "Advanced"]],
        showIf: (v) => v.kind === "explanation" },
      { name: "difficulty", label: "Difficulty", type: "select", value: "intermediate",
        options: [["easy", "Easy"], ["intermediate", "Intermediate"], ["hard", "Hard"]],
        showIf: (v) => v.kind === "quiz" },
      { name: "num_questions", label: "Questions", type: "number", value: 3, min: 1, max: 10,
        showIf: (v) => v.kind === "quiz" },
      { name: "exam_type", label: "Exam type", type: "text", value: "Semester Exam",
        showIf: (v) => v.kind === "notes" },
      { name: "subjects", label: "Subjects", type: "text", placeholder: "LLMs, RAG, LangChain",
        showIf: (v) => v.kind === "plan" },
      { name: "duration", label: "Duration", type: "text", value: "1 week",
        showIf: (v) => v.kind === "plan" },
      { name: "daily_hours", label: "Hours / day", type: "number", value: 2, min: 1, max: 12,
        showIf: (v) => v.kind === "plan" },
    ],
    render: (d) => [["Output", d.result]],
  },
  {
    id: "pipeline",
    label: "Pipeline",
    technique: "Step 7 — LangChain chain. Topic → Explanation → Notes → Quiz, each stage feeding the next.",
    endpoint: "/api/pipeline",
    submit: "Run pipeline",
    fields: [{ name: "topic", label: "Topic", type: "text", placeholder: "Retrieval Augmented Generation" }],
    render: (d) => [
      ["Explanation", d.explanation],
      ["Revision notes", d.notes],
      ["Quiz", d.quiz],
    ],
  },
];

const toolState = {};
let activeTool = TOOLS[0];

function defaults(tool) {
  const values = {};
  tool.fields.forEach((f) => {
    values[f.name] = f.value !== undefined ? f.value : f.type === "number" ? 1 : "";
  });
  return values;
}

function buildField(field, values, onChange) {
  const wrap = el("div", "row-item");
  wrap.appendChild(el("label", "field-label", field.label));

  let input;
  if (field.type === "select") {
    input = el("select", "input");
    field.options.forEach(([value, label]) => {
      const opt = el("option", null, label);
      opt.value = value;
      input.appendChild(opt);
    });
  } else if (field.type === "textarea") {
    input = el("textarea", "input");
    input.rows = field.multiline ? 6 : 3;
    if (field.multiline) input.dataset.multiline = "true";
  } else {
    input = el("input", "input");
    input.type = field.type;
    if (field.min !== undefined) input.min = field.min;
    if (field.max !== undefined) input.max = field.max;
  }

  input.value = values[field.name];
  if (field.placeholder) input.placeholder = field.placeholder;
  input.addEventListener("input", () => onChange(field, input.value));
  if (field.type === "select") input.addEventListener("change", () => onChange(field, input.value));

  wrap.appendChild(input);
  return wrap;
}

function renderToolForm() {
  const tool = activeTool;
  const values = toolState[tool.id] || (toolState[tool.id] = defaults(tool));

  $("#tool-technique").textContent = tool.technique;
  const form = $("#tool-form");
  form.innerHTML = "";

  const row = el("div", "row");
  tool.fields
    .filter((f) => !f.showIf || f.showIf(values))
    .forEach((f) =>
      row.appendChild(
        buildField(f, values, (field, value) => {
          values[field.name] = value;
          if (field.reflow) renderToolForm();
        })
      )
    );
  form.appendChild(row);

  const submit = el("button", "btn btn-primary", tool.submit);
  submit.type = "submit";
  form.appendChild(submit);
}

function renderBlocks(container, blocks) {
  container.innerHTML = "";
  blocks.forEach(([label, text]) => {
    const wrap = el("div");
    wrap.appendChild(el("div", "output-label", label));
    wrap.appendChild(el("pre", "output", text));
    container.appendChild(wrap);
  });
}

function showLoading(container, text) {
  container.innerHTML = "";
  container.appendChild(el("div", "loading", text));
}

function showError(container, message) {
  container.innerHTML = "";
  container.appendChild(el("pre", "output error", message));
}

function renderToolChips() {
  const wrap = $("#tool-chips");
  wrap.innerHTML = "";
  TOOLS.forEach((tool) => {
    const chip = el("button", "chip", tool.label);
    chip.type = "button";
    chip.classList.toggle("is-active", tool.id === activeTool.id);
    chip.addEventListener("click", () => {
      activeTool = tool;
      exitQuiz();
      renderToolChips();
      renderToolForm();
    });
    wrap.appendChild(chip);
  });
}

$("#tool-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const tool = activeTool;
  const values = toolState[tool.id];
  const out = $("#tool-result");

  const required = tool.fields.find(
    (f) => f.type !== "number" && (!f.showIf || f.showIf(values)) && !String(values[f.name]).trim()
  );
  if (required) {
    showError(out, `${required.label} is required.`);
    return;
  }

  showLoading(out, tool.play ? "Writing your questions…" : "Generating…");
  try {
    // A tool whose endpoint depends on the selected mode passes a function.
    const url = typeof tool.endpoint === "function" ? tool.endpoint(values) : tool.endpoint;
    const data = await api(url, values);
    if (tool.play) tool.play(data);
    else renderBlocks(out, tool.render(data));
  } catch (err) {
    showError(out, err.message);
  }
});

/* ── Quiz game (Step 3, played interactively) ── */
const quiz = { items: [], index: 0, answers: [] };

/**
 * Hides the setup form while a quiz is running so the question card owns the
 * screen — otherwise every question sits below the form and needs scrolling.
 */
function setQuizMode(active) {
  $("#view-tools .panel").style.display = active ? "none" : "";
  $("#view-tools .chip-row").style.display = active ? "none" : "";
  $("#view-tools").scrollTop = 0;
}

function quizProgress() {
  const head = el("div", "quiz-head");
  head.appendChild(
    el("span", null, `Question ${quiz.index + 1} of ${quiz.items.length}`)
  );
  const correct = quiz.answers.filter((a) => a.correct).length;

  const right = el("div", "chip-row");
  right.appendChild(el("span", "quiz-score", `Score ${correct}/${quiz.answers.length}`));
  const quit = el("button", "btn btn-ghost btn-sm", "Quit");
  quit.type = "button";
  quit.addEventListener("click", exitQuiz);
  right.appendChild(quit);
  head.appendChild(right);

  const bar = el("div", "quiz-bar");
  const fill = el("div", "quiz-bar-fill");
  fill.style.width = `${(quiz.index / quiz.items.length) * 100}%`;
  bar.appendChild(fill);

  const wrap = el("div");
  wrap.appendChild(head);
  wrap.appendChild(bar);
  return wrap;
}

function renderQuestion() {
  const out = $("#tool-result");
  out.innerHTML = "";

  const item = quiz.items[quiz.index];
  const card = el("div", "quiz");
  card.appendChild(quizProgress());
  card.appendChild(el("div", "quiz-question", item.question));

  const options = el("div", "quiz-options");
  const buttons = [];

  item.options.forEach((option) => {
    const btn = el("button", "quiz-option");
    btn.type = "button";
    btn.appendChild(el("span", "quiz-key", option.key));
    btn.appendChild(el("span", "quiz-text", option.text));
    btn.appendChild(markIcon("tick", "quiz-mark mark-tick"));
    btn.appendChild(markIcon("cross", "quiz-mark mark-cross"));
    btn.addEventListener("click", () => answerQuestion(option.key, buttons, card));
    options.appendChild(btn);
    buttons.push({ key: option.key, node: btn });
  });

  card.appendChild(options);
  out.appendChild(card);
}

function answerQuestion(chosen, buttons, card) {
  const item = quiz.items[quiz.index];
  const isCorrect = chosen === item.answer;
  quiz.answers.push({ question: item.question, chosen, correct: isCorrect });

  buttons.forEach(({ key, node }) => {
    node.disabled = true;
    // Always reveal the right answer; mark the wrong pick only if one was made.
    if (key === item.answer) node.classList.add("is-correct");
    else if (key === chosen) node.classList.add("is-wrong");
    else node.classList.add("is-muted");
  });

  const verdict = el("div", `quiz-verdict ${isCorrect ? "ok" : "bad"}`);
  verdict.appendChild(
    el("div", "quiz-verdict-title", isCorrect ? "Correct" : `Wrong — the answer is ${item.answer}`)
  );
  if (item.explanation) verdict.appendChild(el("div", "quiz-verdict-body", item.explanation));
  card.appendChild(verdict);

  const actions = el("div", "quiz-actions");
  const isLast = quiz.index === quiz.items.length - 1;
  const next = el("button", "btn btn-primary", isLast ? "See results" : "Next question");
  next.type = "button";
  next.addEventListener("click", () => {
    quiz.index += 1;
    if (quiz.index < quiz.items.length) renderQuestion();
    else renderResults();
  });
  actions.appendChild(next);
  card.appendChild(actions);
  next.focus();
}

function renderResults() {
  const out = $("#tool-result");
  out.innerHTML = "";

  const total = quiz.items.length;
  const correct = quiz.answers.filter((a) => a.correct).length;
  const percent = Math.round((correct / total) * 100);

  const card = el("div", "quiz");
  card.appendChild(el("div", "quiz-result-score", `${correct} / ${total}`));
  card.appendChild(
    el("div", "quiz-result-label",
      `${percent}% — ${percent >= 80 ? "Strong grasp of this topic."
        : percent >= 50 ? "Solid start. Review the ones you missed."
        : "Worth another pass through this topic."}`)
  );

  const review = el("div", "review");
  quiz.answers.forEach((answer, i) => {
    const item = quiz.items[i];
    const row = el("div", `review-item ${answer.correct ? "ok" : "bad"}`);
    row.appendChild(
      markIcon(answer.correct ? "tick" : "cross", "review-mark")
    );
    const body = el("div", "review-body");
    body.appendChild(el("div", "review-q", `${i + 1}. ${item.question}`));
    body.appendChild(
      el("div", "review-a",
        answer.correct
          ? `Your answer: ${answer.chosen} — correct`
          : `Your answer: ${answer.chosen} · Correct answer: ${item.answer}`)
    );
    row.appendChild(body);
    review.appendChild(row);
  });
  card.appendChild(review);

  const actions = el("div", "quiz-actions");
  const again = el("button", "btn btn-primary", "New quiz");
  again.type = "button";
  again.addEventListener("click", () => {
    exitQuiz();
    $("#tool-form").querySelector("input")?.focus();
  });
  const retry = el("button", "btn btn-ghost", "Retry these questions");
  retry.type = "button";
  retry.addEventListener("click", () => {
    quiz.index = 0;
    quiz.answers = [];
    renderQuestion();
  });
  actions.appendChild(again);
  actions.appendChild(retry);
  card.appendChild(actions);

  out.appendChild(card);
}

function startQuiz(data) {
  quiz.items = data.items;
  quiz.index = 0;
  quiz.answers = [];
  setQuizMode(true);
  renderQuestion();
}

function exitQuiz() {
  setQuizMode(false);
  $("#tool-result").innerHTML = "";
}

/* ── Agent (Step 9) ────────────────────────── */
const AGENT_EXAMPLES = [
  "Decode CIDR 192.168.1.0/24",
  "Estimate operations for n=1000 at O(n log n)",
  "Study plan for LLMs, RAG, LangChain over 7 days at 2 hrs/day",
];

AGENT_EXAMPLES.forEach((text) => {
  const btn = el("button", "example", text);
  btn.type = "button";
  btn.addEventListener("click", () => ($("#agent-input").value = text));
  $("#agent-examples").appendChild(btn);
});

$("#agent-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const request = $("#agent-input").value.trim();
  const out = $("#agent-result");
  if (!request) return;

  showLoading(out, "Agent selecting tools…");
  try {
    const data = await api("/api/agent", { request });
    out.innerHTML = "";

    if (data.steps.length) {
      const wrap = el("div");
      wrap.appendChild(el("div", "output-label", `Tool calls (${data.steps.length})`));
      data.steps.forEach((step) => {
        const card = el("div", "step");
        card.appendChild(el("div", "step-tool", step.tool));
        card.appendChild(el("div", "step-io", `input  ${JSON.stringify(step.input)}`));
        if (step.output) card.appendChild(el("div", "step-io", `output ${step.output}`));
        wrap.appendChild(card);
      });
      out.appendChild(wrap);
    }

    const answer = el("div");
    answer.appendChild(el("div", "output-label", "Answer"));
    answer.appendChild(el("pre", "output", data.answer));
    out.appendChild(answer);
  } catch (err) {
    showError(out, err.message);
  }
});

/* ── Generative AI (RAG over the user's own documents) ── */
let unitsLoaded = false;

function renderSources(sources) {
  const wrap = el("div");
  wrap.appendChild(el("div", "output-label", `Sources (${sources.length})`));
  const list = el("div", "sources");
  sources.forEach((s) => {
    const card = el("div", "source");
    const head = el("div", "source-head");
    head.appendChild(el("span", "source-name", s.source));
    // Uploaded chunks have no meaningful unit — labelling them "Unit upload"
    // would be noise.
    const label =
      s.doc_type === "syllabus" ? "Syllabus"
      : s.doc_type === "upload" ? "Document"
      : `Unit ${s.unit}`;
    head.appendChild(el("span", "tag", label));
    card.appendChild(head);
    card.appendChild(el("div", "source-excerpt", `${s.excerpt}…`));
    list.appendChild(card);
  });
  wrap.appendChild(list);
  return wrap;
}

async function loadOutline() {
  try {
    const outline = await apiGet("/api/genai/outline");
    unitsLoaded = true;

    $("#genai-meta").textContent =
      `${outline.documents.length} documents · ${outline.total_chunks} chunks`;

    const select = $("#genai-unit");
    select.innerHTML = "";
    const all = el("option", null, "All units");
    all.value = "";
    select.appendChild(all);

    const list = $("#unit-list");
    list.innerHTML = "";

    outline.units.forEach((unit) => {
      const opt = el("option", null, `Unit ${unit.number} — ${unit.title}`);
      opt.value = unit.number;
      select.appendChild(opt);

      const details = el("details", "unit");
      const summary = el("summary", "unit-summary");
      summary.appendChild(el("span", "unit-num", `Unit ${unit.number}`));
      summary.appendChild(el("span", "unit-title", unit.title));
      summary.appendChild(
        el("span", "unit-chunks", unit.indexed ? `${unit.chunks} chunks` : "not indexed")
      );
      details.appendChild(summary);

      const body = el("div", "unit-body");
      if (unit.topics.length) {
        const topics = el("ul", "topic-list");
        unit.topics.forEach((t) => {
          const li = el("li");
          li.appendChild(el("span", "topic-num", t.number));
          li.appendChild(document.createTextNode(t.title));
          topics.appendChild(li);
        });
        body.appendChild(topics);
      }

      const notesBtn = el("button", "btn btn-ghost btn-sm", "Generate revision notes");
      notesBtn.type = "button";
      notesBtn.addEventListener("click", async () => {
        const out = $("#genai-result");
        out.scrollIntoView({ behavior: "smooth", block: "start" });
        showLoading(out, `Building notes for Unit ${unit.number}…`);
        try {
          const data = await api("/api/genai/notes", { unit: unit.number });
          renderBlocks(out, [[`Unit ${unit.number} — ${unit.title}`, data.result]]);
        } catch (err) {
          showError(out, err.message);
        }
      });
      body.appendChild(notesBtn);

      details.appendChild(body);
      list.appendChild(details);
    });
  } catch (err) {
    $("#genai-meta").textContent = err.message;
  }
}

async function askGenAI(sourcesOnly) {
  const question = $("#genai-input").value.trim();
  const unit = $("#genai-unit").value || null;
  const out = $("#genai-result");
  if (!question) return;

  showLoading(out, sourcesOnly ? "Searching your notes…" : "Reading your notes…");
  try {
    if (sourcesOnly) {
      const { sources } = await api("/api/genai/search", { question, unit });
      out.innerHTML = "";
      out.appendChild(
        sources.length
          ? renderSources(sources)
          : el("pre", "output", "No matching passages in your materials.")
      );
      return;
    }

    const data = await api("/api/genai/ask", { question, unit });
    out.innerHTML = "";
    const answer = el("div");
    answer.appendChild(el("div", "output-label", "Answer"));
    answer.appendChild(el("pre", "output", data.answer));
    out.appendChild(answer);
    if (data.sources.length) out.appendChild(renderSources(data.sources));
  } catch (err) {
    showError(out, err.message);
  }
}

$("#genai-form").addEventListener("submit", (e) => {
  e.preventDefault();
  askGenAI(false);
});

$("#genai-search").addEventListener("click", () => askGenAI(true));

$("#genai-coverage").addEventListener("click", async () => {
  const out = $("#genai-result");
  showLoading(out, "Checking coverage…");
  try {
    const data = await apiGet("/api/genai/coverage");
    renderBlocks(out, [["Syllabus coverage", data.result]]);
  } catch (err) {
    showError(out, err.message);
  }
});

$("#genai-reindex").addEventListener("click", async () => {
  const out = $("#genai-result");
  showLoading(out, "Re-reading and re-embedding your documents…");
  try {
    const data = await api("/api/genai/reindex", {});
    renderBlocks(out, [["Re-index complete", `Indexed ${data.chunks} chunks.`]]);
    unitsLoaded = false;
    await loadOutline();
    refreshStatus();
  } catch (err) {
    showError(out, err.message);
  }
});

/* ── My Documents (RAG over one uploaded document) ── */
let activeDoc = null;

function setUploadStatus(message, kind) {
  const node = $("#doc-status");
  node.textContent = message;
  node.className = `upload-status ${kind ? `is-${kind}` : ""}`.trim();
}

function selectDocument(doc) {
  activeDoc = doc;
  $("#doc-ask-panel").hidden = !doc;
  $("#doc-result").innerHTML = "";
  if (doc) {
    $("#doc-active-name").textContent = doc.filename;
    $("#doc-question").focus();
  }
  document.querySelectorAll(".doc").forEach((node) =>
    node.classList.toggle("is-active", node.dataset.id === doc?.doc_id)
  );
}

function renderDocuments(documents) {
  const list = $("#doc-list");
  list.innerHTML = "";
  $("#doc-count").textContent = documents.length
    ? `${documents.length} document${documents.length > 1 ? "s" : ""}`
    : "none yet";

  if (!documents.length) {
    list.appendChild(el("p", "muted-sm", "Upload a document to get started."));
    return;
  }

  documents.forEach((doc) => {
    const row = el("div", "doc");
    row.dataset.id = doc.doc_id;

    const ext = (doc.filename.split(".").pop() || "doc").toUpperCase();
    row.appendChild(el("span", "doc-icon", ext.slice(0, 4)));

    const meta = el("div", "doc-meta");
    meta.appendChild(el("div", "doc-name", doc.filename));
    meta.appendChild(
      el("div", "doc-sub", `${doc.chunks} chunks · ${doc.uploaded_at}`)
    );
    row.appendChild(meta);

    const remove = el("button", "doc-delete", "Remove");
    remove.type = "button";
    remove.addEventListener("click", async (e) => {
      e.stopPropagation();
      remove.disabled = true;
      try {
        await fetch(`/api/docs/${doc.doc_id}`, { method: "DELETE" });
        if (activeDoc?.doc_id === doc.doc_id) selectDocument(null);
        await loadDocuments();
      } catch (err) {
        setUploadStatus(err.message, "error");
        remove.disabled = false;
      }
    });
    row.appendChild(remove);

    row.addEventListener("click", () => selectDocument(doc));
    list.appendChild(row);
  });
}

async function loadDocuments() {
  try {
    const { documents } = await apiGet("/api/docs");
    renderDocuments(documents);
    // Keep the current selection if it still exists.
    if (activeDoc) {
      const still = documents.find((d) => d.doc_id === activeDoc.doc_id);
      selectDocument(still || null);
    }
  } catch (err) {
    setUploadStatus(err.message, "error");
  }
}

async function uploadFile(file) {
  if (!file) return;
  setUploadStatus(`Reading and embedding ${file.name}…`);

  const body = new FormData();
  body.append("file", file);

  try {
    const res = await fetch("/api/docs/upload", { method: "POST", body });
    const data = await res.json().catch(() => ({ detail: "Upload failed." }));
    if (!res.ok) throw new Error(data.detail || res.statusText);

    setUploadStatus(`Indexed ${data.filename} — ${data.chunks} chunks.`, "ok");
    await loadDocuments();
    selectDocument(data);
  } catch (err) {
    setUploadStatus(err.message, "error");
  }
}

$("#doc-browse").addEventListener("click", () => $("#doc-file").click());

$("#doc-file").addEventListener("change", (e) => {
  uploadFile(e.target.files[0]);
  e.target.value = "";
});

const dropzone = $("#dropzone");
["dragenter", "dragover"].forEach((type) =>
  dropzone.addEventListener(type, (e) => {
    e.preventDefault();
    dropzone.classList.add("is-over");
  })
);
["dragleave", "drop"].forEach((type) =>
  dropzone.addEventListener(type, (e) => {
    e.preventDefault();
    dropzone.classList.remove("is-over");
  })
);
dropzone.addEventListener("drop", (e) => uploadFile(e.dataTransfer.files[0]));

async function askDocument(sourcesOnly) {
  const question = $("#doc-question").value.trim();
  const out = $("#doc-result");
  if (!question || !activeDoc) return;

  showLoading(out, sourcesOnly ? "Searching the document…" : "Reading the document…");
  try {
    const payload = { question, doc_id: activeDoc.doc_id };

    if (sourcesOnly) {
      const { sources } = await api("/api/docs/search", payload);
      out.innerHTML = "";
      out.appendChild(
        sources.length
          ? renderSources(sources)
          : el("pre", "output", "No matching passages in this document.")
      );
      return;
    }

    const data = await api("/api/docs/ask", payload);
    out.innerHTML = "";
    const answer = el("div");
    answer.appendChild(el("div", "output-label", "Answer"));
    answer.appendChild(el("pre", "output", data.answer));
    out.appendChild(answer);
    if (data.sources.length) out.appendChild(renderSources(data.sources));
  } catch (err) {
    showError(out, err.message);
  }
}

$("#doc-form").addEventListener("submit", (e) => {
  e.preventDefault();
  askDocument(false);
});

$("#doc-search").addEventListener("click", () => askDocument(true));

/* ── Boot ──────────────────────────────────── */
renderToolChips();
renderToolForm();
loadProfile();
restoreChat();
refreshStatus();
setInterval(refreshStatus, 20000);

apiGet("/api/status")
  .then((s) => renderRoles(s.roles))
  .catch(() => renderRoles({ instructor: "Programming Instructor" }));
