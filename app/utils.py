import os
import time
import shutil
from fastapi import Request, Depends

def get_sessions(request: Request):
    return request.app.state.sessions

def get_lock(request: Request):
    return request.app.state.lock

def delete_sessions(sessions=Depends(get_sessions), lock=Depends(get_lock)):
    while True:
        with lock:
            for session_id in list(sessions.keys()):
                if time.time() - sessions[session_id]["created_at"] > 3600:
                    if os.path.exists(f"users/{session_id}"):
                        shutil.rmtree(f"users/{session_id}")
                    del sessions[session_id]
        time.sleep(1800)