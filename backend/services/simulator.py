import asyncio
from datetime import datetime, timedelta

from sqlalchemy import select

from database import SessionLocal
from models import Robot, Task
from services.events import create_event
from services.serialization import robot_to_dict, task_to_dict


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


def format_time() -> str:
    return datetime.now().strftime("%H:%M")


async def simulator_loop():
    tick = 0

    while True:
        try:
            async with SessionLocal() as db:
                now = datetime.now()

                waiting_tasks = (
                    await db.scalars(
                        select(Task).where(Task.status == "Ожидает")
                    )
                ).all()

                for task in waiting_tasks:
                    if now - task.created_at < timedelta(seconds=10):
                        continue

                    robot = await db.get(Robot, task.robot_id)

                    if not robot or robot.status != "available":
                        continue

                    task.status = "В работе"
                    task.started_at = now
                    robot.status = "working"
                    robot.task = task.title

                    await create_event(
                        db,
                        f"Задача {task.id} запущена",
                        f"{task.title} · робот {robot.name}",
                        "info",
                    )

                running_tasks = (
                    await db.scalars(
                        select(Task).where(Task.status == "В работе")
                    )
                ).all()

                for task in running_tasks:
                    if task.started_at is None:
                        continue

                    if now - task.started_at < timedelta(seconds=20):
                        continue

                    robot = await db.get(Robot, task.robot_id)

                    if not robot or robot.status != "working":
                        continue

                    task.status = "Завершена"
                    robot.status = "available"
                    robot.task = None

                    await create_event(
                        db,
                        f"Задача {task.id} завершена",
                        f"{task.title} · робот {robot.name}",
                        "success",
                    )

                if tick > 0 and tick % 10 == 0:
                    robots = (
                        await db.scalars(select(Robot))
                    ).all()

                    for robot in robots:
                        if robot.status == "working":
                            robot.battery = max(0, robot.battery - 1)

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
                            robot.battery = min(100, robot.battery + 2)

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

                        robot.battery = max(0, min(100, robot.battery))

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
                        "robots": [robot_to_dict(robot) for robot in robots],
                        "tasks": [task_to_dict(task) for task in tasks],
                    })

            tick += 1
            await asyncio.sleep(1)

        except asyncio.CancelledError:
            raise

        except Exception as error:
            print(f"[SIMULATOR ERROR] {error}")
            await asyncio.sleep(2)