import os
import shutil
import asyncio
from datetime import datetime, timezone, timedelta
from mutagen.easyid3 import EasyID3


def get_metadata(song):
    try:
        audio = EasyID3(song)
        title = audio.get("title", ["Unknown Title"])[0]
        artist = audio.get("artist", ["Unknown Artist"])[0]
        album = audio.get("album", ["Unknown Album"])[0]
        return (title, artist, album)
    except Exception as e:
        print(f"Error reading metadata: {e}")
        return ("Unknown Title", "Unknown Artist", "Unknown Album")


def cleanup_folder(user_dir):
    if os.path.exists(user_dir):
        shutil.rmtree(user_dir)


async def cleanup_sessions(users):
    while True:
        await asyncio.sleep(3600)
        now = datetime.now(timezone.utc)
        expiration_time = timedelta(hours=24)
        expired_sessions = [
            session_id
            for session_id, data in users.items()
            if now - data["created_at"] > expiration_time
        ]
        for session_id in expired_sessions:
            del users[session_id]
