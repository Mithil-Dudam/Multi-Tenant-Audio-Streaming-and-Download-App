from pydantic import BaseModel, ConfigDict
from typing import Optional

class UserCreate(BaseModel):
    name: str 
    age: int

class UserSignUp(UserCreate):
    password: str

class UserResponse(UserCreate):
    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    name: Optional[str] = None
    age: Optional[int] = None

class AllUsers(UserResponse):
    id: int

class AllUsersResponse(BaseModel):
    users: list[AllUsers]

class LoginResponse(BaseModel):
    message: str
    access_token: str
    token_type: str