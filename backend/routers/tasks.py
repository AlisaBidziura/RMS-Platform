from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import require_auth
from models import Robot, Task
from schemas import TaskCreate, TaskResponse, TaskStatusUpdate
from services.events import create_event
from services.serialization import task_to_dict
from services.task_ids import generate_task_id


router = APIRouter(prefix="/api/tasks", tags=["Задачи"])

TASK_STATUSES = {
    "Ожидает",
    "В работе",
    "Требует внимания",
    "Завершена",
    "Отменена",
}

TERMINAL_STATUSES = {"Завершена", "Отменена"}

ACTIVE_STATUSES = {
    "Ожидает",
    "В работе",
    "Требует внимания",
}


def format_time() -> str:
    return datetime.now().strftime("%H:%M")


@router.get("", response_model=list[TaskResponse])
async def get_tasks(
    db: AsyncSession = Depends(get_db),
):
    result = await db.scalars(
        select(Task).order_by(Task.created_at.desc())
    )

    return [task_to_dict(task) for task in result.all()]


@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
    dependencies=[Depends(require_auth)],
)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db),
):
    robot = await db.get(Robot, task_data.robotId)

    if not robot:
        raise HTTPException(
            status_code=404,
            detail="Робот не найден",
        )

    if robot.status != "available":
        raise HTTPException(
            status_code=409,
            detail="Робот сейчас недоступен для новой задачи",
        )

    existing_task = await db.scalar(
        select(Task).where(
            Task.robot_id == robot.id,
            Task.status.in_(ACTIVE_STATUSES),
        )
    )

    if existing_task:
        raise HTTPException(
            status_code=409,
            detail="У робота уже есть активная задача",
        )

    try:
        task_id = await generate_task_id(db)

        task = Task(
            id=task_id,
            title=task_data.title,
            kind=task_data.kind,
            robot_id=task_data.robotId,
            zone=task_data.zone,
            status="Ожидает",
            priority=task_data.priority,
            time=format_time(),
            created_at=datetime.now(),
            started_at=None,
        )

        db.add(task)

        await create_event(
            db,
            "Создана новая задача",
            f"{task.title} · назначен робот {robot.name}",
            "info",
        )

        await db.commit()
        await db.refresh(task)

        return task_to_dict(task)

    except Exception:
        await db.rollback()
        raise


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
    dependencies=[Depends(require_auth)],
)
async def update_task(
    task_id: str,
    payload: TaskStatusUpdate,
    db: AsyncSession = Depends(get_db),
):
    new_status = payload.status

    if new_status not in TASK_STATUSES:
        raise HTTPException(
            status_code=422,
            detail="Недопустимый статус задачи",
        )

    task = await db.get(Task, task_id)

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Задача не найдена",
        )

    old_status = task.status

    if old_status == new_status:
        return task_to_dict(task)

    if old_status in TERMINAL_STATUSES:
        raise HTTPException(
            status_code=400,
            detail=(
                "Нельзя изменить статус завершенной "
                "или отмененной задачи"
            ),
        )

    robot = await db.get(Robot, task.robot_id)

    if new_status == "В работе":
        if not robot or robot.status != "available":
            raise HTTPException(
                status_code=409,
                detail="Робот недоступен",
            )

    task.status = new_status

    if robot:
        if new_status == "В работе":
            robot.status = "working"
            robot.task = task.title
            task.started_at = datetime.now()

        elif new_status == "Ожидает":
            task.started_at = None

            if robot.status == "working":
                robot.status = "available"
                robot.task = None

        elif new_status in TERMINAL_STATUSES:
            if robot.status == "working":
                robot.status = "available"
                robot.task = None

        elif new_status == "Требует внимания":
            robot.status = "warning"

    tone = (
        "success" if new_status == "Завершена"
        else "warning" if new_status == "Требует внимания"
        else "info"
    )

    await create_event(
        db,
        f"Изменён статус задачи {task.id}",
        f"{old_status} → {new_status}",
        tone,
    )

    await db.commit()
    await db.refresh(task)

    return task_to_dict(task)