from fastapi import APIRouter, HTTPException, Depends, status
from schemas.users import MessageResponse, UserInfo, UserResponse, UserUpdate
from utils import get_db

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", status_code=status.HTTP_200_OK)
async def get_users(db = Depends(get_db)):
    return db

@router.get("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_user(user_id: str, db = Depends(get_db)):
    if user_id not in db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return db[user_id]

@router.post("/create", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserInfo, db = Depends(get_db)):
    if user.id in db:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists")
    db[user.id] = {"name": user.name, "age":user.age}
    return {"message": "User created successfully"}

@router.patch("/update/{user_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def update_user(user_id: str, user: UserUpdate, db = Depends(get_db)):
    if user_id not in db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    if user.name is not None:
        db[user_id]["name"] = user.name
    if user.age is not None:
        db[user_id]["age"] = user.age 
    return {"message": "User updated successfully"}

@router.delete("/delete/{user_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def delete_user(user_id: str, db = Depends(get_db)):
    if user_id not in db:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    del db[user_id]
    return {"message": "User deleted successfully"}
