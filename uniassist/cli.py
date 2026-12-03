"""Command line interface:  python -m uniassist <ingest|ask|chat|serve>"""
from __future__ import annotations

import argparse

from .bot import load_bot
from .config import Config
from .index import build_index


def _common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--index-dir", help="where the index lives (default: ./index)")
    p.add_argument("--llm", choices=["none", "ollama"], help="none = extractive answers, no LLM")
    p.add_argument("--model", dest="ollama_model", help="Ollama model tag, e.g. qwen2.5:0.5b")
    p.add_argument("--top-k", type=int, dest="top_k")


def _cfg(args: argparse.Namespace) -> Config:
    return Config.from_env(
        corpus_path=getattr(args, "corpus", None),
        index_dir=args.index_dir,
        llm=args.llm,
        ollama_model=args.ollama_model,
        top_k=args.top_k,
    )


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(prog="uniassist", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("ingest", help="clean + chunk the corpus and build the index")
    p.add_argument("--corpus", help="path to corpus .txt (default: data/corpus.txt)")
    p.add_argument("--embeddings", action="store_true", help="also build dense embeddings (needs sentence-transformers)")
    p.add_argument("--max-chars", type=int, dest="max_chars")
    _common(p)

    p = sub.add_parser("ask", help="ask a single question")
    p.add_argument("question")
    p.add_argument("--sources", action="store_true", help="print the retrieved chunks")
    _common(p)

    p = sub.add_parser("chat", help="interactive terminal chat")
    _common(p)

    p = sub.add_parser("serve", help="start the local web UI")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=7860)
    _common(p)

    args = parser.parse_args(argv)
    cfg = _cfg(args)
    if getattr(args, "max_chars", None):
        cfg.max_chars = args.max_chars

    if args.cmd == "ingest":
        build_index(cfg, use_embeddings=args.embeddings)
    elif args.cmd == "ask":
        ans = load_bot(cfg).ask(args.question)
        print(f"[{ans.route}] {ans.text}")
        if args.sources:
            for i, s in enumerate(ans.sources, 1):
                print(f"\n--- source {i} ---\n{s}")
    elif args.cmd == "chat":
        bot = load_bot(cfg)
        print("UniAssist chat. Type 'exit' to quit.")
        while True:
            try:
                q = input("\nyou> ").strip()
            except (EOFError, KeyboardInterrupt):
                break
            if q.lower() in {"exit", "quit", "q"}:
                break
            if q:
                ans = bot.ask(q)
                print(f"bot [{ans.route}]> {ans.text}")
    elif args.cmd == "serve":
        from .server import create_app

        app = create_app(load_bot(cfg))
        print(f"Open http://{args.host}:{args.port}")
        app.run(host=args.host, port=args.port, threaded=True)


if __name__ == "__main__":
    main()
