import os
import asyncio
import json
import asyncpg
from app.utils import redis_client
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


async def main():
    print("🚀 Background Analytics Worker is initializing...")

    conn = await asyncpg.connect(DATABASE_URL)

    print("📥 Worker is listening for incoming Redis metrics queue items...")

    while True:
        try:
            _, raw_data = await redis_client.blpop("analytics_queue", timeout=30)
            event = json.loads(raw_data)
            await conn.execute(
                """
                INSERT INTO metrics (user_id, event_type, page_path, metadata)
                VALUES ($1, $2, $3, $4)
                """,
                event["user_id"],
                event["event_type"],
                event["page_path"],
                event["metadata"],
            )
            print(f"✅ Worker persistently saved event: {event['event_type']}")

        except Exception as e:
            print(f"❌ Worker Error: {e}")
            await asyncio.sleep(2)


if __name__ == "__main__":
    asyncio.run(main())
