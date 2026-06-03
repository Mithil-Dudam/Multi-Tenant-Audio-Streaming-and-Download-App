import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
import asyncpg
from dotenv import load_dotenv
from app.routes.users import router as users_router
from app.routes.analytics import router as analytics_router

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.db_pool = await asyncpg.create_pool(DATABASE_URL, min_size=5, max_size=20)
    async with app.state.db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id SERIAL PRIMARY KEY,
                email VARCHAR(255) UNIQUE NOT NULL,
                hashed_password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP                 
            );
        """)

        await conn.execute("""
            CREATE TABLE IF NOT EXISTS metrics (
                id SERIAL PRIMARY KEY,
                user_id INT NOT NULL,
                event_type VARCHAR(255) NOT NULL,
                page_path VARCHAR(255) NOT NULL,
                metadata TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

    yield

    await app.state.db_pool.close()


app = FastAPI(lifespan=lifespan)

app.include_router(users_router)
app.include_router(analytics_router)
