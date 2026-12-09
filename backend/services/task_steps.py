from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Task, TaskStep


STEP_TEMPLATES = {
    "Доставка": [
        "MOVE_TO_PICKUP",
        "WAIT_LOAD",
        "MOVE_TO_DROP",
        "WAIT_UNLOAD",
    ],
    "Уборка": [
        "MOVE_TO_ZONE",
        "CLEANING",
        "RETURN_TO_BASE",
    ],
}


def get_step_types(kind: str) -> list[str]:
    return STEP_TEMPLATES.get(
        kind,
        ["MOVE_TO_TARGET"],
    )


async def create_task_steps(
    db: AsyncSession,
    task: Task,
) -> list[TaskStep]:
    steps = [
        TaskStep(
            task_id=task.id,
            step_type=step_type,
            status="Ожидает",
            order_index=index,
        )
        for index, step_type in enumerate(
            get_step_types(task.kind),
            start=1,
        )
    ]

    db.add_all(steps)
    await db.flush()

    return steps


async def get_task_steps(
    db: AsyncSession,
    task_id: str,
) -> list[TaskStep]:
    result = await db.scalars(
        select(TaskStep)
        .where(TaskStep.task_id == task_id)
        .order_by(TaskStep.order_index)
    )

    return list(result.all())


async def start_next_step(
    db: AsyncSession,
    task: Task,
) -> TaskStep | None:
    steps = await get_task_steps(db, task.id)

    next_step = next(
        (
            step for step in steps
            if step.status == "Ожидает"
        ),
        None,
    )

    if next_step is None:
        return None

    now = datetime.now()

    next_step.status = "В работе"
    next_step.started_at = now

    task.status = "В работе"

    if task.started_at is None:
        task.started_at = now

    await db.flush()

    return next_step


async def reset_active_steps(
    db: AsyncSession,
    task_id: str,
) -> None:
    steps = await get_task_steps(db, task_id)

    for step in steps:
        if step.status == "В работе":
            step.status = "Ожидает"
            step.started_at = None


async def finish_all_steps(
    db: AsyncSession,
    task_id: str,
    final_status: str,
) -> None:
    steps = await get_task_steps(db, task_id)

    for step in steps:
        if step.status in {"Ожидает", "В работе"}:
            step.status = final_status