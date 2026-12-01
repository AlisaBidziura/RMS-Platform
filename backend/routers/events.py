from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models import Event, User
from schemas import EventResponse


router = APIRouter(prefix="/api/events", tags=["События"])


@router.get("", response_model=list[EventResponse])
async def get_events(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.scalars(
        select(Event)
        .order_by(Event.id.desc())
        .limit(100)
    )

    return result.all()