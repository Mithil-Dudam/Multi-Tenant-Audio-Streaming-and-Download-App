import json
import asyncpg
from fastapi import APIRouter, status, Depends
from app.schemas.analytics import AnalyticsPayload
from app.utils import get_current_user, get_db, rate_limiter
from app.utils import redis_client

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.post("/track", status_code=status.HTTP_202_ACCEPTED)
async def track_event(
    payload: AnalyticsPayload,
    user: dict = Depends(get_current_user),
    _=Depends(rate_limiter),
):
    user_id = user["user_id"]
    event_data = {
        "user_id": user_id,
        "event_type": payload.event_type,
        "page_path": payload.page_path,
        "metadata": payload.metadata,
    }
    await redis_client.rpush("analytics_queue", json.dumps(event_data))
    return {"status": "queued", "message": "Telemetry event ingested successfully"}


@router.get("/summary", status_code=status.HTTP_200_OK)
async def get_analytics_summary(
    user: dict = Depends(get_current_user), conn: asyncpg.Connection = Depends(get_db)
):
    user_id = user["user_id"]
    rows = await conn.fetch(
        """
        SELECT event_type, COUNT(*) AS count
        FROM metrics
        WHERE user_id = $1
        GROUP BY event_type
        """,
        user_id,
    )
    return {row["event_type"]: row["count"] for row in rows}
