# http-api Specification

## Purpose
Lets a local web UI use the Study Notes Assistant over HTTP: upload notes, list them, search them and chat with them, with every request handled by the same RAG library the CLI uses.

## Requirements

### Requirement: Upload and ingest documents
`POST /api/documents` SHALL accept one or more files as multipart form data, save each under the upload folder by its base file name, ingest them into the index, and return, for each file, its name and ingest stats (chunks, new chunks), plus the index's total chunk count.

#### Scenario: Upload notes
- **WHEN** a client uploads `extra_notes.md` with Markdown content
- **THEN** the response status is 200
- **AND** the response lists `extra_notes.md` with a chunk count greater than 0
- **AND** the file exists in the upload folder
- **AND** `GET /api/documents` now lists `extra_notes.md`

#### Scenario: Upload several files
- **WHEN** a client uploads `a.md` and `b.txt` in one request
- **THEN** the response lists both files with their stats

#### Scenario: Path in the file name is ignored
- **WHEN** a client uploads a file named `../../evil.md`
- **THEN** it is saved as `evil.md` inside the upload folder and nowhere else

#### Scenario: No files
- **WHEN** a client calls `POST /api/documents` without any file
- **THEN** the response status is 400 with an `error` message

### Requirement: Reject unsupported or oversized uploads
The upload endpoint SHALL reject the whole request, saving and ingesting nothing, when any file is not `.pdf`, `.md` or `.txt` (status 415) or is larger than 20 MB (status 413).

#### Scenario: Unsupported type
- **WHEN** a client uploads `slides.pptx`
- **THEN** the response status is 415 with an `error` message naming the allowed types
- **AND** nothing is saved or ingested

#### Scenario: File too large
- **WHEN** a client uploads a `.txt` file of 20 MB plus 1 byte
- **THEN** the response status is 413 with an `error` message
- **AND** nothing is saved or ingested

#### Scenario: One bad file rejects the batch
- **WHEN** a client uploads `good.md` and `bad.exe` together
- **THEN** the response status is 415 and `good.md` is not saved or ingested

### Requirement: List indexed documents
`GET /api/documents` SHALL return every indexed file name with its number of chunks, sorted by file name.

#### Scenario: Sample notes listed
- **GIVEN** the sample notes are indexed
- **WHEN** a client calls `GET /api/documents`
- **THEN** the response lists `biology_photosynthesis.pdf`, `computer_networks.md` and `python_basics.md`, each with a chunk count greater than 0
- **AND** the chunk counts add up to the index's total chunk count

### Requirement: Search without an LLM
`POST /api/search` SHALL take a `question` and an optional `source` filter, run retrieval only (no LLM call), and return the ranked hits, each with rank, score, source, location and text, identical to the library's retrieval for the same input.

#### Scenario: Search
- **WHEN** a client searches "Where does the oxygen released in photosynthesis come from?"
- **THEN** the response contains hits with rank, score, source, location and text
- **AND** the hits match the library's retrieval for that question, in the same order
- **AND** the LLM is not called

#### Scenario: Search with a source filter
- **WHEN** a client searches "What are the layers?" with source "networks"
- **THEN** every hit's source is `computer_networks.md` and the first hit has rank 1

#### Scenario: Unknown source
- **WHEN** a client searches with source "chemistry" and no such file is indexed
- **THEN** the response status is 400 and the `error` lists the indexed file names

### Requirement: Chat with follow-ups per session
`POST /api/chat` SHALL take a `session_id`, a `question` and an optional `source`, run one conversation turn for that session (follow-ups rewritten as in the conversation capability), and return the answer, a `not_found` flag that is true exactly when the answer is the not-found reply, the standalone question, citations (ref, source, location, snippet), invalid refs, hits (rank, score, source, location, text) and timings.

#### Scenario: First question
- **WHEN** a client sends "Where does the oxygen released in photosynthesis come from?" for session "s1"
- **THEN** the response contains a non-empty answer, `not_found` false, the standalone question equal to the question, at least one citation with ref, source, location and snippet, the hits with scores, `invalid_refs`, and timings

#### Scenario: Follow-up in the same session
- **GIVEN** session "s1" asked "Where does the oxygen released in photosynthesis come from?"
- **WHEN** the client sends "and why?" for session "s1" with the offline LLM
- **THEN** the standalone question is "Where does the oxygen released in photosynthesis come from? and why?"

#### Scenario: Chat with a source filter
- **WHEN** a client sends "What are the layers?" for a session with source "networks"
- **THEN** every hit's source is `computer_networks.md`

#### Scenario: Not-found answer is flagged
- **WHEN** a chat question retrieves no passages
- **THEN** the answer is "I couldn't find this in your notes." and `not_found` is true

### Requirement: Sessions are independent
The API SHALL keep one conversation per `session_id` in memory and SHALL NOT let one session's history affect another's.

#### Scenario: Two sessions
- **GIVEN** session "s1" asked "Where does the oxygen released in photosynthesis come from?"
- **WHEN** session "s2" sends "and why?"
- **THEN** the standalone question for "s2" is "and why?"

### Requirement: Reset a session
`POST /api/chat/reset` SHALL take a `session_id` and clear that session's conversation, leaving other sessions untouched. Resetting an unknown session SHALL succeed and change nothing.

#### Scenario: Reset then follow-up
- **GIVEN** session "s1" asked a question
- **WHEN** the client resets "s1" and then sends "and why?" for "s1"
- **THEN** the reset returns status 200
- **AND** the standalone question is "and why?"

#### Scenario: Reset keeps other sessions
- **GIVEN** sessions "s1" and "s2" each asked a question
- **WHEN** the client resets "s1"
- **THEN** a follow-up in "s2" is still rewritten using its history

#### Scenario: Unknown session
- **WHEN** the client resets session "never-used"
- **THEN** the response status is 200

### Requirement: Report status
`GET /api/status` SHALL return the index's chunk count, the embedding model name, the LLM name, and the current chunk size, chunk overlap, `top_k` and `min_score`.

#### Scenario: Status
- **WHEN** a client calls `GET /api/status`
- **THEN** the response contains the chunk count, embedding model, LLM name, chunk size, chunk overlap, top_k and min_score matching the running pipeline's settings

### Requirement: JSON errors
Every error response SHALL have a JSON body `{"error": "<message>"}`: status 400 for an empty or missing question or session id, a malformed body or an unknown source; 404 for an unknown route or missing static file; 405 for a wrong HTTP method; 413 and 415 for rejected uploads; and 500 for unexpected failures.

#### Scenario: Empty question
- **WHEN** a client sends a question of "   " to `/api/search` or `/api/chat`
- **THEN** the response status is 400 with an `error` message

#### Scenario: Malformed body
- **WHEN** a client sends `/api/chat` a body with no `session_id`
- **THEN** the response status is 400 with an `error` message

#### Scenario: Unexpected failure
- **GIVEN** the LLM raises an error while answering
- **WHEN** a client sends a chat question
- **THEN** the response status is 500 with an `error` message

#### Scenario: Unknown route
- **WHEN** a client requests `GET /api/nope`
- **THEN** the response status is 404 with a JSON body `{"error": "..."}` and no `detail` field

#### Scenario: Wrong method
- **WHEN** a client sends `GET /api/chat`
- **THEN** the response status is 405 with a JSON body `{"error": "..."}`

### Requirement: Serve locally
The CLI SHALL provide `python cli.py serve`, which starts the API bound to 127.0.0.1 on port 8000 by default, with `--port` and `--host` options.

#### Scenario: Default address
- **WHEN** the user runs `python cli.py serve`
- **THEN** the server is started on host 127.0.0.1 and port 8000

#### Scenario: Custom port
- **WHEN** the user runs `python cli.py serve --port 9000`
- **THEN** the server is started on host 127.0.0.1 and port 9000

### Requirement: Serve the web page
`GET /` SHALL return the web UI's HTML page, and `/static/<file>` SHALL serve the page's CSS and JavaScript with matching content types. The page and its files SHALL be served by the same `serve` command as the API.

#### Scenario: Page at the root
- **WHEN** a client requests `GET /`
- **THEN** the response status is 200 with content type `text/html`
- **AND** the body is the web UI page

#### Scenario: Static files
- **WHEN** a client requests `/static/style.css` and `/static/app.js`
- **THEN** each returns status 200, with content types `text/css` and a JavaScript type respectively

#### Scenario: Missing static file
- **WHEN** a client requests `/static/missing.js`
- **THEN** the response status is 404 with a JSON body `{"error": "..."}`
