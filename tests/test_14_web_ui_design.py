"""Change 14: update-web-ui-design - the parts of specs/web-ui that can be checked without a browser:
the pure helpers in static/render.js and static/theme.js (run under Node), contrast in both
themes (computed from static/style.css), and page structure. The rest is the by-hand checklist
in the change's tasks.md."""
import json
import re
import shutil
import subprocess

import pytest

from notes_rag.api import STATIC_DIR

NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="Node.js is not installed")


def node(module, expression):
    """Evaluates `expression` with the module bound to `m`, under Node, and returns it as Python data."""
    path = (STATIC_DIR / module).as_posix()
    script = f"const m = require({json.dumps(path)}); process.stdout.write(JSON.stringify({expression}));"
    out = subprocess.run([NODE, "-e", script], capture_output=True, text=True, encoding="utf-8", check=True)
    return json.loads(out.stdout)


# ---------------------------------------------------------------- Bold text in answers / citations
@needs_node
def test_bold_word_and_chip():
    pieces = node("render.js", 'm.parseAnswer("All of the oxygen comes from **water** [1].")')
    assert pieces == [
        {"type": "text", "value": "All of the oxygen comes from "},
        {"type": "bold", "value": "water"},
        {"type": "text", "value": " "},
        {"type": "cite", "value": 1},
        {"type": "text", "value": "."},
    ]


@needs_node
def test_markup_stays_text():
    for text in ("<b>hi</b> [2]", "an unclosed ** star", "a list [1, 2]", "<script>x()</script>"):
        pieces = node("render.js", f"m.parseAnswer({json.dumps(text)})")
        assert "".join(p["value"] if p["type"] == "text" else f"[{p['value']}]" for p in pieces) == text
        assert not any(p["type"] == "bold" for p in pieces)


@needs_node
def test_several_chips():
    pieces = node("render.js", 'm.parseAnswer("ATP [1][2] and NADPH [3]")')
    assert [p["value"] for p in pieces if p["type"] == "cite"] == [1, 2, 3]


# ---------------------------------------------------------------- Chat: the title
@needs_node
def test_title_short_question_unchanged():
    assert node("render.js", 'm.titleFrom("  Where does   oxygen come from? ")') == "Where does oxygen come from?"


@needs_node
def test_title_long_question_shortened():
    q = "Where does the oxygen released in photosynthesis come from and how does it reach the air?"
    title = node("render.js", f"m.titleFrom({json.dumps(q)})")
    assert title.endswith("…") and len(title) <= 61
    assert q.startswith(title[:-1])  # cut, not rewritten
    assert not title[:-1].endswith(" ")


# ---------------------------------------------------------------- Index card labels
@needs_node
def test_model_label():
    assert node("render.js", 'm.modelLabel("groq:openai/gpt-oss-120b")') == "gpt-oss-120b · Groq"
    assert node("render.js", 'm.modelLabel("extractive (offline)")') == "extractive (offline)"


@needs_node
def test_embedding_label():
    assert node("render.js", 'm.embedLabel("sentence-transformers/all-MiniLM-L6-v2")') == "all-MiniLM-L6-v2"
    assert node("render.js", 'm.embedLabel("hashing")') == "hashing"


@needs_node
def test_badges():
    names = ["biology_photosynthesis.pdf", "computer_networks.md", "todo.TXT", "README"]
    assert node("render.js", f"{json.dumps(names)}.map(m.badgeFor)") == ["PDF", "MD", "TXT", "FILE"]


# ---------------------------------------------------------------- Themes
@needs_node
def test_saved_choice_beats_the_system():
    assert node("theme.js", 'm.pickTheme("light", true)') == "light"
    assert node("theme.js", 'm.pickTheme("dark", false)') == "dark"


@needs_node
def test_no_saved_choice_defaults_to_light():
    assert node("theme.js", "m.pickTheme(null, true)") == "light"
    assert node("theme.js", "m.pickTheme(null, false)") == "light"
    assert node("theme.js", 'm.pickTheme("bogus", true)') == "light"


# ---------------------------------------------------------------- Readable and easy to tap: contrast
CSS = (STATIC_DIR / "style.css").read_text(encoding="utf-8")

# (text colour, background) pairs that actually occur on the page
PAIRS = [
    ("text", "bg"), ("text", "panel"), ("text", "notfound"), ("text", "highlight"), ("text", "soft"),
    ("muted", "bg"), ("muted", "panel"), ("muted", "notfound"), ("muted", "highlight"), ("muted", "soft"),
    ("accent-fg", "accent"),                                  # question bubbles, buttons
    ("accent-text", "panel"), ("accent-text", "bg"),           # links, avatar border, focus ring
    ("accent-text", "soft"), ("accent-text", "highlight"),     # chips, chip hover
    ("warn", "warn-bg"),
    ("error", "panel"), ("error", "bg"),
    ("ok", "bg"),                                              # "Ready" in the Index card
]


def theme_vars(selector_regex):
    body = re.search(selector_regex + r"\s*\{([^}]*)\}", CSS).group(1)
    return {k: v.strip() for k, v in re.findall(r"--([\w-]+)\s*:\s*([^;]+);", body)}


LIGHT = theme_vars(r"(?m)^:root")
DARK = theme_vars(r'\[data-theme="dark"\]')
NO_JS_DARK = theme_vars(r":root:not\(\[data-theme\]\)")


def luminance(hex_colour):
    h = hex_colour.lstrip("#")
    channels = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in channels]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("name,theme", [("light", LIGHT), ("dark", DARK)])
def test_contrast_in_both_themes(name, theme):
    low = [(fg, bg, round(contrast(theme[fg], theme[bg]), 2)) for fg, bg in PAIRS
           if contrast(theme[fg], theme[bg]) < 4.5]
    assert low == [], f"{name} theme pairs under 4.5:1: {low}"


def test_request_colours_used_for_light():
    assert {k: LIGHT[k] for k in ("bg", "panel", "text", "muted", "border", "accent")} == {
        "bg": "#F6F6F3", "panel": "#FFFFFF", "text": "#18181B",
        "muted": "#55555C", "border": "#E3E3DC", "accent": "#4338CA",
    }


def test_dark_without_javascript_matches_the_toggle():
    assert NO_JS_DARK == DARK


def test_fonts_named_without_downloads():
    assert re.search(r"--font-body:\s*Inter,", CSS) and re.search(r'--font-head:\s*"Space Grotesk",', CSS)
    assert "@font-face" not in CSS and "@import" not in CSS and "url(" not in CSS


# ---------------------------------------------------------------- Readable and easy to tap: 44px
def rules():
    """(selectors, body) for every rule, including those nested in @media blocks."""
    return [([s.strip() for s in sel.split(",")], body) for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", CSS)]


@pytest.mark.parametrize("selector", [".btn-primary", "select", ".icon-btn", ".send", ".dropzone", ".source-card", ".how > summary"])
def test_touch_targets(selector):
    assert re.search(r"--tap:\s*44px", CSS)
    assert any(selector in sels and re.search(r"min-height:\s*var\(--tap\)", body) for sels, body in rules()), selector


# ---------------------------------------------------------------- page structure
HTML = (STATIC_DIR / "index.html").read_text(encoding="utf-8")


def test_send_button_and_labels():
    assert re.search(r'<button[^>]*type="submit"[^>]*aria-label="Send"', HTML)
    assert re.search(r'<label[^>]*for="source"[^>]*>Search in</label>', HTML)
    assert re.search(r'<label[^>]*for="question"', HTML)
    assert re.search(r'<button[^>]*id="theme-toggle"[^>]*aria-label="[^"]+"', HTML)


def test_theme_script_runs_before_the_page_is_drawn():
    head = HTML.split("</head>")[0]
    theme_tag = re.search(r'<script src="/static/theme.js"([^>]*)>', head)
    assert theme_tag and "defer" not in theme_tag.group(1) and "async" not in theme_tag.group(1)
    for name in ("render.js", "app.js"):
        assert re.search(rf'<script src="/static/{name}" defer>', head), name
    assert head.index("render.js") < head.index("app.js")  # app.js uses window.Render


def test_mockup_regions_present():
    for marker in ('id="new-conversation"', 'id="dropzone"', 'id="doc-list"', 'id="index-state"',
                   'id="status"', 'id="conv-title"', 'id="source"', 'id="messages"', 'id="hint"'):
        assert marker in HTML, marker
