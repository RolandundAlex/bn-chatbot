\
import os
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from dotenv import load_dotenv
from retriever import FaissRetriever
from prompts import SYSTEM_PROMPT, ANSWER_STYLE
from langdetect import detect
import httpx

load_dotenv()
TOP_K = int(os.getenv("TOP_K", 5))
INDEX_PATH = os.getenv("VECTOR_DB_PATH", "./index/faiss.index")
DOCSTORE_PATH = os.getenv("DOCSTORE_PATH", "./index/docstore.json")
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "local")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

retriever = FaissRetriever(INDEX_PATH, DOCSTORE_PATH)
app = FastAPI(title="Business-Netzwerk Chatbot API")

# CORS (öffne bei Bedarf spezifischere Origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

class Query(BaseModel):
    user_id: str
    question: str
    filters: dict | None = None

async def call_local_llm(prompt: str) -> str:
    # Platzhalter: für lokale Modelle (Ollama/Mistral) anpassen
    return "[Demo] Lokales LLM nicht konfiguriert. Prompt-Länge: " + str(len(prompt))

async def call_openai(messages):
    headers = {"Authorization": f"Bearer {OPENAI_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": OPENAI_MODEL, "messages": messages, "temperature": 0.2}
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post("https://api.openai.com/v1/chat/completions", json=payload, headers=headers)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"]

@app.post("/query")
async def query(q: Query):
    try:
        lang = detect(q.question) or "de"
    except Exception:
        lang = "de"

    docs = retriever.search(q.question, top_k=TOP_K, filters=q.filters)
    # Build a context with explicit sources list for the model
    context = "\n\n".join([
        f"Quelle: {d.metadata.get('source')} | Titel: {d.metadata.get('title')} | Links: {d.metadata.get('sources')} \n{d.text}"
        for d in docs
    ])

    sys = SYSTEM_PROMPT + "\n" + ANSWER_STYLE
    user = f"Frage ({lang}): {q.question}\n\nKontext:\n{context}"

    messages = [
        {"role": "system", "content": sys},
        {"role": "user", "content": user},
    ]

    if LLM_PROVIDER == "openai" and OPENAI_API_KEY:
        answer = await call_openai(messages)
    else:
        answer = await call_local_llm(sys + "\n" + user)

    # Prepare sources for the UI (prefer JSON-KB 'sources' list; fallback to file path)
    ui_sources = []
    for d in docs:
        urls = d.metadata.get("sources") or []
        if isinstance(urls, list) and urls:
            for u in urls[:3]:
                ui_sources.append({"source": u, "title": d.metadata.get("title")})
        else:
            ui_sources.append({"source": d.metadata.get("source"), "title": d.metadata.get("title")})

    return {"answer": answer, "sources": ui_sources}

@app.post("/ingest/reindex")
async def reindex():
    os.system("python ingest.py")
    return {"status": "ok"}

@app.get("/healthz")
async def healthz():
    return {"ok": True}
