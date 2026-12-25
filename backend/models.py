from datetime import datetime

from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)

class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    username: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        nullable=False,
    )
    role: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )


class Robot(Base):
    __tablename__ = "robots"

    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    model: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    battery: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    floor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    task: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )
    last_seen: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
    )
    x: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )
    y: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        Index(
            "uq_tasks_active_robot",
            "robotId",
            unique=True,
            sqlite_where=text(
                "status IN ('Ожидает', 'В работе', 'Требует внимания')"
            ),
        ),
    )

    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    kind: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    robot_id: Mapped[str] = mapped_column(
        "robotId",
        ForeignKey("robots.id"),
        nullable=False,
    )
    zone: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    priority: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )
    time: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    author_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        default=datetime.now,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )


class TaskStep(Base):
    __tablename__ = "task_steps"
    __table_args__ = (
        UniqueConstraint(
            "task_id",
            "order_index",
            name="uq_task_step_order",
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    task_id: Mapped[str] = mapped_column(
        ForeignKey("tasks.id", ondelete="CASCADE"),
        nullable=False,
    )
    step_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="Ожидает",
    )
    order_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
    )
    time: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )
    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )
    detail: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
    )
    tone: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )


class Map(Base):
    __tablename__ = "maps"

    id: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )
    floor: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )
    image_url: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )


class TaskIdCounter(Base):
    __tablename__ = "task_id_counters"

    name: Mapped[str] = mapped_column(
        String(50),
        primary_key=True,
    )
    value: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )