// LLM playground view (#playground).
//
// Loaded after app.js and uses its helpers ($, el, plural, postJSON, API). It only shows what
// /api/playground returned: every number on this view comes from runs that really happened.
"use strict";

const PRESETS = ["Explain it to a 10-year-old", "Answer as a short poem", "Answer in Hindi", "Turn it into a quiz question with its answer"];

function showView() {
  const open = location.hash === "#playground";
  $("playground-view").hidden = !open;
  $("chat-view").hidden = open;
  if (open) loadMode();
}

async function loadMode() {
  const mode = $("play-mode");
  try {
    const s = await api(API.status);
    mode.textContent = s.llm_active ? `LLM on: ${modelLabel(s.llm)}` : "LLM off: using the offline fallback";
    mode.className = s.llm_active ? "state ready" : "state";
  } catch (err) {
    mode.textContent = "";
    $("play-error").textContent = err.message;
  }
}

// Bold and [n] markers, like the chat, but the markers aren't clickable here.
function playText(text) {
  return el("p", { class: "answer" }, ...parseAnswer(text).map((piece) => {
    if (piece.type === "bold") return el("strong", {}, piece.value);
    if (piece.type === "cite") return el("span", { class: "chip" }, String(piece.value));
    return piece.value;
  }));
}

function playRun(run, i) {
  return el("li", { class: "play-run" },
    el("h4", {}, `Run ${i + 1}`),
    playText(run.text || "(The model returned an empty answer.)"),
    run.response_id && el("p", { class: "receipt" },
      `${run.model} · ${run.prompt_tokens} tokens in, ${run.completion_tokens} out · ${run.seconds} s`,
      el("br"), `Response id ${run.response_id}`));
}

function playColumn(title, subtitle, side, empty) {
  const copied = side.runs.reduce((n, r) => n + r.copied, 0);
  const sentences = side.runs.reduce((n, r) => n + r.sentences, 0);
  return el("section", { class: "play-col" },
    el("h3", {}, title),
    el("p", { class: "muted small" }, subtitle),
    side.runs.length
      ? el("dl", { class: "play-facts" },
          el("dt", {}, "Different answers"), el("dd", {}, `${side.distinct} in ${plural(side.runs.length, "run")}`),
          el("dt", {}, "Copied from notes"), el("dd", {}, `${copied} of ${plural(sentences, "sentence")}`))
      : el("p", { class: "warning" }, empty),
    el("ol", { class: "play-runs" }, ...side.runs.map(playRun)));
}

function renderPlayground(r) {
  if (!r.hits.length) {
    return [el("p", { class: "warning" }, "No passage in your notes matched this question, so the LLM was not called. Try a question your notes can answer.")];
  }
  const repeated = r.llm.runs.length > 1 && r.llm.distinct === 1;
  return [
    el("div", { class: "play-cols" },
      playColumn("LLM", modelLabel(r.llm_name), r.llm,
        "The app is not running on an LLM right now. Set GROQ_API_KEY and restart the server."),
      playColumn("Deterministic", "Copies the sentences sharing the most words with the question", r.deterministic, "")),
    repeated && el("p", { class: "note" }, "The LLM gave the same wording every time. That can happen, especially at a low temperature. Raise it or add an instruction."),
    el("details", { class: "how" },
      el("summary", {}, "The exact prompt both received"),
      el("div", { class: "how-body" },
        el("pre", { class: "play-prompt" }, `${r.system_prompt}\n\n----------\n\n${r.user_prompt}`))),
  ].filter(Boolean);
}

async function runPlayground(e) {
  e.preventDefault();
  const button = $("play-run");
  if (button.disabled) return;
  button.disabled = true;
  $("play-error").textContent = "";
  $("play-result").replaceChildren();
  $("play-status").textContent = "Running both on the same passages…";
  try {
    const result = await postJSON(API.playground, {
      question: $("play-question").value,
      instruction: $("play-instruction").value,
      temperature: Number($("play-temperature").value),
      runs: Number($("play-runs").value),
    });
    $("play-result").replaceChildren(...renderPlayground(result));
  } catch (err) {
    $("play-error").textContent = err.message;
  } finally {
    $("play-status").textContent = "";
    button.disabled = false;
  }
}

$("play-presets").append(...PRESETS.map((text) =>
  el("button", { type: "button", class: "preset", onclick: () => { $("play-instruction").value = text; } }, text)));
$("play-temperature").addEventListener("input", (e) => { $("play-temperature-value").textContent = e.target.value; });
$("play-form").addEventListener("submit", runPlayground);
window.addEventListener("hashchange", showView);
// Starting or opening a conversation in the sidebar goes back to the chat.
$("new-conversation").addEventListener("click", () => { location.hash = ""; });
$("conv-list").addEventListener("click", (e) => { if (e.target.closest(".conv-open")) location.hash = ""; });
showView();
