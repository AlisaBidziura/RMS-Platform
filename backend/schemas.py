from datetime import datetime
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
)

class LoginRequest(BaseModel):
    login: str = Field(min_length=1)
    password: str = Field(min_length=1)


class LoginResponse(BaseModel):
    user: str
    role: str
    token: str


class RobotResponse(BaseModel):
    id: str
    name: str
    type: str
    model: str
    battery: int
    status: str
    floor: int
    task: str | None

    model_config = ConfigDict(from_attributes=True)

NonEmptyString = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        min_length=1,
        max_length=255,
    ),
]


class TaskCreate(BaseModel):
    title: NonEmptyString
    kind: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=100,
        ),
    ]
    robotId: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
        ),
    ]
    zone: NonEmptyString
    priority: Literal["Обычный", "Высокий"] = "Обычный"


class TaskStatusUpdate(BaseModel):
    status: str


class TaskResponse(BaseModel):
    id: str
    title: str
    kind: str
    robotId: str
    zone: str
    status: str
    priority: str
    time: str

class TaskStepResponse(BaseModel):
    id: int
    task_id: str
    step_type: str
    status: str
    order_index: int
    started_at: datetime | None

    model_config = ConfigDict(from_attributes=True)

class EventResponse(BaseModel):
    id: int
    time: str
    title: str
    detail: str
    tone: str

    model_config = ConfigDict(from_attributes=True)


class MapResponse(BaseModel):
    id: str
    name: str
    floor: int
    image_url: str

    model_config = ConfigDict(from_attributes=True)

class RealtimeUpdate(BaseModel):
    type: str = "update"
    robots: list[dict]
    tasks: list[TaskResponse]