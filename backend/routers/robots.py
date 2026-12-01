from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user
from models import Robot, User
from schemas import RobotResponse


router = APIRouter(prefix="/api/robots", tags=["Роботы"])


@router.get("", response_model=list[RobotResponse])
async def get_robots(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.scalars(
        select(Robot).order_by(Robot.id)
    )

    return result.all()


@router.get("/{robot_id}", response_model=RobotResponse)
async def get_robot(
    robot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    robot = await db.get(Robot, robot_id)

    if not robot:
        raise HTTPException(
            status_code=404,
            detail="Робот не найден",
        )

    return robot