import os
import jwt
import redis.asyncio as aioredis
from fastapi import Request, Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv()

JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM")

security = HTTPBearer()
redis_client = aioredis.from_url("redis://cache_db:6379", decode_responses=True)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def get_db(request: Request):
    async with request.app.state.db_pool.acquire() as conn:
        yield conn


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
):
    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Token has expired"
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )


async def rate_limiter(request: Request):
    client_ip = request.client.host
    redis_key = f"rate:{client_ip}"
    current_requests = await redis_client.incr(redis_key)
    if current_requests == 1:
        await redis_client.expire(redis_key, 60)
    elif current_requests > 5:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded"
        )
