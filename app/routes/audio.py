import os
import json
import zipfile
from urllib.parse import urlparse, parse_qs
from fastapi import APIRouter, status, HTTPException, Depends
from fastapi.responses import FileResponse
from fastapi import BackgroundTasks
from schemas.audio import URLsRequest
from services.audio import download_youtube_audio, cleanup
from utils import get_sessions

router = APIRouter(prefix="/audio", tags=["audio"])

@router.post("/download", status_code=status.HTTP_200_OK)
async def download_audio(user: URLsRequest, background_tasks: BackgroundTasks, sessions=Depends(get_sessions)):
    if user.session_id not in sessions:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid session ID")
    FOLDER_PATH = f"users/{user.session_id}/audio"
    os.makedirs(FOLDER_PATH, exist_ok=True)
    successful_urls = []
    failed_urls = []
    for url in user.urls:
        video_id = parse_qs(urlparse(url).query).get("v")
        if not video_id:
            failed_urls.append(url)
            continue
        video_id = video_id[0]
        reconstructed_url = f"https://www.youtube.com/watch?v={video_id}"
        output_file = f"{FOLDER_PATH}/{video_id}.mp3"
        try:
            download_youtube_audio(reconstructed_url, output_file)
            successful_urls.append(url)
        except Exception as e:
            print(e)
            failed_urls.append(url)
    download_status = {
        "successful": successful_urls,
        "failed": failed_urls
    }
    status_path = os.path.join(FOLDER_PATH, "status.json")
    with open(status_path, "w") as f:
        json.dump(download_status, f)
    zip_path = f"users/{user.session_id}/audio_downloads.zip"
    with zipfile.ZipFile(zip_path, 'w') as zipf:
        for root, _, files in os.walk(FOLDER_PATH):
            for filename in files:
                file_path = os.path.join(root, filename)
                zipf.write(file_path, os.path.relpath(file_path, FOLDER_PATH))
    background_tasks.add_task(cleanup, f"users/{user.session_id}")
    return FileResponse(zip_path, media_type="application/zip", filename=os.path.basename(zip_path))