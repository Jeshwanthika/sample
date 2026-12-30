# Study Notes Assistant: RAG from scratch, built with OpenSpec

Ask questions about your own study notes (PDF, Markdown, text) and get answers **grounded in your notes**, with **file + page/section citations**.

It's built for learning:
- **No RAG frameworks.** Every step (loading, chunking, embeddings, vector search, prompting, citations, evaluation) is hand-written in plain Python and numpy, with comments explaining the concept.
- **Spec-driven with [OpenSpec](https://github.com/Fission-AI/OpenSpec).** Each RAG concept is one OpenSpec change (`proposal → specs → design → tasks`), one module and one test file. You can study the app one concept at a time.

👉 **Start with [GUIDE.md](GUIDE.md)**: the step-by-step learning path.

---

## Architecture

```mermaid
flowchart LR
    subgraph INGEST["INGEST — python cli.py ingest notes/ (once per document)"]
        F[PDF / MD / TXT files] --> L["1 · loader<br/>Page(text, file, page/section)"]
        L --> C["2 · chunker<br/>~500-char chunks, 100 overlap"]
        C --> E["3 · embedder<br/>all-MiniLM-L6-v2 → 384-d vectors"]
        E --> V[("3 · vector_store<br/>vectors.npy + chunks.jsonl")]
    end
    subgraph ASK["ASK — python cli.py ask '...' (every question)"]
        Q[Question] --> QE[embed question<br/>same model]
        QE --> R["4 · retriever<br/>cosine top-k ≥ min_score"]
        V -.-> R
        R --> P["5 · generator<br/>rules + numbered chunks + question"]
        P --> G[Groq LLM<br/>gpt-oss-120b]
        G --> CI["6 · citations<br/>[n] → file, page"]
        CI --> A[Answer + sources]
    end
    EV["7 · evaluation<br/>hit rate@k, MRR"] -.measures.-> R
```

| # | RAG concept | OpenSpec change | Code | Tests |
|---|---|---|---|---|
| 1 | Document loading | `add-document-loading` | `notes_rag/loader.py` | `tests/test_1_loading.py` |
| 2 | Chunking | `add-text-chunking` | `notes_rag/chunker.py` | `tests/test_2_chunking.py` |
| 3 | Embeddings + vector store | `add-embedding-index` | `notes_rag/embedder.py`, `vector_store.py` | `tests/test_3_index.py` |
| 4 | Retrieval | `add-similarity-retrieval` | `notes_rag/retriever.py` | `tests/test_4_retrieval.py` |
| 5 | Grounded generation | `add-grounded-answers` | `notes_rag/generator.py`, `rag.py` | `tests/test_5_generation.py` |
| 6 | Citations | `add-source-citations` | `notes_rag/citations.py` | `tests/test_6_citations.py` |
| 7 | Evaluation | `add-retrieval-evaluation` | `notes_rag/evaluation.py` | `tests/test_7_evaluation.py` |
| 8 | Metadata filtering (**exercise**: you build it) | `add-document-filter` | — | — |
| 9 | Conversational query rewriting | `add-conversational-followups` | `notes_rag/conversation.py` | `tests/test_9_conversation.py` |
| 10 | Serving the pipeline over HTTP | `add-http-api` | `notes_rag/api.py` | `tests/test_10_api.py` |
| 11 | Making RAG inspectable (web UI) | `add-web-ui` | `static/` (HTML, CSS, JS) | `tests/test_11_web_ui.py` + by-hand checklist |
| 13 | One citation style (fullwidth `【n】` markers, code skipped) | `normalize-citation-markers` | `notes_rag/citations.py` | `tests/test_13_citation_markers.py` |
| 14 | Making grounding visible (web UI design, themes) | `update-web-ui-design` | `static/` (+ `theme.js`, `render.js`) | `tests/test_14_web_ui_design.py` (helpers need Node) + by-hand checklist |

`notes_rag/rag.py` wires the steps together. Read it first to see the whole flow in about 60 lines.

## Flow

**Ingest** (`python cli.py ingest sample_notes/`)
1. **Load:** PDFs are read page by page, and Markdown is split at headings. Text is cleaned, and each piece keeps its *file + page/section*.
2. **Chunk:** each page/section is cut into roughly 500-character pieces at sentence boundaries, with 100 characters of overlap. A chunk never crosses a page.
3. **Embed + store:** each chunk becomes a 384-number unit vector. Vectors go to `index/vectors.npy` and chunk text and metadata to `index/chunks.jsonl`. Re-ingesting skips chunks already stored.

**Ask** (`python cli.py ask "Why do leaves look green?"`)

4. **Retrieve:** the question is embedded with the same model. Its similarity to every chunk is computed in one matrix multiply. The app keeps the top 4 with score ≥ 0.25.
5. **Generate:** the app builds a prompt (grounding rules, then numbered chunks labelled with their source, then the question) and sends it to Groq. If nothing was retrieved, it replies "I couldn't find this in your notes." without calling the LLM.
6. **Cite:** the `[n]` markers in the answer are mapped back to file + page. Numbers that weren't in the context are flagged.

**Measure** (`python cli.py eval`)

7. For each question in `eval/questions.json`, the app checks whether the page/section known to hold the answer was retrieved, and at what rank. It reports **hit rate@k** and **MRR**.

## Quick start

```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                     # add your GROQ_API_KEY

python cli.py ingest sample_notes/
python cli.py search "Why do leaves look green?"         # retrieval only, shows scores
python cli.py ask "Why do leaves look green?" --show-prompt
python cli.py eval
pytest -q                                                # 30 tests, fully offline
```

No API key yet? Everything still runs: answers fall back to quoting the best-matching sentences. Without `sentence-transformers`, a simple offline word-hashing embedder is used (lower quality).

## Commands

| Command | What it shows you |
|---|---|
| `ingest <path>` | Files → pages → chunks → vectors, with counts |
| `inspect --chunks N` | Index size, chunk length stats, the first N chunks |
| `search "<q>"` | Retrieval only: rank, similarity score, location, text |
| `ask "<q>" [--show-prompt] [--show-context]` | The full RAG answer and sources; optionally the exact prompt |
| `eval [file] [--with-answers]` | Hit rate, MRR (and keyword recall) per question |
| `chat` | Several questions in a row. Follow-ups like "and why?" are rewritten into a standalone question first, shown as `(searched: …)`; `/reset` starts over |
| `serve [--port 8000] [--host 127.0.0.1]` | The web UI at `http://127.0.0.1:8000/`, plus the HTTP API (interactive docs at `/docs`) |

## Web UI

Run `python cli.py serve` and open **http://127.0.0.1:8000/**. The page is plain files in `static/` (no build step, no framework) and only calls the `/api` endpoints below. Open DevTools → Network to watch every request.

- **Sidebar:** **New conversation** starts over (each browser tab has its own conversation). **Library**: drop `.pdf`/`.md`/`.txt` files on the drop zone or click **browse**; each indexed file is listed with a type badge and its chunk count. The **Index** card at the bottom shows Ready/Empty, the embedding model, the LLM, chunking and retrieval settings.
- **Sidebar tabs:** **Library** has your files; hover a file and click **×**, then **Remove?**, to take it out of the index. **Conversations** lists every saved conversation (stored as JSON in `<index_dir>/conversations/`, or `NOTES_CONVERSATION_DIR`). Click one to reopen it and keep asking, or use **×** to delete it.
- **Header:** the conversation title (your first question), **Search in** to limit the search to one file, and the light/dark toggle. The page follows your system theme until you pick one; the choice is remembered.
- **Answers:** **bold** is shown, citations are numbered chips. Click a chip to highlight its source card (file · page or section, snippet). Follow-ups like "and why?" show **Searched: "…"** with the rewritten question. A warning appears if the model cited a passage that doesn't exist.
- **How this answer was made** (open for the latest answer): what was searched, every retrieved passage with its rank, a score bar and the similarity score, and the retrieval/generation timings. Click a passage to read its text. Use it to see *why* an answer is good or bad.

## LLM playground

Open **http://127.0.0.1:8000/#playground** (or click **LLM playground** in the sidebar) to see that a real LLM writes the answers. It sends the same passages, question and instruction to the LLM and to the app's deterministic fallback, and shows them side by side:

- **Instruction:** "answer as a short poem" or "answer in Hindi" changes the LLM's answer. The fallback can't follow it.
- **Copied from notes:** how many sentences appear word for word in the passages. The fallback only copies.
- **Different answers:** the LLM's wording can change between runs, more so at a high temperature. The fallback's never does.
- **Receipts:** the model name, response id, token counts and time for each Groq call.

Without a `GROQ_API_KEY` the view says the LLM is off. Each run is a real API call. The temperature applies only here; the chat uses `NOTES_TEMPERATURE` (default 0.1).

## HTTP API (`python cli.py serve`)

A thin layer over the same library the CLI uses: no RAG logic lives in `notes_rag/api.py`. It listens on 127.0.0.1 only by default and has **no authentication**, so keep it local. Errors are always `{"error": "..."}`.

| Endpoint | Body | Returns |
|---|---|---|
| `POST /api/documents` | multipart `files` (`.pdf`, `.md`, `.txt`, max 20 MB each) | Per-file ingest stats and total chunks. Files are saved under `./uploads`. Wrong type → 415, too large → 413, and nothing in that request is saved |
| `GET /api/documents` | — | Indexed files with chunk counts |
| `POST /api/search` | `{"question", "source"?}` | Ranked hits (rank, score, source, location, text), no LLM |
| `POST /api/chat` | `{"session_id", "question", "source"?}` | Answer, standalone question, citations, invalid refs, hits, timings. Follow-ups are rewritten per session |
| `POST /api/playground` | `{"question", "instruction"?, "temperature"?, "runs"?}` | LLM and deterministic answers to the same prompt, with model, response id and token counts (runs 1–5, temperature 0–1.5) |
| `POST /api/chat/reset` | `{"session_id"}` | Clears that session (an unknown id is fine) |
| `POST /api/documents/delete` | `{"source"}` | Removes that file's chunks from the index and deletes its copy in `./uploads` (unknown file → 400) |
| `GET /api/conversations` | — | Saved conversations, newest first (id, title, question count, last update) |
| `POST /api/conversations/open` | `{"session_id"}` | The saved turns; also restores the history so follow-ups keep working after a restart |
| `POST /api/conversations/delete` | `{"session_id"}` | Deletes a saved conversation |
| `GET /api/status` | — | Chunk count, embedding model, LLM, chunk size/overlap, top_k, min_score |

Sessions live in memory and are cleared when the server restarts. Uploading a changed file under the same name adds its new chunks but keeps the old ones. To replace a file, remove it first, then upload it again.

## Settings (`.env` or environment)

| Variable | Default | Concept |
|---|---|---|
| `GROQ_API_KEY` | — | LLM access |
| `NOTES_GROQ_MODEL` | `openai/gpt-oss-120b` | Which LLM writes answers |
| `NOTES_CHUNK_SIZE` | `500` | Characters per chunk |
| `NOTES_CHUNK_OVERLAP` | `100` | Characters shared between neighbouring chunks |
| `NOTES_EMBED_MODEL` | `sentence-transformers/all-MiniLM-L6-v2` | Embedding model (`hashing` = offline) |
| `NOTES_TOP_K` | `4` | Chunks sent to the LLM |
| `NOTES_MIN_SCORE` | `0.25` | Similarity floor |
| `NOTES_INDEX_DIR` | `./index` | Where the index lives (use a new dir per experiment) |
| `NOTES_HISTORY_TURNS` | `3` | Earlier chat turns a follow-up can refer to |
| `NOTES_UPLOAD_DIR` | `./uploads` | Where `POST /api/documents` saves uploaded files |
