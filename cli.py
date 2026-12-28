"""Study Notes Assistant - command line.

    python cli.py ingest sample_notes/            # change 1-3: load, chunk, embed, save
    python cli.py inspect --chunks 5              # look at what got stored
    python cli.py search "what is photosynthesis" # change 4: retrieval only, no LLM - see the scores
    python cli.py ask "what is photosynthesis"    # change 5-6: full RAG answer with citations
    python cli.py ask "..." --show-prompt         # print the exact prompt sent to the LLM
    python cli.py search "layers" --source networks  # only search files whose name contains "networks"
    python cli.py eval                            # change 7: measure retrieval quality
    python cli.py chat                            # change 9: several questions in a row; follow-ups like
                                                  # "and why?" are rewritten first - type /reset to start over
    python cli.py serve [--port 8000]             # change 10: local HTTP API; try http://127.0.0.1:8000/docs
"""
import argparse
import json
import textwrap

from notes_rag import Conversation, StudyNotesRAG


def main():
    p = argparse.ArgumentParser(description="Study Notes Assistant (RAG from scratch)")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("ingest", help="load, chunk, embed and index files").add_argument("path")
    i = sub.add_parser("inspect", help="show index stats and sample chunks")
    i.add_argument("--chunks", type=int, default=3)
    s = sub.add_parser("search", help="retrieval only (no LLM)")
    s.add_argument("question")
    s.add_argument("--source", help="only use files whose name contains this text")
    a = sub.add_parser("ask", help="full RAG answer")
    a.add_argument("question")
    a.add_argument("--source", help="only use files whose name contains this text")
    a.add_argument("--show-prompt", action="store_true")
    a.add_argument("--show-context", action="store_true")
    e = sub.add_parser("eval", help="evaluate retrieval on a question set")
    e.add_argument("file", nargs="?", default="eval/questions.json")
    e.add_argument("--with-answers", action="store_true", help="also generate answers and check keywords")
    sub.add_parser("chat", help="several questions in a row, with follow-ups")
    sv = sub.add_parser("serve", help="local HTTP API for a web UI")
    sv.add_argument("--host", default="127.0.0.1", help="default 127.0.0.1 (this computer only)")
    sv.add_argument("--port", type=int, default=8000)
    args = p.parse_args()

    rag = StudyNotesRAG()

    if args.cmd == "ingest":
        print(json.dumps(rag.ingest(args.path), indent=2))

    elif args.cmd == "inspect":
        chunks = rag.store.chunks
        print(f"{len(chunks)} chunks · embedder: {rag.embedder.name} (dim {rag.embedder.dim}) · LLM: {rag.llm.name}")
        if chunks:
            lens = [len(c.text) for c in chunks]
            print(f"chunk length: min {min(lens)}, avg {sum(lens) // len(lens)}, max {max(lens)} characters")
            for c in chunks[: args.chunks]:
                print(f"\n--- {c.label} (chunk {c.index}, id {c.id}) ---\n{textwrap.fill(c.text, 100)}")

    elif args.cmd == "search":
        try:
            hits = rag.retrieve(args.question, args.source)
        except ValueError as err:
            raise SystemExit(f"error: {err}")
        if not hits:
            print(f"No chunk scored above min_score={rag.retriever.min_score}.")
        for h in hits:
            print(f"\n#{h.rank}  score={h.score:.3f}  {h.chunk.label}\n{textwrap.fill(h.chunk.text, 100)}")

    elif args.cmd == "ask":
        try:
            ans = rag.ask(args.question, args.source)
        except ValueError as err:
            raise SystemExit(f"error: {err}")
        show(ans, args.show_prompt, args.show_context)

    elif args.cmd == "eval":
        from notes_rag.evaluation import evaluate, load_cases

        report = evaluate(rag, load_cases(args.file), args.with_answers)
        print(f"{'rank':>5}  question")
        for r in report["results"]:
            rank = str(r.rank) if r.rank else "MISS"
            extra = f"  (keywords {r.keyword_recall:.0%})" if r.keyword_recall is not None else ""
            print(f"{rank:>5}  {r.case.question}{extra}")
        print("\n" + json.dumps(report["summary"], indent=2))

    elif args.cmd == "serve":
        serve(rag, args.host, args.port)

    else:
        chat(rag)


def serve(rag, host, port):
    """Web dependencies are imported here only, so the other commands work without them."""
    import uvicorn

    from notes_rag.api import create_app

    if host not in ("127.0.0.1", "localhost"):
        print(f"⚠ Binding to {host}: the API has no authentication - anyone who can reach this port can use it.")
    print(f"Study Notes API on http://{host}:{port} · interactive docs at http://{host}:{port}/docs")
    uvicorn.run(create_app(rag), host=host, port=port)


def chat(rag, read=input):
    """One Conversation for the whole session, so follow-ups can refer to earlier turns."""
    conv = Conversation(rag)
    print(f"Chat · LLM: {rag.llm.name} · /reset to start over · Ctrl+C to quit")
    while True:
        try:
            q = read("\nYou: ").strip()
        except (KeyboardInterrupt, EOFError):
            break
        if q == "/reset":
            conv.reset()
            print("New conversation.")
        elif q:
            turn = conv.ask(q)
            if turn.standalone != turn.question:
                print(f"(searched: {turn.standalone})")
            show(turn.answer, False, False)


def show(ans, show_prompt, show_context):
    if show_prompt and ans.user_prompt:
        print("=" * 30 + " SYSTEM PROMPT " + "=" * 30 + f"\n{ans.system_prompt}\n")
        print("=" * 30 + " USER PROMPT " + "=" * 32 + f"\n{ans.user_prompt}\n" + "=" * 75)
    if show_context:
        for h in ans.hits:
            print(f"[{h.rank}] score={h.score:.3f} {h.chunk.label}")
    print("\n" + ans.text)
    if ans.citations:
        print("\nSources:")
        for c in ans.citations:
            print(f"  {c}")
    if ans.invalid_refs:
        print(f"\n⚠ The model cited passages that don't exist: {ans.invalid_refs}")
    print(f"\n(retrieve {ans.timings['retrieve_s']}s · generate {ans.timings['generate_s']}s)")


if __name__ == "__main__":
    main()
