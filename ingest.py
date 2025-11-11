\
import os, json
from pathlib import Path
from dotenv import load_dotenv
import faiss
import numpy as np
from sentence_transformers import SentenceTransformer

load_dotenv()
DATA_DIR = Path("data")
INDEX_DIR = Path("index"); INDEX_DIR.mkdir(exist_ok=True)
INDEX_PATH = os.getenv("VECTOR_DB_PATH", str(INDEX_DIR/"faiss.index"))
DOCSTORE_PATH = os.getenv("DOCSTORE_PATH", str(INDEX_DIR/"docstore.json"))
CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", 700))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", 80))

model = SentenceTransformer("all-MiniLM-L6-v2")

SUPPORTED = {".txt",".md",".html",".csv",".pdf",".docx",".json"}

def read_file(p: Path) -> str:
    suf = p.suffix.lower()
    if suf in {".txt",".md",".html",".csv"}:
        return p.read_text(errors="ignore")
    if suf == ".pdf":
        try:
            import pypdf
            pdf = pypdf.PdfReader(str(p))
            return "\n".join(page.extract_text() or "" for page in pdf.pages)
        except Exception:
            return ""
    if suf == ".docx":
        from docx import Document
        doc = Document(str(p))
        return "\n".join(par.text for par in doc.paragraphs)
    return ""

def chunk_text(t: str, size: int, overlap: int):
    tokens = t.split()
    chunks = []
    i = 0
    while i < len(tokens):
        chunk = tokens[i:i+size]
        if not chunk:
            break
        chunks.append(" ".join(chunk))
        i += max(1, size - overlap)
    return chunks

def load_json_kb(p: Path):
    items = json.loads(p.read_text(encoding="utf-8"))
    docs = []
    for idx, it in enumerate(items):
        q = (it.get("question") or "").strip()
        a = (it.get("answer") or "").strip()
        if not (q and a):
            continue
        full_text = f"Frage: {q}\nAntwort: {a}"
        meta = {
            "source": f"json::{p.name}#{idx}",
            "title": q[:120],
            "chunk": 0,
            "category": it.get("category"),
            "subcategory": it.get("subcategory"),
            "tags": it.get("tags"),
            "sources": it.get("sources"),
            "_kb_json": str(p)
        }
        for j, ch in enumerate(chunk_text(full_text, CHUNK_SIZE, CHUNK_OVERLAP)):
            docs.append({"text": ch, "metadata": {**meta, "chunk": j}})
    return docs

def main():
    all_docs = []
    for p in DATA_DIR.rglob("*"):
        if not p.is_file():
            continue
        suf = p.suffix.lower()
        if suf not in SUPPORTED:
            continue
        if suf == ".json":
            try:
                all_docs.extend(load_json_kb(p))
            except Exception as e:
                print(f"WARN: JSON {p} konnte nicht geladen werden: {e}")
            continue
        text = read_file(p)
        if not text.strip():
            continue
        for j, ch in enumerate(chunk_text(text, CHUNK_SIZE, CHUNK_OVERLAP)):
            all_docs.append({
                "text": ch,
                "metadata": {
                    "source": str(p),
                    "title": p.stem,
                    "chunk": j
                }
            })

    if not all_docs:
        print("Keine Dokumente gefunden. Lege Dateien in den data/ Ordner.")
        return

    print(f"Embeddings für {len(all_docs)} Chunks …")
    embeddings = model.encode([d["text"] for d in all_docs], normalize_embeddings=True)
    dim = embeddings.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(embeddings.astype("float32"))
    INDEX_DIR.mkdir(exist_ok=True)
    faiss.write_index(index, INDEX_PATH)

    docstore = []
    for i, d in enumerate(all_docs):
        docstore.append({"id": str(i), "text": d["text"], "metadata": d["metadata"]})
    with open(DOCSTORE_PATH, "w", encoding="utf-8") as f:
        json.dump(docstore, f, ensure_ascii=False)

    print(f"Indexed {len(all_docs)} Chunks → {INDEX_PATH}")

if __name__ == "__main__":
    main()
