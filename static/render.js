// Pure helpers for the web page.        Spec: openspec/changes/update-web-ui-design
//
// No requests, no DOM: each function takes a value and returns plain data, so the tests can run
// them under Node (tests/test_14_web_ui_design.py). app.js turns the results into elements.
(function (root) {
  "use strict";

  // "All of it comes from **water** [1]." ->
  //   [{type:"text", value:"All of it comes from "}, {type:"bold", value:"water"},
  //    {type:"text", value:" "}, {type:"cite", value:1}, {type:"text", value:"."}]
  // Only **bold** (on one line) and [n] are special. Everything else, including HTML and an
  // unclosed **, stays text - and app.js inserts text with textContent, so it can never run.
  function parseAnswer(text) {
    const pieces = [];
    const pattern = /\*\*([^*\n]+?)\*\*|\[(\d+)\]/g;
    let pos = 0;
    let match;
    while ((match = pattern.exec(text)) !== null) {
      if (match.index > pos) pieces.push({ type: "text", value: text.slice(pos, match.index) });
      if (match[1] !== undefined) pieces.push({ type: "bold", value: match[1] });
      else pieces.push({ type: "cite", value: Number(match[2]) });
      pos = pattern.lastIndex;
    }
    if (pos < text.length) pieces.push({ type: "text", value: text.slice(pos) });
    return pieces;
  }

  // The header title: the first question, cut at a word boundary near `max` characters.
  function titleFrom(question, max = 60) {
    const q = String(question).replace(/\s+/g, " ").trim();
    if (q.length <= max) return q;
    const cut = q.slice(0, max);
    const space = cut.lastIndexOf(" ");
    return (space > max / 2 ? cut.slice(0, space) : cut).replace(/[\s,.;:!?-]+$/, "") + "…";
  }

  // "groq:openai/gpt-oss-120b" -> "gpt-oss-120b · Groq". Other names are shown as they are.
  function modelLabel(name) {
    const m = /^groq:(.+)$/.exec(String(name));
    if (!m) return String(name);
    return `${m[1].split("/").pop()} · Groq`;
  }

  // "sentence-transformers/all-MiniLM-L6-v2" -> "all-MiniLM-L6-v2" (the Index card is narrow).
  function embedLabel(name) {
    return String(name).split("/").pop();
  }

  // The small type badge in the document list.
  function badgeFor(filename) {
    const dot = String(filename).lastIndexOf(".");
    const ext = dot >= 0 ? String(filename).slice(dot + 1).toLowerCase() : "";
    return { pdf: "PDF", md: "MD", markdown: "MD", txt: "TXT" }[ext] || (ext ? ext.toUpperCase() : "FILE");
  }

  const exported = { parseAnswer, titleFrom, modelLabel, embedLabel, badgeFor };
  if (typeof module !== "undefined" && module.exports) module.exports = exported; // Node (tests)
  else root.Render = exported; // browser
})(typeof window !== "undefined" ? window : globalThis);
