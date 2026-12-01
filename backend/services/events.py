from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from models import Event


async def create_event(
    db: AsyncSession,
    title: str,
    detail: str,
    tone: str = "info",
) -> Event:
    event = Event(
        time=datetime.now().strftime("%H:%M:%S"),
        title=title,
        detail=detail,
        tone=tone,
    )

    db.add(event)
    await db.flush()

    return event