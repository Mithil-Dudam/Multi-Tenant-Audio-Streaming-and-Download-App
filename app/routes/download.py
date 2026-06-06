import os
import re
import zipfile
from pathlib import Path
from datetime import datetime, timezone
from urllib.parse import urlparse, parse_qs
from fastapi import APIRouter, status, BackgroundTasks, HTTPException
from fastapi.responses import FileResponse
from app.services.download_audio import download_youtube_audio
from app.services.music_queue import MusicQueue
from app.schemas.audio import AudioURL
from app.utils import cleanup_folder

router = APIRouter(prefix="/audio", tags=["Audio"])

users = dict()
SONGS_DIR = Path("songs")
VIDEO_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{6,64}$")


def validate_video_id(video_id: str):
    if not VIDEO_ID_PATTERN.fullmatch(video_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid video id",
        )


@router.post("/download", status_code=status.HTTP_200_OK)
async def donwload_audio(songs: AudioURL, session_id: str):
    os.makedirs("songs", exist_ok=True)
    successful_urls = []
    failed_urls = []
    if session_id not in users:
        users[session_id] = {
            "queue": MusicQueue(),
            "downloaded_songs": set(),
            "created_at": datetime.now(timezone.utc),
        }
    queue = users[session_id]["queue"]
    downloaded_songs = users[session_id]["downloaded_songs"]
    for url in songs.urls:
        video_id = parse_qs(urlparse(url).query).get("v")
        if not video_id:
            failed_urls.append(url)
            continue
        video_id = video_id[0]
        output_file = f"songs/{video_id}.mp3"
        if not os.path.exists(output_file):
            reconstructed_url = f"https://www.youtube.com/watch?v={video_id}"
            success = await download_youtube_audio(reconstructed_url, output_file)
            if success:
                successful_urls.append(url)
                queue.add_song(output_file)
                downloaded_songs.add(video_id)
            else:
                failed_urls.append(url)
        else:
            downloaded_songs.add(video_id)
            successful_urls.append(url)
            queue.add_song(output_file)
    return {
        "message": "Download process completed",
        "status": {
            "successful": successful_urls,
            "failed": failed_urls,
        },
    }


@router.get("/export", status_code=status.HTTP_200_OK)
async def export_songs(session_id: str, background_tasks: BackgroundTasks):
    if session_id not in users or not users[session_id]["downloaded_songs"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No songs found for this session",
        )
    downloaded_songs = users[session_id]["downloaded_songs"]
    user_dir = f"users/{session_id}"
    os.makedirs(user_dir, exist_ok=True)
    zip_path = f"{user_dir}/audio_downloads.zip"
    with zipfile.ZipFile(zip_path, "w") as zipf:
        for video_id in downloaded_songs:
            file_path = f"songs/{video_id}.mp3"
            if os.path.exists(file_path):
                zipf.write(file_path, arcname=f"{video_id}.mp3")
    background_tasks.add_task(cleanup_folder, user_dir)
    return FileResponse(zip_path, media_type="application/zip", filename="songs.zip")


@router.get("/stream/{video_id}", status_code=status.HTTP_200_OK)
async def stream_audio(video_id: str, session_id: str):
    validate_video_id(video_id)

    if session_id not in users or video_id not in users[session_id]["downloaded_songs"]:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Song not found for this session",
        )

    audio_path = SONGS_DIR / f"{video_id}.mp3"
    if not audio_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Audio file not found",
        )

    return FileResponse(
        audio_path,
        media_type="audio/mpeg",
        filename=f"{video_id}.mp3",
    )
