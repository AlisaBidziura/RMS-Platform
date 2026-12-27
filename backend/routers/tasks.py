from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import get_current_user, require_role
from models import Robot, Task, User
from schemas import (
    TaskCreate,
    TaskResponse,
    TaskStatusUpdate,
    TaskStepResponse,
)
from services.events import create_event
from services.serialization import task_to_dict
from services.task_ids import generate_task_id
from services.task_steps import (
    create_task_steps,
    finish_all_steps,
    get_task_steps,
    reset_active_steps,
    start_next_step,
)
from sqlalchemy.exc import IntegrityError

router = APIRouter(prefix="/api/tasks", tags=["Задачи"])

TASK_STATUSES = {
    "Ожидает",
    "В работе",
    "Требует внимания",
    "Завершена",
    "Отменена",
}

TERMINAL_STATUSES = {
    "Завершена",
    "Отменена",
}

ACTIVE_STATUSES = {
    "Ожидает",
    "В работе",
    "Требует внимания",
}

TASK_CREATORS = ["Сотрудник", "Администратор"]
TASK_EDITORS = ["Сотрудник", "Администратор"]


@router.get("", response_model=list[TaskResponse])
async def get_tasks(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = await db.scalars(
        select(Task).order_by(Task.created_at.desc())
    )

    return [
        task_to_dict(task)
        for task in result.all()
    ]


@router.get(
    "/{task_id}/steps",
    response_model=list[TaskStepResponse],
)
async def get_steps(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    task = await db.get(Task, task_id)

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Задача не найдена",
        )

    return await get_task_steps(db, task_id)



@router.post(
    "",
    response_model=TaskResponse,
    status_code=201,
)
async def create_task(
    task_data: TaskCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(TASK_CREATORS)
    ),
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
        task = Task(
            id=await generate_task_id(db),
            title=task_data.title,
            kind=task_data.kind,
            robot_id=task_data.robotId,
            zone=task_data.zone,
            status="Ожидает",
            priority=task_data.priority,
            time=datetime.now().strftime("%H:%M"),
            author_id=current_user.id,
            created_at=datetime.now(),
            started_at=None,
        )

        db.add(task)
        await db.flush()

        await create_task_steps(db, task)

        await create_event(
            db,
            "Создана новая задача",
            f"{task.title} · назначен робот {robot.name}",
            "info",
        )

        await db.commit()
        await db.refresh(task)

        return task_to_dict(task)

    except IntegrityError as error:
        await db.rollback()

        error_message = str(error.orig).lower()

        if (
            "tasks.robotid" in error_message
            or "uq_tasks_active_robot" in error_message
        ):
            raise HTTPException(
                status_code=409,
                detail="У робота уже есть активная задача",
            ) from error

        raise

    except Exception:
        await db.rollback()
        raise


@router.patch(
    "/{task_id}",
    response_model=TaskResponse,
)
async def update_task(
    task_id: str,
    payload: TaskStatusUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(TASK_EDITORS)
    ),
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

    # Повторный запрос с тем же статусом не меняет задачу.
    if old_status == new_status:
        return task_to_dict(task)

    is_admin = current_user.role == "Администратор"
    is_employee = current_user.role == "Сотрудник"

    if is_employee:
        if task.author_id != current_user.id:
            raise HTTPException(
                status_code=403,
                detail="Сотрудник может изменять только свои задачи",
            )

        if new_status != "Отменена":
            raise HTTPException(
                status_code=403,
                detail=(
                    "Сотрудник может только отменять свои задачи. "
                    "Для подтверждения груза используйте отдельную операцию"
                ),
            )

        if old_status in TERMINAL_STATUSES:
            raise HTTPException(
                status_code=400,
                detail="Нельзя отменить завершенную или отмененную задачу",
            )

    elif not is_admin:
        raise HTTPException(
            status_code=403,
            detail="Недостаточно прав для изменения задачи",
        )

    robot = await db.get(Robot, task.robot_id)

    if new_status == "В работе":
        if not robot or robot.status not in {
            "available",
            "warning",
            "working",
        }:
            raise HTTPException(
                status_code=409,
                detail="Робот недоступен",
            )

        steps = await get_task_steps(db, task.id)

        if not steps:
            await create_task_steps(db, task)

        active_steps = [
            step
            for step in await get_task_steps(db, task.id)
            if step.status == "В работе"
        ]

        task.status = "В работе"

        if not active_steps:
            next_step = await start_next_step(db, task)

            if next_step is None:
                task.status = "Завершена"
                if robot:
                    robot.status = "available"
                    robot.task = None
            elif robot:
                robot.status = "working"
                robot.task = task.title
        elif robot:
            robot.status = "working"
            robot.task = task.title

    elif new_status == "Ожидает":
        task.status = "Ожидает"
        task.started_at = None

        await reset_active_steps(db, task.id)

        if robot and robot.status == "working":
            robot.status = "available"
            robot.task = None

    elif new_status == "Требует внимания":
        task.status = "Требует внимания"

        if robot:
            robot.status = "warning"

    elif new_status == "Завершена":
        task.status = "Завершена"

        await finish_all_steps(
            db,
            task.id,
            "Завершена",
        )

        if robot:
            robot.status = "available"
            robot.task = None

    elif new_status == "Отменена":
        task.status = "Отменена"

        await finish_all_steps(
            db,
            task.id,
            "Отменена",
        )

        if robot:
            robot.status = "available"
            robot.task = None

    tone = (
        "success" if task.status == "Завершена"
        else "warning" if task.status == "Требует внимания"
        else "info"
    )

    await create_event(
        db,
        f"Изменён статус задачи {task.id}",
        f"{old_status} → {task.status}",
        tone,
    )

    await db.commit()
    await db.refresh(task)

    return task_to_dict(task)


@router.post("/{task_id}/confirm-load")
async def confirm_task_load(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(
        require_role(["Сотрудник", "Администратор"])
    ),
):
    task = await db.get(Task, task_id)

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Задача не найдена",
        )

    if (
        current_user.role == "Сотрудник"
        and task.author_id != current_user.id
    ):
        raise HTTPException(
            status_code=403,
            detail="Можно подтверждать груз только своих задач",
        )

    if task.status in TERMINAL_STATUSES:
        raise HTTPException(
            status_code=400,
            detail="Нельзя подтверждать груз завершенной или отмененной задачи",
        )

    steps = await get_task_steps(db, task.id)

    if not steps:
        raise HTTPException(
            status_code=409,
            detail="У задачи отсутствуют шаги выполнения",
        )

    load_step = next(
        (
            step for step in steps
            if step.step_type == "WAIT_LOAD"
        ),
        None,
    )

    if load_step is None:
        raise HTTPException(
            status_code=409,
            detail="Для этой задачи не предусмотрен этап загрузки",
        )

    if load_step.status == "Завершена":
        return {
            "success": True,
            "message": "Груз уже подтвержден",
            "task": task_to_dict(task),
        }

    if load_step.status != "В работе":
        raise HTTPException(
            status_code=409,
            detail="Сейчас задача не ожидает подтверждения груза",
        )

    load_step.status = "Завершена"

    next_step = await start_next_step(db, task)

    robot = await db.get(Robot, task.robot_id)

    if next_step is None:
        task.status = "Завершена"

        if robot:
            robot.status = "available"
            robot.task = None
    elif robot:
        robot.status = "working"
        robot.task = task.title

    await create_event(
        db,
        f"Груз подтвержден для задачи {task.id}",
        f"Подтверждение выполнил пользователь {current_user.username}",
        "success",
    )

    await db.commit()
    await db.refresh(task)

    return {
        "success": True,
        "message": "Груз успешно подтвержден",
        "task": task_to_dict(task),
    }