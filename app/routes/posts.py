from fastapi import APIRouter, status, HTTPException, Depends, Query
from sqlalchemy.future import select
from schemas.base import MessageResponse
from schemas.posts import PostResponse, AllUserPostsResponse, PostUpdate, PostCreate
from database.db import get_db
from database.posts import Post 
from database.users import User

router = APIRouter(prefix="/posts", tags=["Posts"])

@router.get("/user/{user_id}", response_model=AllUserPostsResponse, status_code=status.HTTP_200_OK)
async def get_user_posts(user_id: int, offset: int = 0, limit: int = Query(10, ge=1, le=100), db = Depends(get_db)):
    query = select(User).filter(User.id == user_id)
    result = await db.execute(query)
    user_exists = result.scalar_one_or_none()
    if not user_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    query = select(Post).filter(Post.user_id == user_id).offset(offset).limit(limit)
    result = await db.execute(query)
    posts = result.scalars().all()
    return AllUserPostsResponse(posts=posts)

@router.get("/post/{post_id}", response_model=PostResponse, status_code=status.HTTP_200_OK)
async def get_post(post_id: int, db = Depends(get_db)):
    query = select(Post).filter(Post.id == post_id)
    result = await db.execute(query)
    post_exists = result.scalar_one_or_none()
    if not post_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    return post_exists

@router.post("/user/{user_id}", response_model=MessageResponse, status_code=status.HTTP_201_CREATED)
async def create_post(user_id: int, post: PostCreate, db = Depends(get_db)):
    query = select(User).filter(User.id == user_id)
    result = await db.execute(query)
    user_exists = result.scalar_one_or_none()
    if not user_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
    db_post = Post(content=post.content, platform=post.platform, user_id=user_id)
    db.add(db_post)
    await db.commit()
    await db.refresh(db_post)
    return {"message": "Post created successfully"}

@router.patch("/update/{user_id}/{post_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def update_post(user_id: int, post_id: int, post: PostUpdate, db = Depends(get_db)):
    query = select(Post).filter(Post.id == post_id, Post.user_id == user_id)
    result = await db.execute(query)
    post_exists = result.scalar_one_or_none()
    if not post_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    update_post = post.model_dump(exclude_unset=True)
    for key, value in update_post.items():
        setattr(post_exists, key, value)
    await db.commit()
    await db.refresh(post_exists)
    return {"message": "Post updated successfully"}

@router.delete("/delete/{user_id}/{post_id}", response_model=MessageResponse, status_code=status.HTTP_200_OK)
async def delete_post(user_id: int, post_id: int, db = Depends(get_db)):
    query = select(Post).filter(Post.id == post_id, Post.user_id == user_id)
    result = await db.execute(query)
    post_exists = result.scalar_one_or_none()
    if not post_exists:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Post not found")
    await db.delete(post_exists)
    await db.commit()
    return {"message": "Post deleted successfully"}