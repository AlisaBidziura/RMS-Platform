from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from models import Robot
from schemas import RobotResponse


router = APIRouter(prefix="/api/robots", tags=["Роботы"])


@router.get("", response_model=list[RobotResponse])
async def get_robots(
    db: AsyncSession = Depends(get_db),
):
    result = await db.scalars(select(Robot).order_by(Robot.id))
    return result.all()


@router.get("/{robot_id}", response_model=RobotResponse)
async def get_robot(
    robot_id: str,
    db: AsyncSession = Depends(get_db),
):
    robot = await db.get(Robot, robot_id)

    if not robot:
        raise HTTPException(
            status_code=404,
            detail="Робот не найден",
        )

    return robot