import asyncio
import random
from datetime import datetime, timedelta

from sqlalchemy import select

from database import SessionLocal
from models import Robot, Task, TaskStep
from services.events import create_event
from services.serialization import (
    robot_to_realtime_dict,
    task_to_dict,
)
from services.task_steps import (
    create_task_steps,
    get_task_steps,
    start_next_step,
)


STEP_DURATION_SECONDS = 5
TASK_START_DELAY_SECONDS = 10


class ConnectionManager:
    def __init__(self):
        self.active_connections = []

    async def connect(self, websocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        disconnected = []

        for connection in self.active_connections.copy():
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for connection in disconnected:
            self.disconnect(connection)


manager = ConnectionManager()


def move_robot(robot: Robot) -> None:
    robot.x = max(
        0.0,
        min(100.0, robot.x + random.uniform(-2.0, 2.0)),
    )

    robot.y = max(
        0.0,
        min(100.0, robot.y + random.uniform(-2.0, 2.0)),
    )


def is_movement_step(step: TaskStep) -> bool:
    return step.step_type.startswith("MOVE_TO_")


async def process_waiting_tasks(db, now: datetime) -> None:
    waiting_tasks = (
        await db.scalars(
            select(Task).where(Task.status == "Ожидает")
        )
    ).all()

    for task in waiting_tasks:
        if now - task.created_at < timedelta(
            seconds=TASK_START_DELAY_SECONDS
        ):
            continue

        robot = await db.get(Robot, task.robot_id)

        if not robot or robot.status != "available":
            continue

        steps = await get_task_steps(db, task.id)

        if not steps:
            steps = await create_task_steps(db, task)

        first_step = await start_next_step(db, task)

        if first_step is None:
            task.status = "Завершена"
            continue

        robot.status = "working"
        robot.task = task.title

        await create_event(
            db,
            f"Задача {task.id} запущена",
            f"{task.title} · робот {robot.name}",
            "info",
        )


async def process_running_tasks(db, now: datetime) -> None:
    running_tasks = (
        await db.scalars(
            select(Task).where(Task.status == "В работе")
        )
    ).all()

    for task in running_tasks:
        robot = await db.get(Robot, task.robot_id)

        if not robot:
            continue

        steps = await get_task_steps(db, task.id)

        if not steps:
            steps = await create_task_steps(db, task)

        current_step = next(
            (
                step for step in steps
                if step.status == "В работе"
            ),
            None,
        )

        if current_step is None:
            next_step = await start_next_step(db, task)

            if next_step is None:
                task.status = "Завершена"
                robot.status = "available"
                robot.task = None
            continue

        if is_movement_step(current_step):
            if robot.status == "working":
                move_robot(robot)

        if current_step.started_at is None:
            current_step.started_at = now
            continue

        if now - current_step.started_at < timedelta(
            seconds=STEP_DURATION_SECONDS
        ):
            continue

        current_step.status = "Завершена"

        next_step = await start_next_step(db, task)

        if next_step is None:
            task.status = "Завершена"
            robot.status = "available"
            robot.task = None

            await create_event(
                db,
                f"Задача {task.id} завершена",
                f"{task.title} · робот {robot.name}",
                "success",
            )


async def simulator_loop():
    tick = 0

    while True:
        try:
            async with SessionLocal() as db:
                now = datetime.now()

                robots = (
                    await db.scalars(select(Robot))
                ).all()

                for robot in robots:
                    robot.last_seen = now

                await process_waiting_tasks(db, now)
                await process_running_tasks(db, now)

                if tick > 0 and tick % 10 == 0:
                    robots = (
                        await db.scalars(select(Robot))
                    ).all()

                    for robot in robots:
                        if robot.status == "working":
                            robot.battery = max(
                                0,
                                robot.battery - 1,
                            )

                            if robot.battery < 20:
                                robot.status = "charging"

                                await create_event(
                                    db,
                                    f"{robot.name} отправлен на зарядку",
                                    f"Заряд батареи: {robot.battery}%",
                                    "warning",
                                )

                                active_tasks = (
                                    await db.scalars(
                                        select(Task).where(
                                            Task.robot_id == robot.id,
                                            Task.status == "В работе",
                                        )
                                    )
                                ).all()

                                for task in active_tasks:
                                    task.status = "Требует внимания"

                        elif robot.status == "charging":
                            robot.battery = min(
                                100,
                                robot.battery + 2,
                            )

                            if robot.battery >= 100:
                                robot.battery = 100
                                robot.status = "available"
                                robot.task = None

                                await create_event(
                                    db,
                                    f"{robot.name} полностью заряжен",
                                    "Робот готов к новым задачам",
                                    "success",
                                )

                await db.commit()

                if tick % 2 == 0:
                    robots = (
                        await db.scalars(
                            select(Robot).order_by(Robot.id)
                        )
                    ).all()

                    tasks = (
                        await db.scalars(
                            select(Task).order_by(Task.created_at.desc())
                        )
                    ).all()

                    await manager.broadcast({
                        "type": "update",
                        "robots": [
                            robot_to_realtime_dict(robot)
                            for robot in robots
                        ],
                        "tasks": [
                            task_to_dict(task)
                            for task in tasks
                        ],
                    })

            tick += 1
            await asyncio.sleep(1)

        except asyncio.CancelledError:
            raise

        except Exception as error:
            print(f"[SIMULATOR ERROR] {error}")
            await asyncio.sleep(2)