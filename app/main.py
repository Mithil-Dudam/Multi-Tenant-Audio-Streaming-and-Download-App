from fastapi import FastAPI 
from contextlib import asynccontextmanager
from database.db import init_db
from routes.users import router as users_router
from routes.posts import router as posts_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield

app = FastAPI(lifespan=lifespan)

app.include_router(users_router)
app.include_router(posts_router)    