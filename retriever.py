import os, json
import numpy as np
from dataclasses import dataclass
from typing import List, Dict, Any
from sentence_transformers import SentenceTransformer
import faiss

@dataclass
class DocChunk:
    id: str
    text: str
    metadata: Dict[str, Any]

class FaissRetriever:
    def __init__(self, index_path: str, docstore_path: str):
        self.index_path = index_path
        self.docstore_path = docstore_path
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.index = None
        self.docstore: Dict[str, DocChunk] = {}
        self._load()

    def _load(self):
        self.index = faiss.read_index(self.index_path)
        self.docstore = {d["id"]: DocChunk(**d) for d in json.load(open(self.docstore_path, encoding="utf-8"))}

    def embed(self, texts: List[str]):
        return self.model.encode(texts, normalize_embeddings=True)

    def search(self, query: str, top_k: int = 5, filters: Dict[str, Any] | None = None):
        qv = self.embed([query]).astype("float32")
        D, I = self.index.search(qv, top_k)
        results = []
        for idx in I[0]:
            if idx == -1: 
                continue
            doc = self.docstore[str(idx)]
            if filters:
                ok = all(doc.metadata.get(k) == v for k, v in filters.items())
                if not ok:
                    continue
            results.append(doc)
        return results
