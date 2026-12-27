from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models import Map, User
from schemas import MapResponse


router = APIRouter(prefix="/api/maps", tags=["Карты"])


@router.get("", response_model=list[MapResponse])
async def get_maps(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.scalars(
        select(Map).order_by(Map.floor)
    )

    return result.all()