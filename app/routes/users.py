from fastapi import APIRouter, HTTPException, Depends, status, Query
from sqlalchemy.future import select
from schemas.base import MessageResponse
from schemas.users import UserResponse, UserUpdate, UserCreate, AllUsersResponse
from database.db import get_db
from database.users import User

router = APIRouter(prefix="/users", tags=["Users"])

@router.get("/", response_model=AllUsersResponse, status_code=status.HTTP_200_OK)
async def get_users(offset: int = 0, limit: int = Query(10, ge=1, le=100), db = Depends(get_db)):
    query = select(User).offset(offset).limit(limit)
    result = await db.execute(query)
    users = result.scalars().all()
    return AllUsersResponse(users=users)

@router.get("/{user_id}", response_model=UserResponse, status_code=status.HTTP_200_OK)
async def get_user(user_id: int, db = Depends(get_db)):
    query = select(User).filter(User.id == user_id)
    result = await db.execute(query)
    user_exists = result.scalar_one_or_none()
    if not user_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    return user_exists

@router.post("/create", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_user(user: UserCreate, db = Depends(get_db)):
    query = select(User).filter(User.name == user.name)
    result = await db.execute(query)
    user_exists = result.scalar_one_or_none()
    if user_exists:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User already exists")
    db_user = User(name=user.name, age=user.age)
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return {"message": "User created successfully"}

@router.patch("/update/{user_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def update_user(user_id: int, user: UserUpdate, db = Depends(get_db)):
    query = select(User).filter(User.id == user_id)
    result = await db.execute(query)
    db_user = result.scalar_one_or_none()
    if not db_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    update_data = user.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_user, key, value)
    await db.commit()
    await db.refresh(db_user)
    return {"message": "User updated successfully"}

@router.delete("/delete/{user_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def delete_user(user_id: int, db = Depends(get_db)):
    query = select(User).filter(User.id == user_id)
    result = await db.execute(query)
    db_user = result.scalar_one_or_none()
    if not db_user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    await db.delete(db_user)
    await db.commit()
    return {"message": "User deleted successfully"}