# Notes App (SPA + Python backend)

## What it does
- Frontend: single-page notes UI (index.html + script.js)
- Backend: FastAPI
- Storage: SQLite (`notes.db` in this folder)

## Run
1. Install dependencies
```bash
cd "notes app"
pip install -r requirements.txt
```

2. Start server
```bash
uvicorn app:app --reload --port 8000
```

3. Open in browser
- http://localhost:8000/static/index.html

## API
- `GET  /api/notes` -> `{ "notes": [...] }`
- `POST /api/notes` with JSON body: `{ "content": "..." }`

