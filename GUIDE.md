# Learning guide: RAG fundamentals the OpenSpec way

You'll go through RAG one concept at a time. Each concept is an OpenSpec **change** that's already specified *and* implemented, so you can study what was agreed (the spec) next to how it was built (the code). At the end, you'll build a change yourself.

---

## Part 0 · Setup (about 15 min)

### Python app
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env            # paste your Groq key: GROQ_API_KEY=gsk_...
pytest -q                       # should print: 30 passed
```

### OpenSpec CLI
OpenSpec needs **Node.js 20.19 or newer** (`node --version`).
```bash
npm install -g @fission-ai/openspec@latest
openspec --version

cd study-notes-rag
openspec init                   # pick your AI tool (Claude Code, Cursor, Copilot…). This adds the /opsx commands.
                                # If it asks about the existing openspec/ folder, keep the existing files.
openspec list                   # shows the 8 changes
openspec validate --all --strict
```

### How OpenSpec is organised here
```
openspec/
├── config.yaml            # project context + rules injected into every AI step (read it!)
├── specs/                 # SOURCE OF TRUTH: how the system behaves now. Starts empty, fills up as you archive.
└── changes/
    ├── add-document-loading/        ┐
    ├── add-text-chunking/           │
    ├── add-embedding-index/         │  7 changes: specified + implemented
    ├── add-similarity-retrieval/    │  (all tasks [x]); you archive them as you learn
    ├── add-grounded-answers/        │
    ├── add-source-citations/        │
    ├── add-retrieval-evaluation/    ┘
    └── add-document-filter/         ← EXERCISE: specified, NOT implemented (tasks [ ])
```
Each change folder contains:
- **`proposal.md`**: *why* this change exists and *what* changes.
- **`specs/<capability>/spec.md`**: the requirements (`SHALL`) and scenarios (`WHEN` / `THEN`). Eavery scenario maps to a test.
- **`design.md`**: *how* it's built, and the **alternatives rejected and why**. This is where most of the learning is.
- **`tasks.md`**: the implementation checklist.

The OpenSpec loop you'll practise:

**propose** (agree on what to build) → **apply** (implement the tasks) → **verify** (tests pass, the spec is met) → **archive** (the spec merges into `openspec/specs/`)

---

## Part 1 · The learning path (one change per sitting)

For **each** change, do the same 6 steps:

| Step | Do |
|---|---|
| 1. Read the *why* | `openspec show <change>` or open `proposal.md` |
| 2. Read the *contract* | `specs/<capability>/spec.md`. Predict how you'd implement it. |
| 3. Read the *decisions* | `design.md`, especially "Rejected" and "Learning notes" |
| 4. Read the *code* | The module named in the table below. Compare it with your prediction. |
| 5. Run + experiment | The commands below |
| 6. Verify + archive | `pytest -q tests/test_<n>_*.py`, then `openspec archive <change> -y`, then open the new file under `openspec/specs/` |

> Archive in order (1 → 7). The exercise adds a requirement to the `retrieval` spec, which only exists after change 4 is archived.

### 1 · `add-document-loading` → `notes_rag/loader.py`
**Concept:** RAG can only use text you extract. Location (page/section) must travel with it.
```bash
python cli.py ingest sample_notes/
python cli.py inspect --chunks 3
```
**Experiment:** drop one of your own PDFs into a new folder and ingest it. Is the text clean? Try a scanned PDF: what happens, and why? (See "Risks" in `design.md`.)

### 2 · `add-text-chunking` → `notes_rag/chunker.py`
**Concept:** chunk size trades precision against context; overlap protects boundary sentences.
```bash
python cli.py inspect --chunks 6          # look at where chunk 1 ends and chunk 2 starts: see the overlap
python -c "from notes_rag.chunker import chunk_text; [print(repr(c),'\n') for c in chunk_text(open('sample_notes/python_basics.md').read(), 200, 50)]"
```
**Experiment:** set overlap to 0. Find a sentence that is now cut in half.

### 3 · `add-embedding-index` → `notes_rag/embedder.py`, `notes_rag/vector_store.py`
**Concept:** text becomes vectors; similar meaning means vectors are close; search is one matrix multiply.
```bash
python -c "
from notes_rag.embedder import get_embedder
e = get_embedder('sentence-transformers/all-MiniLM-L6-v2')
v = e.embed(['How do plants make food?', 'Photosynthesis converts light energy into glucose', 'TCP uses a three-way handshake'])
print('shape', v.shape); print('plants vs photosynthesis', round(float(v[0]@v[1]),3)); print('plants vs TCP', round(float(v[0]@v[2]),3))"
python cli.py ingest sample_notes/         # run twice: the 2nd run adds 0 chunks (idempotent)
```
**Experiment:** open `index/chunks.jsonl` and `index/meta.json`. Then change `NOTES_EMBED_MODEL` without deleting the index and read the error. Why must it refuse?

### 4 · `add-similarity-retrieval` → `notes_rag/retriever.py`
**Concept:** top-k nearest chunks, plus a minimum score so weak matches are dropped.
```bash
python cli.py search "Why do leaves look green?"
python cli.py search "Who won the football world cup?"       # what scores does an unrelated question get?
NOTES_MIN_SCORE=0 python cli.py search "Who won the football world cup?"
```
**Experiment:** note the score of the right chunk versus unrelated ones for 5 questions. Where would *you* set `min_score`?

### 5 · `add-grounded-answers` → `notes_rag/generator.py`, `notes_rag/rag.py`
**Concept:** the prompt is the contract. Rules + numbered context + question, plus a not-found path.
```bash
python cli.py ask "Where does the oxygen in photosynthesis come from?" --show-prompt
python cli.py ask "Who won the football world cup?"           # expect: I couldn't find this in your notes.
```
**Experiment:** in `SYSTEM_PROMPT`, delete the line "Do not add facts from outside the passages" and ask "What is the Calvin cycle and who discovered it?". Does the model add outside knowledge? Restore the line afterwards.

### 6 · `add-source-citations` → `notes_rag/citations.py`
**Concept:** `[n]` maps back to file + page, so answers can be checked; invented references are flagged.
```bash
python cli.py ask "Which port and protocol does DNS use?" --show-context
```
**Experiment:** do the cited passages really contain each fact? Ask a question that needs two files (e.g. "Compare TCP with Python lists") and look at the sources.

### 7 · `add-retrieval-evaluation` → `notes_rag/evaluation.py`
**Concept:** measure, don't guess. Hit rate@k and MRR on questions with known answers.
```bash
python cli.py eval
# experiment: smaller chunks, new index folder so runs don't mix
NOTES_CHUNK_SIZE=200 NOTES_INDEX_DIR=index_200 python cli.py ingest sample_notes/
NOTES_CHUNK_SIZE=200 NOTES_INDEX_DIR=index_200 python cli.py eval
NOTES_TOP_K=2 python cli.py eval
python cli.py eval --with-answers                             # also checks keywords in generated answers
```
**Experiment:** add 5 questions about *your own* notes to `eval/questions.json`. That's your benchmark from now on.

✅ After archiving all 7, `openspec/specs/` holds 7 capability specs describing exactly how your RAG app behaves. `openspec list --specs` shows them.

---

## Part 2 · Exercise: build `add-document-filter` yourself ✅

This change is **specified but not implemented**: restrict retrieval to one file, e.g. `--source networks`. It teaches **metadata filtering**, which every real vector database provides.

1. Read `openspec/changes/add-document-filter/` (proposal, spec, design hints, tasks).
2. Implement it, either:
   - **By hand** (best for learning): follow `tasks.md` and tick each box as you go. Or
   - **With your AI coding tool:** run `/opsx:apply add-document-filter` and review every line it writes against the spec.
3. Write `tests/test_8_filter.py`, one test per scenario, and run `pytest -q`.
4. `openspec validate add-document-filter --strict`
5. `openspec archive add-document-filter -y`, then check that `openspec/specs/retrieval/spec.md` now has the new requirement.

**Self-check:** why is filtering *before* ranking better than filtering the top-k afterwards? (The design doc explains.)

---

## Part 3 · Your own changes (practise `propose`)

Now write the spec yourself first. In your AI tool, run `/opsx:propose <name>` (or `/opsx:explore` to think it through), review and edit the proposal, specs and tasks until you agree, then apply.

Fundamentals-level ideas, in rough order of difficulty:
- ~~`add-chat-memory`~~ done as `add-conversational-followups`: follow-up questions ("and why is that?") are rewritten into standalone questions using the last few turns. Read its proposal and design as a worked example, then try it: `python cli.py chat`, ask a question, then "and why?".
- `add-web-ui`: a small FastAPI + HTML page for upload and ask.
- `add-index-management`: list and delete documents from the index.
- `add-ocr`: scanned PDFs via Tesseract.
- `add-token-based-chunking`: size chunks by tokens instead of characters; compare with `eval`.

When these feel easy, you're ready for the advanced topics you've already seen: hybrid search, reranking, query rewriting, grounding checks and knowledge graphs. Each one can be added here as its own OpenSpec change and measured with your eval set.

---

## Troubleshooting
- **`Index was built with '…' but the current model is '…'`**: delete the `index/` folder and re-ingest.
- **Groq 429 / rate limit**: retried automatically. Wait a minute if it keeps happening (free tier).
- **Everything says "not found"**: run `search`. If scores are just below `NOTES_MIN_SCORE`, lower it.
- **`openspec validate` complains**: requirements need `SHALL`/`MUST`, and every requirement needs at least one `#### Scenario:` with `- **WHEN**` / `- **THEN**` bullets.
