from pydantic import BaseModel
from typing import List


class AudioURL(BaseModel):
    urls: List[str]
