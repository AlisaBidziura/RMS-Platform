import re

from sqlalchemy import func, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from models import Task, TaskIdCounter


COUNTER_NAME = "tasks"


async def initialize_task_counter(
    db: AsyncSession,
) -> None:
    task_ids = (
        await db.scalars(select(Task.id))
    ).all()

    numbers = [
        int(match.group(1))
        for task_id in task_ids
        if (match := re.fullmatch(r"T-(\d+)", task_id))
    ]

    initial_value = max([107, *numbers])

    statement = (
        sqlite_insert(TaskIdCounter)
        .values(
            name=COUNTER_NAME,
            value=initial_value,
        )
        .on_conflict_do_update(
            index_elements=["name"],
            set_={
                "value": func.max(
                    TaskIdCounter.value,
                    initial_value,
                )
            },
        )
    )

    await db.execute(statement)


async def generate_task_id(
    db: AsyncSession,
) -> str:
    statement = (
        update(TaskIdCounter)
        .where(TaskIdCounter.name == COUNTER_NAME)
        .values(value=TaskIdCounter.value + 1)
        .returning(TaskIdCounter.value)
    )

    result = await db.execute(statement)
    number = result.scalar_one()

    return f"T-{number}"