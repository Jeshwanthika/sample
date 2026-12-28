## Context
`StudyNotesRAG.ask` runs `generate` and then `extract_citations(text, hits)`. That uses the regex `\[(\d+)\]` over the whole answer, and `Answer.text` is the LLM's raw reply. The CLI, the API's `/api/chat` and the web page all show `Answer.text` and `Answer.citations`.

The web page (`static/app.js`) splits answers on `[n]` only. A probe against Groq (`openai/gpt-oss-120b`) gave `【n】` in 2 of 5 answers and a Python list `` `[1, 2, 3]` `` in inline code in 1. See proposal.md, Why.

## Goals / Non-Goals
**Goals:**
- Every grounded answer keeps its citations whichever bracket style the model used.
- One canonical `[n]` form leaves the pipeline.
- Code is never mistaken for a citation.
- The behavior is the same for every client.

**Non-Goals:**
- Ranges (`[1-3]`).
- Grouped ASCII brackets (`[1, 2]`).
- Superscripts or footnote syntax.
- Checking that a cited passage supports its claim.
- Any UI change.

## Decisions

**1. Normalize the answer text once, in the library, before extracting citations.** `citations.normalize_markers(text)` rewrites the recognised markers to `[n]`. `StudyNotesRAG.ask` calls it right after `generate`, then calls `extract_citations` on the normalized text. `Answer.text` holds the normalized text, so the CLI, the API, and the page all see `[n]`, and `app.js` needs no change.

*Rejected:*
- *Teaching every parser every form*, meaning `extract_citations` in Python and `formatAnswer` in JS: two places to keep in sync, and the copied text would still have `【1】`.
- *Normalizing only for parsing and keeping the raw text*: citations would be found, but the page couldn't make `【1】` clickable without its own copy of the rules.
- *Normalizing in the generator*: `generate` returns what the LLM said, which is useful for `--show-prompt`-style debugging. Citations are the citation module's job.

**2. Which forms are recognised.**

| Form | Example | Becomes |
|---|---|---|
| ASCII | `[2]` | `[2]` (unchanged) |
| CJK lenticular brackets, the gpt-oss default | `【2】` | `[2]` |
| CJK lenticular brackets with a suffix | `【2†L3-L5】` | `[2]` |
| Fullwidth square brackets | `［2］` | `[2]` |
| CJK tortoise-shell brackets | `〔2〕` | `[2]` |
| Grouped fullwidth | `【1, 3】`, `【1，3】` | `[1][3]` |

Grouped ASCII `[1, 2]` is **not** rewritten. In the probe it was a Python list, and plain prose about data ("the array [1, 2]") is common in study notes. The fullwidth brackets never occur in code or data in these notes, so rewriting them is safe.

The forms are given by one regex per bracket pair, kept in a small table at the top of `citations.py`, so adding another style later means adding one line.

**3. Code spans are found first and skipped.** A helper splits the text into code and non-code segments:
- fenced blocks (```` ``` ```` up to the next ```` ``` ````);
- inline code (`` `…` `` within one line).

Normalization rewrites only the non-code segments. `extract_citations` scans only the non-code segments, so `` `xs[1]` `` no longer becomes a citation and `` `ys[9]` `` no longer becomes an invalid reference. An unclosed backtick or fence is treated as plain text, the safer reading because it keeps citations working.

*Rejected:* a full Markdown parser. It would be a dependency for one job, against the project's plain-Python rule.

**4. The prompt asks for the ASCII form; the code doesn't rely on it.** `SYSTEM_PROMPT`'s citation rule gains: "Use plain ASCII square brackets with one number each, like [1] or [2][3], never 【】 or other brackets." It should make other forms rarer. Decision 1 is what makes the result correct either way. The existing "Grounded prompt" requirement (the "ONLY" rule, numbered passages) is untouched.

**5. Offline tests use fixed answer strings and a fake LLM.**
- `extract_citations` and `normalize_markers` are tested directly on the spec's strings.
- `rag.ask` is tested with a fake LLM returning `【n】` answers.
- The offline extractive LLM only ever writes `[n]`, so its outputs must be byte-for-byte unchanged; that's a regression test.

## Risks / Trade-offs
- [A future model invents yet another style] → it's one table row to add. Unrecognised styles behave as before: the answer just has no citations.
- [A genuine `【n】` in a student's notes, quoted by the LLM, gets rewritten] → the only effect is a `[n]` link to the passage the answer quotes, which is harmless.
- [Grouped ASCII citations `[1, 2]` from a model stay unparsed] → not seen in the probe. The prompt asks for `[1][2]`. Revisit if it appears.
- [`Answer.text` is no longer byte-identical to the LLM's reply] → intended and documented. The raw reply is still visible in debugging through `generate`'s return value.
