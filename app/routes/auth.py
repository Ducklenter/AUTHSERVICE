from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import redis.asyncio as aioredis

from app.database import get_db
from app.models import User
from app.schemas import RegisterRequest, LoginRequest, TokenResponse, RefreshRequest
from app.auth import hash_password, verify_password, create_access_token, create_refresh_token
from app.config import settings
from jose import jwt, JWTError

router = APIRouter(prefix="/auth", tags=["auth"])
redis_client = aioredis.from_url(settings.REDIS_URL)

@router.post("/register", status_code=201)
async def register(body: RegisterRequest, db: AsyncSession = Depends(get_db)):
    existing = await db.execute(select(User).where(User.email == body.email))
    if existing.scalar():
        raise HTTPException(status_code=400, detail="Email already registered")

    user = User(email=body.email, password_hash=hash_password(body.password))
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return {"user_id": str(user.id)}

@router.post("/login", response_model=TokenResponse)
async def login(body: LoginRequest, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.email == body.email))
    user = result.scalar()

    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")

    access_token  = create_access_token(str(user.id))
    refresh_token = create_refresh_token(str(user.id))

    # Store refresh token in Redis with expiry
    await redis_client.setex(
        f"refresh:{user.id}",
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        refresh_token
    )
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

@router.post("/refresh", response_model=TokenResponse)
async def refresh(body: RefreshRequest):
    try:
        payload = jwt.decode(body.refresh_token, settings.REFRESH_SECRET, algorithms=["HS256"])
        user_id = payload["sub"]
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid refresh token")

    stored = await redis_client.get(f"refresh:{user_id}")
    if not stored or stored.decode() != body.refresh_token:
        raise HTTPException(status_code=401, detail="Refresh token expired or revoked")

    new_access  = create_access_token(user_id)
    new_refresh = create_refresh_token(user_id)
    await redis_client.setex(f"refresh:{user_id}", settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400, new_refresh)

    return TokenResponse(access_token=new_access, refresh_token=new_refresh)

@router.post("/logout")
async def logout(body: RefreshRequest):
    try:
        payload = jwt.decode(body.refresh_token, settings.REFRESH_SECRET, algorithms=["HS256"])
        await redis_client.delete(f"refresh:{payload['sub']}")
    except JWTError:
        pass  # already invalid, that's fine
    return {"message": "Logged out"}