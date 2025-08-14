from __future__ import annotations
from typing import List, Dict, Any
from rank_bm25 import BM25Okapi
import chromadb

class Retriever:
    def __init__(self, client: chromadb.PersistentClient):
        self.canon = client.get_or_create_collection("canon")
        self.style = client.get_or_create_collection("style")

    def retrieve_canon(self, query: str, script_id: str, k: int = 8):
        res = self.canon.query(query_texts=[query], n_results=k, where={"script_id": script_id})
        return list(zip(res.get("documents", [[]])[0], res.get("metadatas", [[]])[0]))

    def retrieve_style(self, character: str, script_id: str, k: int = 1):
        res = self.style.query(query_texts=[character], n_results=k, where={"script_id": script_id, "character": character})
        return list(zip(res.get("documents", [[]])[0], res.get("metadatas", [[]])[0]))