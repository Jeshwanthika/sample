"""Change 11: add-web-ui - offline checks for specs/http-api (page serving, not_found, error format)
and the parts of specs/web-ui that can be checked without a browser. The rest of the web-ui
scenarios are checked by hand from the checklist in the change's tasks.md."""
import re
import shutil

import pytest
from fastapi.testclient import TestClient

from notes_rag.api import STATIC_DIR, create_app

Q1 = "Where does the oxygen released in photosynthesis come from?"


@pytest.fixture
def client(rag, tmp_path):
    return TestClient(create_app(rag, upload_dir=tmp_path / "uploads"), raise_server_exceptions=False)


def assert_json_error(resp, status):
    assert resp.status_code == status
    assert resp.headers["content-type"].startswith("application/json")
    body = resp.json()
    assert set(body) == {"error"} and body["error"]


# ---------------------------------------------------------------- http-api: serve the web page
def test_page_at_the_root(client):
    resp = client.get("/")
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/html")
    for marker in ('id="messages"', 'id="dropzone"', "/static/theme.js", "/static/render.js", "/static/app.js"):
        assert marker in resp.text, marker


def test_static_files(client):
    css = client.get("/static/style.css")
    assert css.status_code == 200 and css.headers["content-type"].startswith("text/css")
    for name in ("theme.js", "render.js", "app.js"):
        js = client.get(f"/static/{name}")
        assert js.status_code == 200 and "javascript" in js.headers["content-type"]


def test_changed_assets_get_a_new_url(client, tmp_path, monkeypatch):
    """After a deploy, a cached old style.css must not be used with the new page."""
    shutil.copytree(STATIC_DIR, tmp_path / "static")
    monkeypatch.setattr("notes_rag.api.STATIC_DIR", tmp_path / "static")

    def urls():
        resp = client.get("/")
        assert resp.headers["cache-control"] == "no-cache"
        return re.findall(r'"(/static/[^"]+)"', resp.text)

    before = urls()
    assert before and all(re.search(r"\?v=[0-9a-f]{8}$", u) for u in before)
    assert all(client.get(u).status_code == 200 for u in before)
    (tmp_path / "static" / "style.css").write_text("body {}", encoding="utf-8")
    assert [u.split("?")[0] for u in before if u not in urls()] == ["/static/style.css"]


def test_missing_static_file(client):
    assert_json_error(client.get("/static/missing.js"), 404)


# ---------------------------------------------------------------- http-api: JSON errors
def test_unknown_route(client):
    assert_json_error(client.get("/api/nope"), 404)


def test_wrong_method(client):
    assert_json_error(client.get("/api/chat"), 405)


# ---------------------------------------------------------------- http-api: not_found flag
def test_first_question_not_found_is_false(client):
    body = client.post("/api/chat", json={"session_id": "s1", "question": Q1}).json()
    assert body["not_found"] is False and body["answer"]


def test_not_found_answer_is_flagged(client, rag):
    rag.retriever.min_score = 1.1  # nothing can score this high -> no passages retrieved
    body = client.post("/api/chat", json={"session_id": "s1", "question": "What is the capital of France?"}).json()
    assert body["answer"] == "I couldn't find this in your notes."
    assert body["not_found"] is True and body["hits"] == []


# ---------------------------------------------------------------- web-ui: checkable without a browser
def test_no_external_assets():
    html = (STATIC_DIR / "index.html").read_text(encoding="utf-8")
    refs = re.findall(r'\b(?:src|href)\s*=\s*"([^"]*)"', html)
    assert refs, "expected the page to reference its CSS and JS"
    assert all(r.startswith(("/static/", "data:", "#")) for r in refs), refs  # data: = inline, # = same page: no request
    assert "http://" not in html and "https://" not in html and '"//' not in html


def all_js():
    """Every script the page loads."""
    files = sorted(STATIC_DIR.glob("*.js"))
    assert files
    return {f.name: f.read_text(encoding="utf-8") for f in files}


def test_only_the_api_is_called():
    scripts = all_js()
    js = scripts.pop("app.js")
    for name, other in scripts.items():  # helper scripts make no requests at all
        assert not re.search(r"\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon)\b", other), name
    api_block = re.search(r"const API = \{(.*?)\};", js, re.S).group(1)
    endpoints = dict(re.findall(r'(\w+):\s*"([^"]+)"', api_block))
    assert endpoints and all(url.startswith("/api/") for url in endpoints.values()), endpoints
    # fetch() is only called inside the api() helper, with its `url` parameter...
    assert re.findall(r"\bfetch\(\s*([^,)]+)", js) == ["url"]
    # ...and api()/postJSON()/xhr.open() are only ever given a value from the API object
    for arg in re.findall(r"\b(?:api|postJSON)\(\s*([^,)]+)", js):
        assert arg in ("url",) or re.fullmatch(r"API\.(\w+)", arg) and arg[4:] in endpoints, arg
    for arg in re.findall(r"\.open\(\s*\"\w+\",\s*([^,)]+)", js):
        assert re.fullmatch(r"API\.(\w+)", arg) and arg[4:] in endpoints, arg
    # no other URL-looking string literals
    for literal in re.findall(r"[\"'`](/[^\"'`\s]*)[\"'`]", js):
        assert literal.startswith("/api/"), literal


def test_page_never_uses_alerts_or_inner_html():
    for name, js in all_js().items():
        assert not re.search(r"\b(alert|confirm|prompt)\(", js), name
        for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            assert sink not in js, (name, sink)
