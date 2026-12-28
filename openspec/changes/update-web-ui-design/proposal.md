# Proposal: update-web-ui-design

## Why

The web page from `add-web-ui` works, but it looks like a debugging tool. Sources are a plain list, retrieval scores are bare numbers, and the controls are spread across three sidebar panels. This change restyles it to the attached mockup, so the evidence behind each answer is easier to read. It also adds a light/dark switch. Behaviour and API calls stay the same.

**RAG concept: making grounding visible.** A RAG answer is only as trustworthy as the passages behind it. A student should be able to see, at a glance, which passages were used and how strongly each one matched. That is what lets them catch a weak retrieval or a made-up claim. The design turns that evidence into the main visual element:
- numbered chips in the text;
- source cards with the file, page and snippet;
- a score bar for every retrieved passage.

## What Changes

- **Theme:** colours become CSS custom properties, with light values from the request (#F6F6F3 background, #FFFFFF panels, #18181B text, #55555C muted, #E3E3DC borders, #4338CA accent) and matching dark values. Body text uses Inter and headings Space Grotesk, only where those fonts are installed, with system fonts as the fallback. A light/dark toggle remembers the choice in `localStorage` and otherwise follows the operating system.
- **Sidebar**, top to bottom:
  - the brand with its subtitle;
  - a primary "New conversation" button;
  - a "Library" section with a compact drop zone and "browse" link, then the document list with a type badge (PDF/MD/TXT) and chunk count;
  - an "Index" card at the bottom showing Ready or Empty, and the chunks, embedding model, LLM, chunking and retrieval settings.
- **Header:** the conversation title and subtitle, the "Search in" source filter (moved from the sidebar), and the theme toggle.
- **Messages:**
  - user questions appear as accent bubbles on the right;
  - answers appear next to an "S" avatar, with **bold** rendered and citations shown as numbered chips;
  - source cards (file · page or section, snippet) under each answer;
  - a "Searched: …" line when the question was rewritten;
  - a "How this answer was made" panel with rank, file · location, score bar and score for each passage, plus the timings. It's open for the latest answer only.
- **Composer:** a rounded multi-line input, a round Send button with an arrow icon (`aria-label="Send"`), and a hint line that names the current search scope.
- **Accessibility:**
  - real buttons and labels;
  - 44px touch targets for every control except the citation chips inside the text;
  - at least 4.5:1 text contrast in both themes;
  - visible focus rings;
  - at 375px wide, the sidebar stacks above the chat.
- **Unchanged:** every `/api` call, uploads with progress, the neutral not-found style, the invalid-citation warning, inline errors, one session per tab, and "New conversation" resetting the server session. No API or Python changes.

## Capabilities

### New Capabilities
- None.

### Modified Capabilities
- `web-ui`: the source filter moves to the header and the status box becomes the Index card; citations become chips and source cards; the rewrite line reads "Searched: …"; the "How this answer was made" panel is open for the latest answer; a conversation title and a theme toggle are added. New requirements: "Bold text in answers" and "Readable and easy to tap" (contrast and touch targets).

## Impact

- **Code:** `static/index.html`, `static/style.css`, `static/app.js`, plus two small new scripts: `static/theme.js` (applies the theme before the page is drawn) and `static/render.js` (pure helpers for answer text, titles and labels, testable without a browser).
- **Tests:**
  - `tests/test_11_web_ui.py` gets updated page markers;
  - a new `tests/test_14_web_ui_design.py` checks contrast from the CSS, plus the theme choice and answer parsing under Node (skipped if Node isn't installed);
  - a by-hand checklist covers both themes and 375px.
- **Dependencies:** none, and no font downloads.
- **Docs:** the README's Web UI section and change table.
