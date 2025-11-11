# BN Chatbot Starter (mit JSON‑KB und Web‑Widget)

## Schnellstart
```bash
cd bn-chatbot-starter
python -m venv .venv && source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python ingest.py
uvicorn app:app --host 0.0.0.0 --port 8000
```

Frontend: Binde `web/SimpleChatWidget.tsx` in eure React/Next.js App ein und rufe die API so auf:
```tsx
<SimpleChatWidget apiUrl="http://localhost:8000/query" />
```

Die Wissensdatenbank liegt in `data/kb.json` und wird von `ingest.py` automatisch verarbeitet.
