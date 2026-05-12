from pydantic import BaseModel, ConfigDict
from typing import Optional

class UserCreate(BaseModel):
    name: str 
    age: int
class UserResponse(UserCreate):
    model_config = ConfigDict(from_attributes=True)
class UserUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None

class AllUsers(UserResponse):
    id: int

class AllUsersResponse(BaseModel):
    users: list[AllUsers]