# Tasks: update-web-ui-design

## 1. Helpers and theme

- [x] 1.1 Add `static/render.js` with `parseAnswer`, `titleFrom`, `modelLabel`, `embedLabel` and `badgeFor` (design decision 4). It makes no requests and touches no DOM, and exports for Node when `module` exists. Verify with the Node tests in 1.3
- [x] 1.2 Add `static/theme.js` with `pickTheme(saved, systemDark)`. It applies `data-theme` on `<html>` before the page is drawn and survives `localStorage` errors (design decision 2). Verify with the Node tests in 1.3
- [x] 1.3 Add `tests/test_14_web_ui_design.py`:
  - Node tests, skipped without Node: `parseAnswer` (bold, chips, `<b>` stays text, unclosed `**`, `[1, 2]` stays text), `titleFrom` (short and long questions), `modelLabel` (Groq and offline names), `badgeFor`, `pickTheme` (saved light/dark beats the system, no saved value follows it).

  Verify `pytest -q tests/test_14_web_ui_design.py` passes

## 2. Page

- [x] 2.1 Rewrite `static/style.css` with the theme variables and the dark palette from design decision 3: the `prefers-color-scheme` fallback, `--tap: 44px`, the layout from decision 5, focus rings and the 720px one-column layout. Add a contrast test to `tests/test_14_web_ui_design.py` that parses both themes from the CSS and checks every text/background pair is at least 4.5:1; verify it passes
- [x] 2.2 Rewrite `static/index.html` to the mockup structure:
  - the sidebar: brand, New conversation, Library with the drop zone and "browse" file input, the document list, the "Number = chunks indexed" note, and the Index card;
  - the header: title, subtitle, a labelled "Search in" select, and the theme toggle;
  - the message list;
  - the composer: textarea, a Send button with `aria-label="Send"`, and the hint line;
  - inline error areas;
  - `theme.js` in `<head>`, then `render.js` and `app.js` deferred.

  Verify with the page-marker tests in 2.4
- [x] 2.3 Rewrite `static/app.js` with every existing behaviour kept: upload with progress and results, document list with badges, Index card (Ready/Empty, `modelLabel`), "Search in" and the hint, the title, chat, Send button, pending state, inline errors, reset, not-found style and invalid-citation warning. New: chips and source cards with highlight, the `Searched: "…"` line, the "How this answer was made" panel (open for the latest answer only, score bars, expandable passage text), the theme toggle and inline SVG icons. Verify with `node --check static/app.js` and the tests in 2.4
- [x] 2.4 Update `tests/test_11_web_ui.py` page markers and the static-file list (`theme.js`, `render.js`), and add page checks to `tests/test_14_web_ui_design.py`: the theme toggle, `aria-label="Send"`, the labelled "Search in" select, and `--tap: 44px` used on controls. Verify `pytest -q tests/test_11_web_ui.py tests/test_14_web_ui_design.py` passes

## 3. Check by hand

To try it: run `python cli.py serve` and open http://127.0.0.1:8000/.

- [ ] 3.1 Side by side with the mockup in light mode at 1280px: the sidebar order, header, bubbles, chips, source cards, the panel with score bars, the composer and the Index card all match. Differences are only those listed in design decision 1
- [x] 3.2 Theme: with nothing saved the page follows the OS; the toggle switches it; reload keeps the choice; both themes are readable, including the not-found reply, the warning and errors
- [x] 3.3 Ask the oxygen question, then "and why?": the title is the first question; the second answer shows `Searched: "…"`; its panel is open and the first one's has closed; clicking a chip highlights its source card; a passage row expands to its text
- [x] 3.4 Filter: choose `computer_networks.md` in "Search in"; the hint names it, and every passage in the next answer's panel is from that file
- [ ] 3.5 Upload: drop a `.md` file (progress, then the result, and the list and Index update), use "browse" with the keyboard, and check that a `.pptx` file shows an inline error. Then press New conversation: the messages and title reset
- [x] 3.6 Width 375px: the sidebar stacks above the chat, there's no horizontal scroll, and the controls are easy to tap
- [ ] 3.7 Keyboard only: theme toggle, browse, "Search in", input, Send, a chip, a panel, a passage row and New conversation can all be reached and used, each with a visible focus ring. The server stopped: sending shows an inline error and keeps the question

## 4. Docs and integration

- [x] 4.1 Update the README "Web UI" section for the new layout and theme toggle, and add row 14 to the change table; verify by reading it
- [x] 4.2 Run `pytest -q`: all tests pass, fully offline
- [x] 4.3 Run `openspec validate update-web-ui-design --strict`: it passes

## Workflow follow-up

- Archive once the by-hand checklist is done.
