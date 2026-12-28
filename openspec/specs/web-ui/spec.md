# web-ui Specification

## Purpose
A single browser page for the Study Notes Assistant that lets a student upload notes, chat with them, check every answer's sources, and see how each answer was produced, using only the HTTP API.

## Requirements

### Requirement: Page is plain and self-contained
The page SHALL be plain HTML, CSS and JavaScript served from the API, with no build step, no framework, and no assets loaded from other sites. It SHALL call only `/api/` endpoints and contain no retrieval, prompting or citation logic.

#### Scenario: Opens from the server
- **WHEN** the user runs `python cli.py serve` and opens `http://127.0.0.1:8000/`
- **THEN** the page loads with the sidebar and the chat area

#### Scenario: No external assets
- **WHEN** the page's HTML is inspected
- **THEN** it references no script, stylesheet, font or image from another origin

#### Scenario: Only the API is called
- **WHEN** the page's script is inspected
- **THEN** every request it makes is to a URL starting with `/api/`

### Requirement: Upload notes
The sidebar SHALL let the user upload one or more `.pdf`, `.md` or `.txt` files by dragging them onto an upload area or choosing them with a file picker. It SHALL show progress while uploading, then each file's ingest result, and refresh the document list, source dropdown and status.

#### Scenario: Drag and drop
- **WHEN** the user drops a `.md` file on the upload area
- **THEN** a progress indicator is shown while it uploads
- **AND** the result shows the file name and its chunk count
- **AND** the file appears in the document list and the source dropdown

#### Scenario: File picker
- **WHEN** the user activates the upload area with the keyboard (Enter or Space) and chooses two files
- **THEN** both files are uploaded and listed in the result

#### Scenario: Rejected upload
- **WHEN** the user uploads a `.pptx` file or a file over 20 MB
- **THEN** the API's error message is shown next to the upload area, with no pop-up alert
- **AND** the document list is unchanged

### Requirement: Documents, source filter and status
The sidebar SHALL list the indexed files with their chunk counts, offer a "Source" dropdown with "All" plus one entry per file, and show a status box with the embedding model, LLM name, chunk count, chunk size, overlap, top_k and min_score.

#### Scenario: Sidebar on load
- **WHEN** the page loads with the sample notes indexed
- **THEN** the document list shows the three sample files with chunk counts
- **AND** the "Source" dropdown offers All and those three files
- **AND** the status box shows the model, LLM, chunk count and settings

#### Scenario: Filter by source
- **WHEN** the user selects `computer_networks.md` in the dropdown and asks "What are the layers?"
- **THEN** every retrieved chunk in that answer's "How this answer was made" panel comes from `computer_networks.md`

### Requirement: Chat
The main area SHALL show the conversation's messages in order, send the typed question when Enter is pressed (Shift+Enter adds a new line), and disable sending while an answer is pending.

#### Scenario: Ask and follow up
- **WHEN** the user types "Where does the oxygen released in photosynthesis come from?", presses Enter, then asks "and why?"
- **THEN** both questions and both answers appear in order
- **AND** the second answer shows a `(searched: …)` line with the standalone question

#### Scenario: Sending is disabled while waiting
- **WHEN** a question has been sent and the answer hasn't arrived
- **THEN** the input shows a pending state and a second Enter does not send another request

### Requirement: One session per tab, with reset
The page SHALL create a new random session id when it loads, so each browser tab has its own conversation, and a "New conversation" button SHALL reset the session through the API and clear the messages.

#### Scenario: New conversation
- **GIVEN** the user asked a question
- **WHEN** they press "New conversation" and then ask "and why?"
- **THEN** the message history is cleared
- **AND** the new answer shows no `(searched: …)` line

#### Scenario: Separate tabs
- **GIVEN** a question was asked in one tab
- **WHEN** the user asks "and why?" in a second tab
- **THEN** the second tab's answer shows no `(searched: …)` line

#### Scenario: Reload starts over
- **WHEN** the user reloads the page
- **THEN** the message history is empty

### Requirement: Citations under each answer
Each `[n]` marker in an answer SHALL be clickable, and each answer SHALL list its citations with file, page or section, and snippet. Activating a marker SHALL reveal and highlight the matching citation.

#### Scenario: Click a citation
- **WHEN** the user clicks `[2]` in an answer, or tabs to it and presses Enter
- **THEN** the citation for passage 2 is shown and highlighted, with its file, location and snippet

### Requirement: Rewrite line and invalid-citation warning
An answer SHALL show `(searched: <standalone question>)` when the standalone question differs from what was typed, and a visible warning listing the numbers when the model cited passages that don't exist.

#### Scenario: Invalid citations
- **WHEN** an answer's response has invalid refs `[7]`
- **THEN** a warning under the answer says the model cited a passage that doesn't exist, naming 7

### Requirement: Not-found reply looks different
When the API reports `not_found`, the page SHALL show the reply in a distinct, neutral style instead of the normal answer style, with no citations.

#### Scenario: Question outside the notes
- **WHEN** the user asks something their notes don't cover
- **THEN** the reply "I couldn't find this in your notes." is shown in the neutral not-found style

### Requirement: How this answer was made
Each answer SHALL have a collapsible "How this answer was made" panel, closed by default, showing the standalone question, every retrieved chunk with its rank, similarity score, file and location, and the retrieve and generate timings.

#### Scenario: Open the panel
- **WHEN** the user opens the panel under an answer, by clicking it or with the keyboard
- **THEN** it shows the standalone question, the retrieved chunks ranked from 1 with their scores, and both timings

### Requirement: Errors shown inline
API and network errors SHALL be shown as text next to the input (for chat) or the upload area (for uploads), and SHALL NOT use pop-up alerts. The user's typed question SHALL be kept when sending fails.

#### Scenario: Server stopped
- **WHEN** the server is stopped and the user sends a question
- **THEN** an error message appears next to the input, with no pop-up alert
- **AND** the typed question is still in the input box

### Requirement: Themes, widths and keyboard access
The page SHALL follow the system's light or dark setting, SHALL be usable without horizontal scrolling at 1280px and 375px wide, and SHALL be fully usable with the keyboard, with visible focus.

#### Scenario: Dark mode
- **WHEN** the operating system is in dark mode
- **THEN** the page uses a dark color scheme with readable text

#### Scenario: Narrow screen
- **WHEN** the window is 375px wide
- **THEN** the sidebar stacks above or collapses away from the chat, and nothing scrolls horizontally

#### Scenario: Keyboard only
- **WHEN** the user uses only Tab, Shift+Tab, Enter and Space
- **THEN** they can upload a file, choose a source, ask a question, open a citation and the "How this answer was made" panel, and start a new conversation, always seeing which element has focus
