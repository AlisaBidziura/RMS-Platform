from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import require_role
from models import Robot, Task, TaskStep, User
from services.events import create_event


router = APIRouter(
    prefix="/api/admin",
    tags=["Администрирование"],
)


@router.post("/reset")
async def reset_system(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(["Администратор"])
    ),
):
    await db.execute(delete(TaskStep))
    await db.execute(delete(Task))

    robots = (
        await db.scalars(select(Robot))
    ).all()

    for robot in robots:
        robot.battery = 100
        robot.status = "available"
        robot.task = None
        robot.x = 0.0
        robot.y = 0.0

    await create_event(
        db,
        "Система сброшена",
        f"Сброс выполнен администратором {current_user.username}",
        "info",
    )

    await db.commit()

    return {
        "success": True,
        "message": "Система успешно сброшена",
        "robots_reset": len(robots),
        "tasks_deleted": True,
    }