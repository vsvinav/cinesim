from __future__ import annotations
import argparse
from pathlib import Path
from script_parser import ScriptParser
from indexer import Indexer

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--script_path", required=True, help="Plain-text screenplay path")
    ap.add_argument("--script_id", required=True)
    ap.add_argument("--title", required=True)
    ap.add_argument("--out_dir", default="data/parsed")
    args = ap.parse_args()

    text = Path(args.script_path).read_text(encoding="utf-8")
    parser = ScriptParser(args.script_id, args.title)
    doc = parser.parse_text(text)
    jsonl = parser.save_jsonl(doc, args.out_dir)
    styles = parser.extract_styles(doc)

    indexer = Indexer()
    indexer.index_canon_jsonl(jsonl)
    indexer.index_style(args.script_id, styles)

    print(f"Ingested: {args.title} ({args.script_id})")