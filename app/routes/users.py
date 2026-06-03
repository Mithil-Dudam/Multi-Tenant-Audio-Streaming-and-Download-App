import os
import jwt
import asyncpg
from dotenv import load_dotenv
from fastapi import APIRouter, status, HTTPException, Depends
from datetime import datetime, timedelta, timezone
from app.schemas.users import UserRegister
from app.utils import get_db, get_current_user, rate_limiter
from app.utils import redis_client, pwd_context

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM")

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/", status_code=status.HTTP_200_OK)
async def root():
    count = await redis_client.incr("hits")
    return {"message": "Hello World", "hits": count}


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(user: UserRegister, conn: asyncpg.Connection = Depends(get_db)):
    existing_user = await conn.fetchrow(
        "SELECT id FROM users WHERE email = $1", user.email
    )
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    hashed_password = pwd_context.hash(user.password)
    await conn.execute(
        "INSERT INTO users (email, hashed_password) VALUES ($1, $2)",
        user.email,
        hashed_password,
    )
    return {"status": "success", "message": "User registered successfully"}


@router.post("/login", status_code=status.HTTP_200_OK)
async def login(user: UserRegister, conn: asyncpg.Connection = Depends(get_db)):
    db_user = await conn.fetchrow(
        "SELECT id, hashed_password FROM users WHERE email = $1", user.email
    )
    if not db_user or not pwd_context.verify(user.password, db_user["hashed_password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid login credentials"
        )
    expire = datetime.now(timezone.utc) + timedelta(minutes=30)
    token_payload = {"user_id": db_user["id"], "email": user.email, "exp": expire}
    access_token = jwt.encode(token_payload, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)

    return {"access_token": access_token, "token_type": "bearer", "expires_in": 1800}


@router.get("/me", status_code=status.HTTP_200_OK)
async def get_my_profile(
    user: dict = Depends(get_current_user), _=Depends(rate_limiter)
):
    return {
        "message": "Access granted to protected route",
        "authenticated_user_id": user["user_id"],
        "email": user["email"],
    }
