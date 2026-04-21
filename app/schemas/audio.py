from pydantic import BaseModel
from typing import List

class Session(BaseModel):
    session_id: str

class URLsRequest(Session):
    urls: List[str]
