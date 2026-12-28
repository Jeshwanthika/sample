# Design: update-web-ui-design

## Context

The page is three files in `static/` from `add-web-ui`: `index.html`, `style.css` and `app.js`. They have no build step and no framework. All text goes in through `textContent`. Tests check that the page loads nothing from outside, calls only `/api/`, and never uses `innerHTML` or alerts. The design comes from the mockup attached to the request; see proposal.md, Why. An earlier restyle, `polish-web-ui`, was undone because of how it looked, so this change follows the mockup closely rather than inventing a style.

## Goals / Non-Goals

**Goals:**
- Match the mockup's layout, spacing and colours in light mode, with a dark theme that keeps the same structure.
- Keep every behaviour from the `web-ui` spec, and every test that guards it.

**Non-Goals:**
- No API changes. In particular there's no generated conversation title, which would need an extra LLM call.
- No Markdown beyond `**bold**`, no downloaded fonts and no icon library.

## Decisions

**1. Where the mockup and the written request differ.** The mockup decides the look; the written request decides behaviour it doesn't show.

| Topic | Mockup | Request | Chosen |
|---|---|---|---|
| Theme toggle | not shown | required | A 44px icon button in the header, right of "Search in" |
| Answer text | **water** in bold | "plain text" | Render `**bold**` only (requirement "Bold text in answers") |
| Sources | Cards with snippets on one answer, compact pills on the other | Cards with snippets | Cards with snippets on every answer |
| "How this answer was made" | Open on the older answer, closed on the latest | Open for the latest only | Open for the latest only; older ones close when a new answer arrives |
| Passage text in the panel | Not shown | Not mentioned | Each passage row expands to show its text, so the learning value stays. Closed rows look like the mockup |
| Title | "Photosynthesis questions" (a summary) | "conversation title" | The first question, cut at about 60 characters with "…"; "New conversation" before that |
| Fonts | Looks like Inter | Inter and Space Grotesk | Named in `font-family` with system fallbacks; nothing downloaded (your choice) |

*Rejected:* compact pills for older answers. They hide the snippet, which is the part that lets a student check the claim.

**2. Theme: CSS variables, a `data-theme` attribute and a tiny head script.**
- **Variables:** `style.css` defines the light colours on `:root` and the dark ones under `[data-theme="dark"]`. A `prefers-color-scheme: dark` block applies the dark values when no `data-theme` is set, so the page still follows the system with JavaScript off.
- **`static/theme.js`:** loaded in `<head>` without `defer`, so it runs before the page is drawn. It reads `localStorage["study-notes-theme"]` and sets `data-theme` on `<html>`, which avoids a flash of the wrong theme. If storage is unavailable, as in some private windows, it follows the system.
- **The choice itself:** a pure function, `pickTheme(saved, systemDark)`, so it can be tested under Node.
- **The toggle:** wired in `app.js`. It flips the attribute, saves the choice, and updates its `aria-label` ("Switch to dark theme" / "Switch to light theme") and `aria-pressed`.

*Rejected:*
- *An inline `<script>` in the HTML:* it works, but the tests treat scripts as files in `static/`, and one file is easier to read.
- *Setting the theme from `app.js`:* it's deferred, so the page would flash light before turning dark.

**3. Dark palette, checked for contrast before writing it.**

| Role | Light | Dark |
|---|---|---|
| Background | #F6F6F3 | #111113 |
| Panel | #FFFFFF | #1B1B1F |
| Text | #18181B | #EDEDEF |
| Muted | #55555C | #A1A1AA |
| Border | #E3E3DC | #2E2E34 |
| Accent fill (bubbles, buttons, white text) | #4338CA | #4F46E5 |
| Accent text (chips, links) | #4338CA | #A5B4FC |
| Chip / soft accent background | #EEF0FF | #272A4A |
| Highlighted source card | #E0E4FF | #2A2E5E |

The request's single accent can't serve both roles in dark mode: #4338CA text on a dark panel is unreadable, and a light accent under white text fails. So dark mode splits it into a fill colour and a text colour. The worst pair in either theme is 5.98:1 (error text on the light background). A test recomputes every pair from `style.css`.

**4. Answer rendering: one pure parser in `static/render.js`.** `parseAnswer(text)` returns a list of `{type: "text" | "bold" | "cite", value}` pieces. `[n]` becomes a cite piece, `**…**` on one line a bold piece, and everything else stays text, including unmatched `**` and any HTML. `app.js` turns the pieces into elements with `textContent`. The same file holds three more small helpers:
- `titleFrom(question)` shortens the first question for the header;
- `embedLabel(name)` drops the organisation prefix from the embedding model name (`all-MiniLM-L6-v2`), as in the mockup;
- `modelLabel(name)` turns `groq:openai/gpt-oss-120b` into `gpt-oss-120b · Groq` and leaves `extractive (offline)` as it is;
- `badgeFor(filename)` gives PDF, MD or TXT.

`render.js` makes no requests and touches no DOM, so `tests/test_14_web_ui_design.py` runs it under Node.

*Rejected:* bringing back the reverted `format.js`. It handled lists, headings and code, which is more than the mockup shows, and it was part of the look you turned down.

**5. Layout.**
- **Grid:** a 280px sidebar plus the chat. The sidebar is a flex column, and the Index card uses `margin-top: auto` to sit at the bottom.
- **Chat:** the header and composer stay in place while the message list scrolls between them.
- **Below 720px:** one column, with the sidebar stacked above the chat and the Index card after the library.
- **Touch targets:** buttons, the select, the theme toggle, the source cards and the "browse" control get `min-height: var(--tap)`, where `--tap` is 44px. Inline citation chips are exempt, as WCAG 2.5.8 allows for targets inside text. The source card each chip points to is a full-size target.

**6. Icons are inline SVG built in `app.js`**: the book in the logo, the upload arrow, the search glass and the send arrow. They use `document.createElementNS` with `aria-hidden="true"`, since the buttons carry their own labels. The SVG namespace string is the only `http` text in the scripts, and it isn't a request; the URL test only checks literals that start with `/`.

*Rejected:* an icon font or image files, which would add assets for four small shapes.

**7. Tests.**
- **Offline, in `tests/test_14_web_ui_design.py`:**
  - contrast of every text/background pair in both themes, parsed from `style.css`;
  - `pickTheme`, `parseAnswer`, `titleFrom`, `modelLabel` and `badgeFor` run under Node, and skipped if Node is missing;
  - the page has a theme toggle, `aria-label="Send"`, a labelled "Search in" select, and `--tap: 44px`.
- **`tests/test_11_web_ui.py`:** marker updates, with its existing guards now covering every script.
- **By hand:** a checklist for what needs a browser, covering both themes, 375px, keyboard, drag-and-drop and the visual match with the mockup.

## Risks / Trade-offs

- [The scenarios in this spec still need a browser, against the project rule that every scenario is checkable offline] → The structural parts (contrast, theme choice, parsing, labels) are tested offline; the rest is on the by-hand checklist, as with `add-web-ui`.
- [The fonts usually won't be installed, so the page won't match the mockup's typography exactly] → The system font stack (Segoe UI on Windows, SF on macOS) is close in shape. Self-hosting can be added later without changing this spec.
- [The title is the first question, not a summary like "Photosynthesis questions"] → It needs no extra LLM call. A generated title could be a later API change.
- [Another restyle could also be disliked] → The by-hand checklist starts with a side-by-side comparison with the mockup. The previous UI is easy to restore, since only `static/` changes.

## Migration Plan

This changes only `static/` and tests. To roll back, restore the three earlier files and delete `theme.js` and `render.js`. A saved `study-notes-theme` value in `localStorage` is harmless if the toggle goes away.
