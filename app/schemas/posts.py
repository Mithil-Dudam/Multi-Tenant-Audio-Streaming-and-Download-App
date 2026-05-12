from pydantic import BaseModel, ConfigDict
from typing import List, Optional

class PostCreate(BaseModel):
    content: str 
    platform: str

class PostResponse(PostCreate):
    model_config = ConfigDict(from_attributes=True)
    user_id: int

class PostUpdate(BaseModel):
    content: Optional[str] = None
    platform: Optional[str] = None

class AllUserPosts(PostCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

class AllUserPostsResponse(BaseModel):
    posts: List[AllUserPosts]