from pathlib import Path
from secrets import token_urlsafe

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from database import get_db
from main import app
from models import Base, User
from services import security
from services.task_ids import initialize_task_counter


TEST_ADMIN_PASSWORD = "local-test-admin-password"


@pytest_asyncio.fixture
async def test_engine(tmp_path: Path):
    """Create an isolated SQLite database for each test."""
    database_path = (tmp_path / "test.db").as_posix()
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{database_path}",
        connect_args={"check_same_thread": False, "timeout": 10},
    )

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    yield engine

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.drop_all)
    await engine.dispose()


@pytest_asyncio.fixture
async def test_session_factory(test_engine):
    session_factory = async_sessionmaker(
        bind=test_engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )
    async with session_factory() as session:
        await initialize_task_counter(session)
        await session.commit()
    return session_factory


@pytest_asyncio.fixture
async def db_session(test_session_factory):
    async with test_session_factory() as session:
        yield session


@pytest_asyncio.fixture
async def client(test_session_factory, monkeypatch):
    monkeypatch.setattr(security, "SECRET_KEY", token_urlsafe(32))

    async def override_get_db():
        async with test_session_factory() as session:
            yield session

    previous_override = app.dependency_overrides.get(get_db)
    app.dependency_overrides[get_db] = override_get_db

    transport = ASGITransport(app=app)

    try:
        async with AsyncClient(
            transport=transport,
            base_url="http://test",
        ) as test_client:
            yield test_client
    finally:
        if previous_override is None:
            app.dependency_overrides.pop(get_db, None)
        else:
            app.dependency_overrides[get_db] = previous_override


@pytest.fixture(scope="session")
def admin_password_hash():
    return security.hash_password(TEST_ADMIN_PASSWORD)


@pytest_asyncio.fixture
async def admin_user(db_session, admin_password_hash):
    user = User(
        username="qa-admin",
        role="Администратор",
        hashed_password=admin_password_hash,
    )
    db_session.add(user)
    await db_session.commit()
    return user


@pytest_asyncio.fixture
async def admin_headers(client, admin_user):
    response = await client.post(
        "/api/login",
        json={"login": admin_user.username, "password": TEST_ADMIN_PASSWORD},
    )
    assert response.status_code == 200
    login = response.json()
    assert login["user"] == admin_user.username
    assert login["role"] == admin_user.role
    return {"Authorization": f"Bearer {login['token']}"}
