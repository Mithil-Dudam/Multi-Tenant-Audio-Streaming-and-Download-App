import time
import uuid
import threading
from contextlib import asynccontextmanager
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from routes.audio import router as audio_router
from utils import delete_sessions
from schemas.audio import Session 

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.sessions = dict()
    app.state.lock = threading.RLock()
    thread = threading.Thread(target=delete_sessions, args=(app.state.sessions, app.state.lock), daemon=True)
    thread.start()
    yield
    del app.state.sessions

app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.include_router(audio_router)

@app.post("/sessions", response_model=Session, status_code=status.HTTP_201_CREATED)
async def create_session():
    session_id = str(uuid.uuid4())
    with app.state.lock:
        app.state.sessions[session_id] = dict()
        app.state.sessions[session_id]["created_at"] = time.time()
    return {"session_id": session_id}