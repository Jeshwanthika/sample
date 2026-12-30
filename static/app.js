// Web UI behaviour.        Specs: openspec/specs/web-ui, openspec/changes/update-web-ui-design
//
// Read top to bottom: endpoints -> helpers -> icons -> theme toggle -> sidebar tabs -> sidebar
// -> conversations -> upload -> chat -> rendering an answer -> start. This file contains NO RAG logic: it sends the question to the
// API and shows what comes back. Pure helpers (answer parsing, title, labels) are in render.js.
"use strict";

// Every URL this page calls. Nothing else is requested (tests/test_11_web_ui.py checks this).
const API = {
  status: "/api/status",
  documents: "/api/documents",
  chat: "/api/chat",
  playground: "/api/playground",
  reset: "/api/chat/reset",
  deleteDocument: "/api/documents/delete",
  conversations: "/api/conversations",
  openConversation: "/api/conversations/open",
  deleteConversation: "/api/conversations/delete",
};

const { parseAnswer, titleFrom, modelLabel, embedLabel, badgeFor } = window.Render;
const $ = (id) => document.getElementById(id);
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;

// el("p", {class: "x"}, "text", child) - builds DOM nodes. Text always goes in as TEXT, never HTML,
// so a note or an LLM answer containing <script> is shown, not run.
function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value);
  }
  for (const child of children) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}

// One conversation per tab: a fresh id on every page load (so a reload starts over too).
// Every answered conversation is saved on the server and can be reopened from the Conversations tab.
function newSessionId() {
  if (window.crypto && crypto.randomUUID) return crypto.randomUUID();
  return Date.now().toString(36) + Math.random().toString(36).slice(2); // non-secure origins
}
let sessionId = newSessionId();

// fetch + JSON + the API's {"error": "..."} format turned into a thrown Error.
async function api(url, options = {}) {
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new Error("Can't reach the server. Is `python cli.py serve` still running?");
  }
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.error || `Request failed (HTTP ${response.status})`);
  return body;
}

const postJSON = (url, data) =>
  api(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) });

// ---------------------------------------------------------------- icons (inline SVG, no files)
// Each icon is a list of SVG path outlines on a 24x24 grid, drawn with the current text colour.
const ICONS = {
  book: ["M4 19.5V4.5A2.5 2.5 0 0 1 6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5z", "M4 19.5A2.5 2.5 0 0 1 6.5 17H20"],
  plus: ["M12 5v14", "M5 12h14"],
  upload: ["M12 15V3", "M7 8l5-5 5 5", "M4 15v4a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2v-4"],
  search: ["M11 18a7 7 0 1 0 0-14 7 7 0 0 0 0 14z", "M20 20l-4-4"],
  send: ["M12 19V5", "M5 12l7-7 7 7"],
  sun: ["M12 16a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", "M12 2v2", "M12 20v2", "M4.9 4.9l1.4 1.4", "M17.7 17.7l1.4 1.4",
        "M2 12h2", "M20 12h2", "M4.9 19.1l1.4-1.4", "M17.7 6.3l1.4-1.4"],
  moon: ["M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"],
};
const SVG_NS = "http://www.w3.org/2000/svg"; // the SVG namespace name, not a request

function icon(name, size = 16) {
  const svg = document.createElementNS(SVG_NS, "svg");
  const attrs = { viewBox: "0 0 24 24", width: size, height: size, fill: "none", stroke: "currentColor",
    "stroke-width": 2, "stroke-linecap": "round", "stroke-linejoin": "round", "aria-hidden": "true", focusable: "false" };
  for (const [k, v] of Object.entries(attrs)) svg.setAttribute(k, String(v));
  for (const d of ICONS[name]) {
    const path = document.createElementNS(SVG_NS, "path");
    path.setAttribute("d", d);
    svg.append(path);
  }
  return svg;
}

function fillIcons() {
  const sizes = { book: 18, upload: 18, send: 18 };
  document.querySelectorAll("[data-icon]").forEach((node) => {
    node.replaceChildren(icon(node.dataset.icon, sizes[node.dataset.icon] || 16));
  });
}

// ---------------------------------------------------------------- theme toggle
// theme.js already applied the theme before the page was drawn; this only wires up the button.
function showThemeButton() {
  const button = $("theme-toggle");
  const dark = window.Theme.current() === "dark";
  const label = dark ? "Switch to light theme" : "Switch to dark theme";
  button.setAttribute("aria-label", label);
  button.title = label;
  button.replaceChildren(icon(dark ? "sun" : "moon", 18));
}

function setUpTheme() {
  showThemeButton();
  $("theme-toggle").addEventListener("click", () => {
    window.Theme.set(window.Theme.current() === "dark" ? "light" : "dark");
    showThemeButton();
  });
  // If the OS theme changes while nothing is saved, theme.js follows it; keep the icon in step.
  new MutationObserver(showThemeButton).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
}

// ---------------------------------------------------------------- sidebar tabs: Library | Conversations
function showTab(name) {
  for (const tab of ["library", "history"]) {
    const selected = tab === name;
    const button = $(`tab-${tab}`);
    button.setAttribute("aria-selected", String(selected));
    button.tabIndex = selected ? 0 : -1;
    $(`panel-${tab}`).hidden = !selected;
  }
  if (name === "history") loadConversations();
}

function setUpTabs() {
  const tabs = [$("tab-library"), $("tab-history")];
  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => showTab(tab.id.slice(4)));
    tab.addEventListener("keydown", (e) => { // arrow keys move between tabs (ARIA tabs pattern)
      if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
      const next = tabs[(i + (e.key === "ArrowRight" ? 1 : tabs.length - 1)) % tabs.length];
      showTab(next.id.slice(4));
      next.focus();
    });
  });
}

// A small "×" that asks "Remove?" on the first click and only acts on the second, so nothing is
// deleted by a stray click (and without a browser pop-up dialog). Resets after 3 s or on blur.
function removeButton(label, onConfirm) {
  let timer = null;
  const button = el("button", { type: "button", class: "remove-btn", "aria-label": label, title: label }, "×");
  const disarm = () => {
    clearTimeout(timer);
    button.classList.remove("confirm");
    button.textContent = "×";
    button.setAttribute("aria-label", label);
  };
  button.addEventListener("click", (e) => {
    e.stopPropagation();
    if (!button.classList.contains("confirm")) {
      button.classList.add("confirm");
      button.textContent = "Remove?";
      button.setAttribute("aria-label", `${label}: click again to confirm`);
      timer = setTimeout(disarm, 3000);
      return;
    }
    disarm();
    button.disabled = true;
    onConfirm();
  });
  button.addEventListener("blur", disarm);
  return button;
}

// ---------------------------------------------------------------- sidebar: index card and documents
async function loadStatus() {
  const box = $("status");
  const state = $("index-state");
  try {
    const s = await api(API.status);
    state.textContent = s.chunks > 0 ? "Ready" : "Empty";
    state.className = s.chunks > 0 ? "state ready" : "state";
    const rows = [
      ["Chunks", s.chunks],
      ["Embeddings", embedLabel(s.embedding_model)],
      ["Model", modelLabel(s.llm)],
      ["Chunking", `${s.settings.chunk_size} chars · ${s.settings.chunk_overlap} overlap`],
      ["Retrieval", `top ${s.settings.top_k} · min score ${s.settings.min_score}`],
    ];
    box.replaceChildren(...rows.flatMap(([k, v]) => [el("dt", {}, k), el("dd", {}, v)]));
  } catch (err) {
    state.textContent = "";
    state.className = "state";
    box.replaceChildren(el("dd", { class: "error" }, err.message));
  }
}

async function loadDocuments() {
  const list = $("doc-list");
  const select = $("source");
  try {
    const { documents } = await api(API.documents);
    list.replaceChildren(
      ...(documents.length
        ? documents.map((d) =>
            el("li", {},
              el("span", { class: "badge" }, badgeFor(d.source)),
              el("span", { class: "name", title: d.source }, d.source),
              el("span", { class: "count" }, String(d.chunks), el("span", { class: "visually-hidden" }, d.chunks === 1 ? " chunk" : " chunks")),
              removeButton(`Remove ${d.source}`, () => removeDocument(d.source))))
        : [el("li", { class: "empty" }, "No notes yet. Drop some above.")])
    );
    // Rebuild the dropdown, keeping the current choice if that file still exists.
    const current = select.value;
    select.replaceChildren(
      el("option", { value: "" }, "All documents"),
      ...documents.map((d) => el("option", { value: d.source }, d.source))
    );
    select.value = documents.some((d) => d.source === current) ? current : "";
    showHint();
  } catch (err) {
    list.replaceChildren(el("li", { class: "error" }, err.message));
  }
}

// Takes the file out of the index (its chunks and vectors) and deletes the uploaded copy.
async function removeDocument(source) {
  $("doc-error").textContent = "";
  try {
    await postJSON(API.deleteDocument, { source });
    $("upload-result").replaceChildren();
  } catch (err) {
    $("doc-error").textContent = err.message;
  }
  refreshSidebar();
loadConversations();
}

const refreshSidebar = () => Promise.all([loadStatus(), loadDocuments()]);

// ---------------------------------------------------------------- conversations (saved on the server)
function whenLabel(seconds) {
  const date = new Date(seconds * 1000);
  const today = new Date().toDateString() === date.toDateString();
  return today
    ? date.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })
    : date.toLocaleDateString([], { day: "numeric", month: "short" });
}

async function loadConversations() {
  const list = $("conv-list");
  $("conv-error").textContent = "";
  try {
    const { conversations } = await api(API.conversations);
    list.replaceChildren(
      ...(conversations.length
        ? conversations.map((c) =>
            el("li", { class: c.id === sessionId ? "active" : "" },
              el("button", {
                type: "button", class: "conv-open", title: c.title,
                "aria-current": c.id === sessionId ? "true" : "false",
                onclick: () => openConversation(c.id),
              },
                el("span", { class: "conv-name" }, titleFrom(c.title)),
                el("span", { class: "conv-meta" }, `${plural(c.turns, "question")} · ${whenLabel(c.updated)}`)),
              removeButton(`Delete conversation “${titleFrom(c.title)}”`, () => deleteConversation(c.id))))
        : [el("li", { class: "empty" }, "No conversations yet. Ask a question to start one.")])
    );
  } catch (err) {
    list.replaceChildren();
    $("conv-error").textContent = err.message;
  }
}

// Shows a saved conversation and continues it: the next question uses its id, so follow-ups work.
async function openConversation(id) {
  if (busy) return;
  $("conv-error").textContent = "";
  try {
    const record = await postJSON(API.openConversation, { session_id: id });
    sessionId = record.id;
    const messages = $("messages");
    messages.replaceChildren();
    for (const turn of record.turns) {
      messages.append(el("li", { class: "msg user" }, turn.question), renderAnswer(turn));
    }
    // Only the last answer's "How this answer was made" panel stays open.
    const panels = messages.querySelectorAll("details.how");
    panels.forEach((d, i) => { d.open = i === panels.length - 1; });
    setTitle(titleFrom(record.title));
    titled = true;
    $("chat-error").textContent = "";
    scrollToEnd();
    loadConversations();
  } catch (err) {
    $("conv-error").textContent = err.message;
  }
}

async function deleteConversation(id) {
  try {
    await postJSON(API.deleteConversation, { session_id: id });
    if (id === sessionId) {  // deleted the one on screen: start a fresh one
      sessionId = newSessionId();
      $("messages").replaceChildren();
      setTitle("New conversation");
      titled = false;
    }
  } catch (err) {
    $("conv-error").textContent = err.message;
  }
  loadConversations();
}

// ---------------------------------------------------------------- upload
// XMLHttpRequest instead of fetch, because only XHR reports upload progress.
function upload(files) {
  if (!files.length) return;
  const progress = $("upload-progress");
  const status = $("upload-status");
  const result = $("upload-result");
  const error = $("upload-error");
  error.textContent = "";
  result.replaceChildren();
  progress.hidden = false;
  progress.value = 0;
  status.textContent = `Uploading ${plural(files.length, "file")}…`;

  const form = new FormData();
  for (const file of files) form.append("files", file);

  const xhr = new XMLHttpRequest();
  xhr.open("POST", API.documents);
  xhr.upload.onprogress = (e) => {
    if (e.lengthComputable) progress.value = Math.round((e.loaded / e.total) * 100);
  };
  xhr.upload.onload = () => {
    progress.value = 100;
    status.textContent = "Processing: chunking and embedding…";
  };
  xhr.onload = () => {
    progress.hidden = true;
    status.textContent = "";
    let body = {};
    try { body = JSON.parse(xhr.responseText); } catch { /* not JSON */ }
    if (xhr.status >= 400) {
      error.textContent = body.error || `Upload failed (HTTP ${xhr.status})`;
      return;
    }
    result.replaceChildren(
      ...body.files.map((f) => el("li", {}, `✓ ${f.name}: ${plural(f.chunks, "chunk")} (${f.new_chunks} new)`))
    );
    refreshSidebar();
  };
  xhr.onerror = () => {
    progress.hidden = true;
    status.textContent = "";
    error.textContent = "Can't reach the server. Is `python cli.py serve` still running?";
  };
  xhr.send(form);
}

function setUpUpload() {
  const input = $("file-input");
  const zone = $("dropzone");
  input.addEventListener("change", () => {
    upload([...input.files]);
    input.value = ""; // so choosing the same file again still triggers "change"
  });
  zone.addEventListener("dragover", (e) => { e.preventDefault(); zone.classList.add("dragging"); });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragging"));
  zone.addEventListener("drop", (e) => {
    e.preventDefault();
    zone.classList.remove("dragging");
    upload([...e.dataTransfer.files]);
  });
}

// ---------------------------------------------------------------- chat
let busy = false;
let titled = false;   // has the header title been set from the first question?
let messageCount = 0; // makes source-card ids unique per answer

function showHint() {
  const source = $("source").value;
  $("hint").textContent = `Enter to send · Shift + Enter for a new line · Searching ${source || "all documents"}`;
}

function setTitle(text) {
  $("conv-title").textContent = text;
  $("conv-title").title = text;
}

function scrollToEnd() {
  const last = $("messages").lastElementChild;
  if (last) last.scrollIntoView({ block: "end" });
}

async function ask(question) {
  const form = $("ask-form");
  const error = $("chat-error");
  const messages = $("messages");
  error.textContent = "";
  busy = true;
  form.classList.add("busy");
  $("send").disabled = true;
  $("question").setAttribute("aria-busy", "true");

  const userMsg = el("li", { class: "msg user" }, question);
  const pending = el("li", { class: "msg assistant pending" },
    el("span", { class: "avatar", "aria-hidden": "true" }, "S"),
    el("div", { class: "answer-body" }, el("p", { class: "answer" }, "Searching your notes")));
  messages.append(userMsg, pending);
  scrollToEnd();

  try {
    const source = $("source").value || null;
    const turn = await postJSON(API.chat, { session_id: sessionId, question, source });
    // Only the latest answer's "How this answer was made" panel stays open.
    messages.querySelectorAll("details.how[open]").forEach((d) => { d.open = false; });
    pending.replaceWith(renderAnswer(turn));
    $("question").value = ""; // only cleared once the question was answered
    if (!titled) { setTitle(titleFrom(question)); titled = true; }
    loadConversations(); // it's saved now: show it (or its new question count) in the Conversations tab
  } catch (err) {
    userMsg.remove(); // keep the history honest: this question wasn't answered
    pending.remove();
    error.textContent = err.message;
  } finally {
    busy = false;
    form.classList.remove("busy");
    $("send").disabled = false;
    $("question").removeAttribute("aria-busy");
    scrollToEnd();
  }
}

async function newConversation() {
  const oldId = sessionId;
  sessionId = newSessionId(); // a new id even if the reset below fails: no history can leak
  $("messages").replaceChildren();
  $("chat-error").textContent = "";
  setTitle("New conversation");
  titled = false;
  $("question").focus();
  loadConversations(); // nothing is highlighted any more
  try {
    await postJSON(API.reset, { session_id: oldId });
  } catch (err) {
    $("chat-error").textContent = err.message;
  }
}

function setUpChat() {
  const form = $("ask-form");
  const input = $("question");
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const question = input.value.trim();
    if (question && !busy) ask(question);
  });
  input.addEventListener("keydown", (e) => {
    // Enter sends, Shift+Enter adds a new line (isComposing: don't break IME input)
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      form.requestSubmit();
    }
  });
  $("new-conversation").addEventListener("click", newConversation);
  $("source").addEventListener("change", showHint);
}

// ---------------------------------------------------------------- rendering an answer
function renderAnswer(turn) {
  const id = ++messageCount;
  const body = el("div", { class: "answer-body" });
  const msg = el("li", { class: turn.not_found ? "msg assistant notfound" : "msg assistant" },
    el("span", { class: "avatar", "aria-hidden": "true" }, "S"), body);

  if (turn.standalone_question !== turn.question) {
    body.append(el("p", { class: "searched" }, icon("search", 13), `Searched: “${turn.standalone_question}”`));
  }

  if (turn.not_found) {
    body.append(el("p", { class: "answer" }, turn.answer));
  } else {
    body.append(renderAnswerText(turn, id));
    if (turn.citations.length) body.append(renderSources(turn, id));
  }

  if (turn.invalid_refs.length) {
    const refs = turn.invalid_refs.map((n) => `[${n}]`).join(" ");
    body.append(el("p", { class: "warning" }, `⚠ The model cited passages that don't exist: ${refs}`));
  }

  body.append(renderHow(turn));
  return msg;
}

// "Oxygen comes from **water** [2]." -> text, <strong>water</strong>, and a clickable chip "2".
function renderAnswerText(turn, id) {
  const valid = new Set(turn.citations.map((c) => c.ref));
  const p = el("p", { class: "answer" });
  for (const piece of parseAnswer(turn.answer)) {
    if (piece.type === "text") p.append(piece.value);
    else if (piece.type === "bold") p.append(el("strong", {}, piece.value));
    else if (valid.has(piece.value)) {
      p.append(el("button", {
        type: "button",
        class: "chip",
        "aria-label": `Show source ${piece.value}`,
        onclick: () => showSource(id, piece.value),
      }, String(piece.value)));
    } else {
      p.append(el("span", { class: "cite-invalid", title: "No such passage" }, `[${piece.value}]`));
    }
  }
  return p;
}

function renderSources(turn, id) {
  return el("div", { class: "sources", role: "list", "aria-label": "Sources" },
    ...turn.citations.map((c) =>
      el("div", { class: "source-card", id: `source-${id}-${c.ref}`, role: "listitem", tabindex: "-1" },
        el("div", { class: "source-head" },
          el("span", { class: "chip", "aria-hidden": "true" }, String(c.ref)),
          el("span", { class: "where" }, `${c.source} · ${c.location}`)),
        el("p", { class: "snippet" }, c.snippet))));
}

function showSource(id, ref) {
  const target = $(`source-${id}-${ref}`);
  if (!target) return;
  target.parentElement.querySelectorAll(".highlight").forEach((card) => card.classList.remove("highlight"));
  target.classList.add("highlight");
  target.scrollIntoView({ block: "nearest", behavior: "smooth" });
  target.focus({ preventScroll: true });
}

// The learning panel: what was searched, which passages came back with what score, and how long it took.
function renderHow(turn) {
  const t = turn.timings;
  const total = Math.round((t.retrieve_s + t.generate_s) * 10) / 10;
  return el("details", { class: "how", open: "" },
    el("summary", {},
      icon("search", 14),
      el("span", {}, "How this answer was made"),
      el("span", { class: "meta" }, `${plural(turn.hits.length, "passage")} · ${total} s`)),
    el("div", { class: "how-body" },
      el("p", { class: "searched-for" }, "Searched for: ", el("span", {}, turn.standalone_question)),
      turn.hits.length
        ? el("ol", { class: "passages" }, ...turn.hits.map(renderPassage))
        : el("p", { class: "muted" }, "No passage scored above min_score, so the LLM was not called."),
      el("p", { class: "how-foot" },
        `Retrieval ${t.retrieve_s} s · Generation ${t.generate_s} s · Similarity score: higher means closer in meaning`)));
}

// One retrieved passage: rank, where it's from, a score bar and the score. Opens to show its text.
function renderPassage(h) {
  const fill = el("span");
  fill.style.width = `${Math.round(Math.max(0, Math.min(1, h.score)) * 100)}%`;
  return el("li", {},
    el("details", { class: "passage" },
      el("summary", { "aria-label": `Passage ${h.rank}: ${h.source}, ${h.location}, score ${h.score.toFixed(2)}` },
        el("span", { class: "rank" }, String(h.rank)),
        el("span", { class: "where" }, `${h.source} · ${h.location}`),
        el("span", { class: "bar", "aria-hidden": "true" }, fill),
        el("span", { class: "score" }, h.score.toFixed(2))),
      el("p", { class: "passage-text" }, h.text)));
}

// ---------------------------------------------------------------- start
fillIcons();
setUpTheme();
setUpTabs();
setUpUpload();
setUpChat();
refreshSidebar();
