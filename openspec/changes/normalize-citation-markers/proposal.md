## Why
Citations are what make a RAG answer checkable, and right now many answers silently lose them. The Groq model (`openai/gpt-oss-120b`) often writes citations as `【1】` instead of `[1]`. In a probe of five questions against the sample notes, two answers used only `【n】` markers. Every citation was lost, with no Sources section and no clickable markers, even though the answers were grounded. The parser only recognises ASCII `[n]`.

The same probe showed the opposite problem: an answer about Python contained the list `` `[1, 2, 3]` `` in inline code. The parser treats anything that looks like `[n]` as a citation, including code such as `` `xs[1]` ``. That can add a wrong source, or a false "cited a passage that doesn't exist" warning.

The concept is **citation normalization**. An LLM's output format is a request, not a guarantee, so a RAG system has to accept the reasonable variants a model actually produces, reduce them to one canonical form, and not mistake other text (here, code) for citations.

## What Changes
- **More citation forms recognised:** `【n】`, `【n†…】` (with a suffix after the number), grouped `【1, 2】`, and the fullwidth `［n］` and `〔n〕` are all recognised as citations, as well as `[n]`.
- **One citation style in the answer:** the returned answer text rewrites every recognised marker to `[n]`, one number per bracket (`【1, 2】` → `[1][2]`). The CLI, the API, the web page and its Copy button all see the same form, and the page needs no change.
- **Code is never a citation:** markers inside inline code (`` `…` ``) or fenced code blocks (```` ``` ````) are left alone, neither rewritten nor parsed.
- **Grouped ASCII brackets are not rewritten:** `[1, 2]` is left as text, because it's too often real data or code.
- **Prompt:** the answering prompt asks explicitly for ASCII square brackets with one number each, for example `[1]` or `[2][3]`. This reduces how often other forms appear; the normalization above is what guarantees the result.

## Capabilities
### New Capabilities
- None.

### Modified Capabilities
- `citations`:
  - the "Map citation markers to sources" requirement now covers the extra marker forms and excludes code;
  - new requirements: one citation style in the returned answer, and code is not a citation.

## Impact
- `notes_rag/citations.py`: a `normalize_markers(text)` function, plus code-aware marker finding in `extract_citations`.
- `notes_rag/rag.py`: `ask` normalizes the answer text before extracting citations, so `Answer.text` comes back normalized.
- `notes_rag/generator.py`: one more line in `SYSTEM_PROMPT` about the citation format.
- New tests in `tests/test_13_citation_markers.py`; the existing citation and generation tests must still pass.
- No API, UI or dependency changes.
- Out of scope: citation ranges like `[1-3]`, and checking that a cited passage actually supports the claim (a grounding check).
