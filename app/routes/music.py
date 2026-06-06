from fastapi import APIRouter, status, HTTPException
from app.routes.download import users

router = APIRouter(prefix="/music/queue", tags=["Music"])


@router.delete("/remove/{song_path:path}", status_code=status.HTTP_200_OK)
async def remove_song(song_path: str, session_id: str):
    if session_id not in users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found"
        )
    queue = users[session_id]["queue"]
    message = queue.remove_song(song_path)
    return {"message": message}


@router.post("/next", status_code=status.HTTP_200_OK)
async def play_next(session_id: str):
    if session_id not in users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found"
        )
    queue = users[session_id]["queue"]
    song = queue.play_next()
    if song == "Queue is empty":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=song)
    return {"current_song": song}


@router.post("/prev", status_code=status.HTTP_200_OK)
async def play_prev(session_id: str):
    if session_id not in users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found"
        )
    queue = users[session_id]["queue"]
    song = queue.play_prev()
    if song == "Queue is empty":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=song)
    return {"current_song": song}


@router.post("/play", status_code=status.HTTP_200_OK)
async def play_song(session_id: str, song_path: str):
    if session_id not in users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found"
        )
    queue = users[session_id]["queue"]
    song = queue.play_song(song_path)
    if song == "Queue is empty":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=song)
    elif song == "Song not in queue":
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=song)
    return {"current_song": song}


@router.get("/", status_code=status.HTTP_200_OK)
async def view_queue(session_id: str):
    if session_id not in users:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Queue not found"
        )
    queue = users[session_id]["queue"]
    return queue.view_queue()
