from pydantic import BaseModel
from typing import Optional

class MessageResponse(BaseModel):
    message: str

class UserResponse(BaseModel):
    name: str
    age: int

class UserInfo(UserResponse):
    id: str 

class UserUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None
