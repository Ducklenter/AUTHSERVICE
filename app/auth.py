from datetime import datetime, timedelta
from jose import jwt, JWTError
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
from app.schemas import TokenResponse
import redis.asyncio as aioredis

redis_client = aioredis.from_url(settings.REDIS_URL)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer()

def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_token(user_id: str, secret: str, expires_minutes: int) -> str:
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(minutes=expires_minutes)
    }
    return jwt.encode(payload, secret, algorithm="HS256")

def create_access_token(user_id: str) -> str:
    return create_token(user_id, settings.JWT_SECRET, settings.ACCESS_TOKEN_EXPIRE_MINUTES)

def create_refresh_token(user_id: str) -> str:
    return create_token(
        user_id, settings.REFRESH_SECRET,
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 24 * 60
    )

async def create_tokens(user_id: str):
    access_token  = create_access_token(user_id)
    refresh_token = create_refresh_token(user_id)

    # Store refresh token in Redis with expiry
    await redis_client.setex(
        f"refresh:{user_id}",
        settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        refresh_token
    )
    return TokenResponse(access_token=access_token, refresh_token=refresh_token)

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme)
) -> str:
    try:
        payload = jwt.decode(credentials.credentials, settings.JWT_SECRET, algorithms=["HS256"])
        return payload["sub"]  # returns user_id string
    except JWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")