from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user, require_role
from models import Event, Robot, Task, User
from schemas import RobotResponse
from services.events import create_event


router = APIRouter(
    prefix="/api/robots",
    tags=["Роботы"],
)

TECHNICAL_ROLES = ["Инженер", "Администратор"]


async def get_robot_or_404(
    db: AsyncSession,
    robot_id: str,
) -> Robot:
    robot = await db.get(Robot, robot_id)

    if not robot:
        raise HTTPException(
            status_code=404,
            detail="Робот не найден",
        )

    return robot


async def pause_active_task(
    db: AsyncSession,
    robot: Robot,
    reason: str,
):
    active_task = await db.scalar(
        select(Task).where(
            Task.robot_id == robot.id,
            Task.status == "В работе",
        )
    )

    if active_task:
        active_task.status = "Требует внимания"

        await create_event(
            db,
            f"Задача {active_task.id} приостановлена",
            reason,
            "warning",
        )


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
    return await get_robot_or_404(db, robot_id)


@router.post("/{robot_id}/stop")
async def stop_robot(
    robot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(TECHNICAL_ROLES)
    ),
):
    robot = await get_robot_or_404(db, robot_id)

    if robot.status == "offline":
        raise HTTPException(
            status_code=409,
            detail="Нельзя остановить отключенного робота",
        )

    await pause_active_task(
        db,
        robot,
        f"Робот {robot.name} остановлен инженером {current_user.username}",
    )

    robot.status = "available"
    robot.task = None

    await create_event(
        db,
        f"Робот {robot.name} остановлен",
        f"Команду выполнил пользователь {current_user.username}",
        "warning",
    )

    await db.commit()
    await db.refresh(robot)

    return {
        "success": True,
        "message": "Робот остановлен",
        "robot": {
            "id": robot.id,
            "status": robot.status,
        },
    }


@router.post("/{robot_id}/charge")
async def charge_robot(
    robot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(TECHNICAL_ROLES)
    ),
):
    robot = await get_robot_or_404(db, robot_id)

    if robot.status == "offline":
        raise HTTPException(
            status_code=409,
            detail="Нельзя отправить на зарядку отключенного робота",
        )

    if robot.battery >= 100:
        raise HTTPException(
            status_code=409,
            detail="Батарея робота уже полностью заряжена",
        )

    await pause_active_task(
        db,
        robot,
        f"Робот {robot.name} отправлен на зарядку пользователем "
        f"{current_user.username}",
    )

    robot.status = "charging"
    robot.task = None

    await create_event(
        db,
        f"Робот {robot.name} отправлен на зарядку",
        f"Команду выполнил пользователь {current_user.username}",
        "info",
    )

    await db.commit()
    await db.refresh(robot)

    return {
        "success": True,
        "message": "Робот отправлен на зарядку",
        "robot": {
            "id": robot.id,
            "status": robot.status,
            "battery": robot.battery,
        },
    }


@router.post("/{robot_id}/maintenance")
async def maintenance_robot(
    robot_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(TECHNICAL_ROLES)
    ),
):
    robot = await get_robot_or_404(db, robot_id)

    if robot.status == "offline":
        raise HTTPException(
            status_code=409,
            detail="Отключенный робот недоступен для обслуживания",
        )

    await pause_active_task(
        db,
        robot,
        f"Робот {robot.name} переведен на обслуживание "
        f"пользователем {current_user.username}",
    )

    # Состояние warning используется для технического обслуживания.
    robot.status = "warning"
    robot.task = None

    await create_event(
        db,
        f"Робот {robot.name} переведен на обслуживание",
        f"Команду выполнил пользователь {current_user.username}",
        "warning",
    )

    await db.commit()
    await db.refresh(robot)

    return {
        "success": True,
        "message": "Робот переведен на техническое обслуживание",
        "robot": {
            "id": robot.id,
            "status": robot.status,
        },
    }