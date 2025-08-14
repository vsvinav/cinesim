from __future__ import annotations
import os
import chromadb
from chromadb.config import Settings

class Indexer:
    def __init__(self, persist_dir: str = None):
        persist_dir = persist_dir or os.getenv("CINESIM_DB_PATH", "./data/indexes")
        self.client = chromadb.PersistentClient(path=persist_dir, settings=Settings())
        self.canon = self.client.get_or_create_collection("canon")
        self.style = self.client.get_or_create_collection("style")

    def index_canon_jsonl(self, jsonl_path: str):
        import json, uuid
        docs, ids, metas = [], [], []
        with open(jsonl_path, "r", encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                ids.append(rec["line_id"])  # stable line id
                docs.append(rec["text"])
                metas.append({k: rec[k] for k in rec if k != "text"})
        if docs:
            self.canon.add(documents=docs, metadatas=metas, ids=ids)

    def index_style(self, script_id: str, styles: dict):
        docs, ids, metas = [], [], []
        for ch, st in styles.items():
            ids.append(f"{script_id}:{ch}")
            docs.append(" ".join([ng for ng,_ in st.get("top_ngrams", [])]))
            metas.append({"script_id": script_id, "character": ch, **{k:v for k,v in st.items() if k!="top_ngrams"}})
        if docs:
            self.style.add(documents=docs, metadatas=metas, ids=ids)