from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from models import Event


def format_event_time() -> str:
    return datetime.now().strftime("%H:%M:%S")


async def create_event(
    db: AsyncSession,
    title: str,
    detail: str,
    tone: str = "info",
) -> Event:
    event = Event(
        time=format_event_time(),
        title=title,
        detail=detail,
        tone=tone,
    )

    db.add(event)
    await db.flush()

    return event