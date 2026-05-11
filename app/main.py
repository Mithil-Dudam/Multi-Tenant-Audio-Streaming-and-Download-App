from fastapi import FastAPI 
from contextlib import asynccontextmanager 
from routes.users import router as users_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db = dict()
    yield
    del app.state.db

app = FastAPI(lifespan=lifespan)

app.include_router(users_router)