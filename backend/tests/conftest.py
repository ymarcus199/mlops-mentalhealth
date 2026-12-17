"""Pytest test configuration, fixtures, and in-memory test database."""

from __future__ import annotations

import os
from collections.abc import AsyncGenerator

# Configure test environment variables before importing app
os.environ["TESTING"] = "1"
os.environ["ENVIRONMENT"] = "development"
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///:memory:"
os.environ["JWT_SECRET"] = "test-jwt-secret-key-32-chars-long-minimum!!"
# Base64 32-byte Fernet key for testing
os.environ["ENCRYPTION_KEY"] = "cwR9V4k7yM1Xv5p0uL8qZ3bN2jA6dF9hG1eT4rY7uI0="

from datetime import UTC

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings
from app.db import Base
from app.deps import get_db
from app.main import app
from app.models.user import User
from app.routers.chat import limiter as chat_limiter
from app.security import create_access_token, hash_password
from app.services.encryption import init_encryption

# Clear settings cache so test env vars take effect
get_settings.cache_clear()
test_settings = get_settings()
init_encryption(test_settings.encryption_key)

# Disable limiters globally for unit tests so full-suite /api/chat/message
# calls don't hit 429; test_rate_limit.py tests auth rate limiting explicitly.
app.state.limiter.enabled = False
chat_limiter.enabled = False

test_engine = create_async_engine(
    test_settings.database_url,
    echo=False,
    future=True,
)

test_session_factory = async_sessionmaker(
    test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(scope="session", autouse=True)
def setup_encryption() -> None:
    """Ensure encryption is initialized for test session."""
    init_encryption(test_settings.encryption_key)


@pytest.fixture(autouse=True)
async def prepare_database() -> AsyncGenerator[None, None]:
    """Create all database tables for each test and drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a database session bound to the in-memory test engine."""
    async with test_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Async HTTP test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac


@pytest.fixture
async def registered_user() -> dict[str, str]:
    """Create and return credentials/auth headers for a primary user."""
    import uuid
    from datetime import datetime

    user_id = str(uuid.uuid4())
    email = f"student1_{user_id[:8]}@example.com"
    user = User(
        id=user_id,
        email=email,
        password_hash=hash_password("Password123!"),
        is_guest=False,
        language="en",
        created_at=datetime.now(UTC),
    )
    async with test_session_factory() as session:
        session.add(user)
        await session.commit()

    token = create_access_token(user_id)
    return {
        "email": email,
        "user_id": user_id,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture
async def second_user() -> dict[str, str]:
    """Create and return credentials/auth headers for a second user (for isolation testing)."""
    import uuid
    from datetime import datetime

    user_id = str(uuid.uuid4())
    email = f"student2_{user_id[:8]}@example.com"
    user = User(
        id=user_id,
        email=email,
        password_hash=hash_password("Password456!"),
        is_guest=False,
        language="hi",
        created_at=datetime.now(UTC),
    )
    async with test_session_factory() as session:
        session.add(user)
        await session.commit()

    token = create_access_token(user_id)
    return {
        "email": email,
        "user_id": user_id,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }


@pytest.fixture
async def guest_user() -> dict[str, str]:
    """Create and return credentials/auth headers for a guest user."""
    import uuid
    from datetime import datetime

    user_id = str(uuid.uuid4())
    user = User(
        id=user_id,
        email=None,
        password_hash=None,
        is_guest=True,
        language="kn",
        created_at=datetime.now(UTC),
    )
    async with test_session_factory() as session:
        session.add(user)
        await session.commit()

    token = create_access_token(user_id)
    return {
        "user_id": user_id,
        "token": token,
        "headers": {"Authorization": f"Bearer {token}"},
    }
