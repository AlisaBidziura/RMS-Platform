from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_db
from dependencies import FAKE_TOKEN
from models import User
from schemas import LoginRequest, LoginResponse


router = APIRouter(tags=["Авторизация"])


@router.post("/api/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    user = await db.scalar(
        select(User).where(User.username == payload.login)
    )

    if not user:
        user = User(
            username=payload.login,
            role="Диспетчер",
            hashed_password="",
        )
        db.add(user)
        await db.commit()

    return LoginResponse(
        user=user.username,
        role=user.role,
        token=FAKE_TOKEN,
    )