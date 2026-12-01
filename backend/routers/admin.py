from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import require_auth
from models import Robot, Task
from services.events import create_event


router = APIRouter(prefix="/api/admin", tags=["Администрирование"])


@router.post("/reset", dependencies=[Depends(require_auth)])
async def reset_system(
    db: AsyncSession = Depends(get_db),
):
    await db.execute(delete(Task))

    robots = (
        await db.scalars(select(Robot))
    ).all()

    for robot in robots:
        robot.battery = 100
        robot.status = "available"
        robot.task = None

    await create_event(
        db,
        "Система сброшена",
        "Все роботы восстановлены, список задач очищен",
        "info",
    )

    await db.commit()

    return {
        "success": True,
        "message": "Система успешно сброшена",
        "robots_reset": len(robots),
        "tasks_deleted": True,
    }