import uuid
import asyncio
from fastapi import FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.routes.music import router as music_router
from app.routes.download import router as download_router, users
from app.utils import cleanup_sessions


@asynccontextmanager
async def lifespan(app: FastAPI):
    cleanup = asyncio.create_task(cleanup_sessions(users))
    yield
    cleanup.cancel()


app = FastAPI(lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(music_router)
app.include_router(download_router)


@app.get("/session", status_code=status.HTTP_200_OK)
async def create_session():
    return {"session_id": str(uuid.uuid4())}
