import asyncio
from contextlib import asynccontextmanager, suppress
from datetime import datetime
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import select, update

from database import SessionLocal, engine
from models import Base, Map, Robot, Task, User
from routers import (
    admin,
    auth,
    events,
    maps,
    robots,
    tasks,
    websocket,
)
from services.events import create_event
from services.map_assets import generate_map_images, MAPS_DIR
from services.security import hash_password
from services.simulator import simulator_loop
from services.task_ids import initialize_task_counter
from services.task_steps import create_task_steps


PROJECT_DIR = Path(__file__).resolve().parent
STATIC_DIR = PROJECT_DIR / "static"

STATIC_DIR.mkdir(parents=True, exist_ok=True)
MAPS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]


async def initialize_users(db):
    default_users = [
        ("employee", "Сотрудник"),
        ("engineer", "Инженер"),
        ("admin", "Администратор"),
    ]

    for username, role in default_users:
        user = await db.scalar(
            select(User).where(User.username == username)
        )

        if user is None:
            db.add(
                User(
                    username=username,
                    role=role,
                    hashed_password=hash_password("password123"),
                )
            )

    await db.flush()

    employee = await db.scalar(
        select(User).where(User.username == "employee")
    )

    # Переводим старые учётные записи диспетчеров в роль сотрудника.
    await db.execute(
        update(User)
        .where(User.role == "Диспетчер")
        .values(role="Сотрудник")
    )

    await db.flush()

    return employee


async def initialize_maps(db):
    default_maps = [
        Map(
            id="MAP-1",
            name="Первый этаж",
            floor=1,
            image_url="/static/maps/floor-1.png",
        ),
        Map(
            id="MAP-2",
            name="Второй этаж",
            floor=2,
            image_url="/static/maps/floor-2.png",
        ),
        Map(
            id="MAP-3",
            name="Третий этаж",
            floor=3,
            image_url="/static/maps/floor-3.png",
        ),
    ]

    for map_item in default_maps:
        existing = await db.get(Map, map_item.id)

        if existing is None:
            db.add(map_item)

    await db.flush()


async def initialize_robots_and_tasks(db):
    existing_robots = (
        await db.scalars(select(Robot.id))
    ).all()

    if existing_robots:
        return

    employee = await db.scalar(
        select(User).where(User.username == "employee")
    )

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
            x=15.0,
            y=25.0,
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
            x=45.0,
            y=30.0,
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
            x=60.0,
            y=50.0,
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
            x=75.0,
            y=65.0,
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
            x=20.0,
            y=70.0,
        ),
    ]

    db.add_all(robots_data)
    await db.flush()

    initial_task = Task(
        id="T-104",
        title="Доставка расходных материалов",
        kind="Доставка",
        robot_id="R-001",
        zone="Этаж 2 · Склад → Кабинет 204",
        status="В работе",
        priority="Высокий",
        time=now.strftime("%H:%M"),
        author_id=employee.id,
        created_at=now,
        started_at=now,
    )

    db.add(initial_task)
    await db.flush()

    steps = await create_task_steps(db, initial_task)

    if steps:
        steps[0].status = "В работе"
        steps[0].started_at = now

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


async def initialize_database():
    generate_map_images()

    async with SessionLocal() as db:
        await initialize_users(db)
        await initialize_maps(db)
        await initialize_robots_and_tasks(db)
        await initialize_task_counter(db)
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
    version="4.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount(
    "/static",
    StaticFiles(directory=str(STATIC_DIR)),
    name="static",
)

app.include_router(auth.router)
app.include_router(robots.router)
app.include_router(tasks.router)
app.include_router(events.router)
app.include_router(admin.router)
app.include_router(maps.router)
app.include_router(websocket.router)


@app.get("/")
async def root():
    return {
        "name": "Robot Management System",
        "status": "online",
        "version": "4.1.0",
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