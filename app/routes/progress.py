from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime

from app.database import get_db
from app.models import Progress
from app.schemas import ProgressData
from app.auth import get_current_user

router = APIRouter(prefix="/progress", tags=["progress"])

def check_ownership(user_id: str, current_user: str):
    if user_id != current_user:
        raise HTTPException(status_code=403, detail="Forbidden")

@router.get("/{user_id}")
async def get_progress(
    user_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    check_ownership(user_id, current_user)
    result = await db.execute(select(Progress).where(Progress.user_id == user_id))
    progress = result.scalar()
    if not progress:
        raise HTTPException(status_code=404, detail="No progress found")
    return {"user_id": user_id, "data": progress.data}

@router.post("/{user_id}", status_code=201)
async def create_progress(
    user_id: str,
    body: ProgressData,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    check_ownership(user_id, current_user)
    progress = Progress(user_id=user_id, data=body.data)
    db.add(progress)
    await db.commit()
    return {"message": "Progress created"}

@router.patch("/{user_id}")
async def update_progress(
    user_id: str,
    body: ProgressData,
    db: AsyncSession = Depends(get_db),
    current_user: str = Depends(get_current_user)
):
    check_ownership(user_id, current_user)
    result = await db.execute(select(Progress).where(Progress.user_id == user_id))
    progress = result.scalar()
    if not progress:
        raise HTTPException(status_code=404, detail="No progress found")

    # Merge new data into existing
    progress.data = {**progress.data, **body.data}
    progress.updated_at = datetime.utcnow()
    await db.commit()
    return {"message": "Progress updated", "data": progress.data}