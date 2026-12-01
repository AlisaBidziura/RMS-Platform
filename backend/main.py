import asyncio
from contextlib import asynccontextmanager, suppress
from datetime import datetime

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select

from database import SessionLocal, engine
from models import Base, Robot, Task
from routers import admin, auth, events, robots, tasks, websocket
from services.events import create_event
from services.simulator import simulator_loop
from services.task_ids import initialize_task_counter


ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


async def initialize_database():
    async with SessionLocal() as db:
        existing_robots = (
            await db.scalars(select(Robot.id))
        ).all()

        if existing_robots:
            await initialize_task_counter(db)
            await db.commit()
            return

        now = datetime.now()

        robots_data = [
            Robot(
                id="R-001",
                name="TransportBot-01",
                type="Транспортный",
                model="TB-200",
                battery=82,
                status="working",
                floor=2,
                task="Доставка расходных материалов",
                last_seen=now,
            ),
            Robot(
                id="R-002",
                name="CleanBot-02",
                type="Уборочный",
                model="CB-100",
                battery=64,
                status="warning",
                floor=1,
                task=None,
                last_seen=now,
            ),
            Robot(
                id="R-003",
                name="TransportBot-03",
                type="Транспортный",
                model="TB-200",
                battery=96,
                status="available",
                floor=3,
                task=None,
                last_seen=now,
            ),
            Robot(
                id="R-004",
                name="DeliveryBot-04",
                type="Доставочный",
                model="DB-300",
                battery=45,
                status="available",
                floor=2,
                task=None,
                last_seen=now,
            ),
            Robot(
                id="R-005",
                name="CleanBot-05",
                type="Уборочный",
                model="CB-100",
                battery=91,
                status="charging",
                floor=1,
                task=None,
                last_seen=now,
            ),
        ]

        db.add_all(robots_data)

        initial_task = Task(
            id="T-104",
            title="Доставка расходных материалов",
            kind="Доставка",
            robot_id="R-001",
            zone="Этаж 2 · Склад → Кабинет 204",
            status="В работе",
            priority="Высокий",
            time=now.strftime("%H:%M"),
            created_at=now,
            started_at=now,
        )

        db.add(initial_task)

        await initialize_task_counter(db)

        await create_event(
            db,
            "Система RMS запущена",
            "Все подсистемы работают в штатном режиме",
            "success",
        )

        await create_event(
            db,
            "CleanBot-02 требует внимания",
            "Проверка оборудования",
            "warning",
        )

        await db.commit()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    await initialize_database()

    simulator_task = asyncio.create_task(simulator_loop())

    yield

    simulator_task.cancel()

    with suppress(asyncio.CancelledError):
        await simulator_task

    await engine.dispose()


app = FastAPI(
    title="RMS - Robot Management System",
    description="API для управления парком автономных роботов",
    version="3.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(robots.router)
app.include_router(tasks.router)
app.include_router(events.router)
app.include_router(admin.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    return {
        "name": "Robot Management System",
        "status": "online",
        "version": "3.0.0",
        "docs": "/docs",
        "websocket": "/ws",
    }


@app.get("/api/health")
async def health_check():
    return {
        "status": "healthy",
        "database": "connected",
        "simulator": "running",
        "websocket": "enabled",
    }