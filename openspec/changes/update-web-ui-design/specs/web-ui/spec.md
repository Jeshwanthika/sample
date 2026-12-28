## MODIFIED Requirements

### Requirement: Documents, source filter and status
The sidebar SHALL list the indexed files, each with a type badge (PDF, MD or TXT) and its chunk count, and SHALL end with an "Index" card showing Ready when chunks are indexed (Empty otherwise), the chunk count, embedding model, LLM, chunking (chunk size and overlap) and retrieval (top_k and min_score). The header SHALL offer a "Search in" dropdown with "All documents" plus one entry per file.

#### Scenario: Sidebar on load
- **WHEN** the page loads with the sample notes indexed
- **THEN** the document list shows the three sample files with their badges and chunk counts
- **AND** the "Search in" dropdown offers All documents and those three files
- **AND** the Index card shows Ready, 12 chunks, the embedding model, the LLM, "500 chars · 100 overlap" and the top_k and min_score

#### Scenario: Filter by source
- **WHEN** the user selects `computer_networks.md` in "Search in" and asks "What are the layers?"
- **THEN** every retrieved passage in that answer's "How this answer was made" panel comes from `computer_networks.md`
- **AND** the hint under the input says it is searching `computer_networks.md`

### Requirement: Chat
The main area SHALL show the conversation's messages in order, with questions as accent bubbles and answers beside an assistant avatar. It SHALL send the typed question when Enter is pressed or the Send button is activated (Shift+Enter adds a new line), and disable sending while an answer is pending. The header SHALL show the first question of the conversation, shortened, as its title, or "New conversation" before any question.

#### Scenario: Ask and follow up
- **WHEN** the user types "Where does the oxygen released in photosynthesis come from?", presses Enter, then asks "and why?"
- **THEN** both questions and both answers appear in order
- **AND** the second answer shows a "Searched: …" line with the standalone question
- **AND** the header title is the first question

#### Scenario: Sending is disabled while waiting
- **WHEN** a question has been sent and the answer hasn't arrived
- **THEN** the input shows a pending state, the Send button is disabled, and a second Enter does not send another request

### Requirement: One session per tab, with reset
The page SHALL create a new random session id when it loads, so each browser tab has its own conversation, and a "New conversation" button SHALL reset the session through the API, clear the messages and reset the title.

#### Scenario: New conversation
- **GIVEN** the user asked a question
- **WHEN** they press "New conversation" and then ask "and why?"
- **THEN** the message history is cleared
- **AND** the new answer shows no "Searched: …" line

#### Scenario: Separate tabs
- **GIVEN** a question was asked in one tab
- **WHEN** the user asks "and why?" in a second tab
- **THEN** the second tab's answer shows no "Searched: …" line

#### Scenario: Reload starts over
- **WHEN** the user reloads the page
- **THEN** the message history is empty and the title is "New conversation"

### Requirement: Citations under each answer
Each citation marker in an answer SHALL be shown as a numbered chip (the number without brackets) that is a button, and each answer SHALL show one source card per citation with its number, file · page or section, and snippet. Activating a chip SHALL scroll to and highlight the matching source card.

#### Scenario: Click a citation
- **WHEN** the user clicks chip 2 in an answer, or tabs to it and presses Enter
- **THEN** the source card for passage 2 is highlighted, showing its file, location and snippet

### Requirement: Rewrite line and invalid-citation warning
An answer SHALL show `Searched: "<standalone question>"` when the standalone question differs from what was typed, and a visible warning listing the numbers when the model cited passages that don't exist.

#### Scenario: Rewritten follow-up
- **WHEN** the standalone question differs from the typed question
- **THEN** the answer shows a "Searched:" line quoting the standalone question

#### Scenario: Invalid citations
- **WHEN** an answer's response has invalid refs `[7]`
- **THEN** a warning under the answer says the model cited a passage that doesn't exist, naming 7

### Requirement: How this answer was made
Each answer SHALL have a collapsible "How this answer was made" panel whose summary shows the passage count and total time. Inside, it SHALL show the standalone question, every retrieved passage with its rank, file · location, a score bar and the score, the passage text on request, and the retrieval and generation timings. The panel SHALL be open for the latest answer only: when a new answer arrives, earlier panels close.

#### Scenario: Latest answer open
- **WHEN** a second answer arrives
- **THEN** the second answer's panel is open and the first answer's panel is closed

#### Scenario: Open the panel
- **WHEN** the user opens the panel under an answer, by clicking it or with the keyboard, or looks at the latest answer's open panel
- **THEN** it shows the standalone question, the passages ranked from 1 with score bars and scores, and both timings
- **AND** activating a passage shows its text

### Requirement: Themes, widths and keyboard access
The page SHALL offer a light/dark toggle that uses the saved choice if there is one, otherwise the operating system's setting, and remembers a choice across reloads. The page SHALL be usable without horizontal scrolling at 1280px and 375px wide, and fully usable with the keyboard, with a visible focus ring.

#### Scenario: Dark mode
- **GIVEN** no theme was saved
- **WHEN** the operating system is in dark mode and the page loads
- **THEN** the page uses the dark theme with readable text

#### Scenario: Choice is remembered
- **WHEN** the user switches to light with the toggle and reloads the page while the system is in dark mode
- **THEN** the page uses the light theme

#### Scenario: Narrow screen
- **WHEN** the window is 375px wide
- **THEN** the sidebar stacks above the chat, and nothing scrolls horizontally

#### Scenario: Keyboard only
- **WHEN** the user uses only Tab, Shift+Tab, Enter and Space
- **THEN** they can switch the theme, upload a file, choose a source, ask a question, open a citation and the "How this answer was made" panel, and start a new conversation, always seeing which element has focus

## ADDED Requirements

### Requirement: Bold text in answers
Text wrapped in `**…**` in an answer SHALL be shown in bold without the asterisks. All other answer text SHALL be shown as plain text with its line breaks kept, and SHALL never be interpreted as HTML.

#### Scenario: Bold word
- **WHEN** an answer reads "All of the oxygen comes from **water** [1]."
- **THEN** "water" is shown in bold, without asterisks, followed by chip 1

#### Scenario: Markup stays text
- **WHEN** an answer contains `<b>hi</b>` or an unclosed `**`
- **THEN** those characters are shown exactly as written

### Requirement: Readable and easy to tap
Text SHALL have at least 4.5:1 contrast with the background it appears on, in both themes. Every control except the citation chips inside answer text SHALL be at least 44px high.

#### Scenario: Contrast in both themes
- **WHEN** the colour values of either theme are checked
- **THEN** body, muted, accent, warning and error text each have at least 4.5:1 contrast with the backgrounds they appear on

#### Scenario: Touch targets
- **WHEN** the page's controls are checked (buttons, the "Search in" select, the theme toggle, source cards, the browse control)
- **THEN** each is at least 44px high
