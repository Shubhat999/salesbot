"""
main.py — SalesBot
Run: python main.py
UI:  http://localhost:8000
"""
import os, sys
from dotenv import load_dotenv
load_dotenv()  # load OPENAI_API_KEY from .env

sys.path.insert(0, os.path.dirname(__file__))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, FileResponse

from db.database import init_db, get_connection
from models.schemas import ChatRequest, ChatResponse, LeadStatus, LeadData
from agent.logic import run_agent, stream_agent, _sessions

app = FastAPI(title="SalesBot", version="2.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

BASE_DIR = os.path.dirname(__file__)

@app.on_event("startup")
def startup():
    init_db()   # auto-creates tables + seeds products on first run
    print("[App] SalesBot ready → http://localhost:8000")

@app.get("/", response_class=FileResponse)
def frontend():
    return FileResponse(os.path.join(BASE_DIR, "index.html"))

@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest):
    message    = (req.message or "").strip()
    session_id = (req.session_id or "default").strip() or "default"
    result = run_agent(message=message, session_id=session_id)
    return ChatResponse(
        reply=result["reply"],
        lead=LeadStatus(captured=result["lead"]["captured"], data=LeadData(**result["lead"]["data"])),
    )

@app.post("/chat/stream")
def chat_stream(req: ChatRequest):
    message    = (req.message or "").strip()
    session_id = (req.session_id or "default").strip() or "default"
    return StreamingResponse(
        stream_agent(message=message, session_id=session_id),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

@app.get("/health")
def health():
    return {"status": "ok", "model": "gpt-4o-mini"}

@app.get("/leads")
def list_leads():
    conn = get_connection()
    rows = conn.execute("SELECT id, name, email, requirement, created_at FROM leads ORDER BY id DESC").fetchall()
    conn.close()
    return {"total": len(rows), "leads": [dict(r) for r in rows]}

@app.delete("/session/{session_id}")
def reset_session(session_id: str):
    if session_id in _sessions:
        del _sessions[session_id]
        return {"message": f"Session '{session_id}' reset."}
    return {"message": f"Session '{session_id}' not found."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
