"""brain CLI:  fetch | rank | index | add <ref> | serve | review | ingest <file>"""
from __future__ import annotations

import argparse
import sys

from brain import db, notes, pipeline, rank, tutor


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(prog="brain", description="Personal research brain ($0, copy-paste LLM).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch", help="fetch arXiv/HF/OpenAlex/inbox, enrich, rank")
    sub.add_parser("rank", help="re-rank un-triaged papers")
    sub.add_parser("index", help="rebuild DB links/concepts/search from Markdown files")
    a = sub.add_parser("add", help="add a paper: arXiv id/URL, DOI, or local .pdf")
    a.add_argument("ref")
    s = sub.add_parser("serve", help="run the web UI")
    s.add_argument("--port", type=int, default=8000)
    sub.add_parser("today", help="print today's must-know list")
    sub.add_parser("review", help="print review questions due today")
    i = sub.add_parser("ingest", help="ingest a pasted LLM answer saved to a file")
    i.add_argument("file")
    args = ap.parse_args(argv)
    con = db.connect()

    if args.cmd == "fetch":
        pipeline.fetch_all(con)
        _print_today(con)
    elif args.cmd == "rank":
        notes.index_all(con)
        print(f"ranked {rank.rank(con)}")
    elif args.cmd == "index":
        print(notes.index_all(con))
    elif args.cmd == "add":
        pid = pipeline.add(con, args.ref)
        notes.index_all(con)
        rank.rank(con)
        print(f"added {pid}")
    elif args.cmd == "today":
        _print_today(con)
    elif args.cmd == "review":
        for _, r in tutor.due_today():
            print(f"[{r['concept']}] {r['question']}")
    elif args.cmd == "ingest":
        from brain.ingest_answer import IngestError, ingest
        try:
            print(ingest(con, open(args.file).read()))
        except IngestError as e:
            print("Could not ingest:\n- " + "\n- ".join(e.problems), file=sys.stderr)
            sys.exit(1)
    elif args.cmd == "serve":
        import uvicorn
        from brain.config import ROOT
        base = f"http://127.0.0.1:{args.port}"
        print(f"\n  React UI   {base}/app  (or {base}/)")
        if not (ROOT / "frontend" / "dist" / "index.html").exists():
            print("\n  (React UI not built yet: run `cd frontend && npm install && npm run build`)")
        print()
        uvicorn.run("brain.web.app:app", host="127.0.0.1", port=args.port, log_level="warning")


def _print_today(con) -> None:
    rows = con.execute("SELECT * FROM papers WHERE status='new' ORDER BY score DESC LIMIT 5").fetchall()
    print("\nMUST KNOW TODAY")
    for i, p in enumerate(rows, 1):
        print(f"{i}. [{p['score']:.2f}] {p['title']}\n   {p['url']}\n   why: {p['reasons']}")
