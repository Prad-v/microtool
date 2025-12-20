import asyncio
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.main import app
from app.db.session import Base
from app.api import deps


@pytest.fixture(scope="session")
def event_loop():
    """Create an event loop for the test session."""
    policy = asyncio.get_event_loop_policy()
    loop = policy.new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function")
def db_engine():
    """Create in-memory SQLite engine for tests."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    return engine


@pytest.fixture(scope="function")
def db_session(db_engine, event_loop):
    """Create a synchronous-compatible db session fixture."""
    async_session = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def setup():
        async with db_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        return async_session()

    session = event_loop.run_until_complete(setup())
    yield session

    async def teardown():
        await session.close()
        await db_engine.dispose()

    event_loop.run_until_complete(teardown())


@pytest.fixture(scope="function")
def client(db_session):
    """Create test client with overridden database dependency."""
    async def _get_db_override():
        yield db_session

    app.dependency_overrides[deps.get_db] = _get_db_override
    with TestClient(app) as c:
        yield c
    app.dependency_overrides = {}
