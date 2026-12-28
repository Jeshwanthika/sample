## ADDED Requirements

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

## MODIFIED Requirements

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
