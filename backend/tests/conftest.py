from __future__ import annotations

from dataclasses import dataclass
from uuid import uuid4

import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.db import get_db
from app.deps import get_auth_db
from app.main import app
from app.models import Base, User
from app.rate_limit import reset as reset_rate_limit
from app.security import hash_password
from app.timeutils import utcnow_iso


@dataclass
class AppContext:
    client: AsyncClient
    session_factory: async_sessionmaker[AsyncSession]
    admin_id: str
    staff_id: str


@pytest_asyncio.fixture
async def app_context(tmp_path) -> AppContext:
    reset_rate_limit()
    db_path = tmp_path / "test.db"
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{db_path.as_posix()}",
        connect_args={"timeout": 10},
    )

    @event.listens_for(engine.sync_engine, "connect")
    def _pragmas(dbapi_connection, _record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA busy_timeout=10000")
        cursor.close()

    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)

    factory = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )

    admin_id = str(uuid4())
    staff_id = str(uuid4())
    now = utcnow_iso()
    async with factory() as session:
        session.add_all(
            [
                User(
                    id=admin_id,
                    username="admin",
                    password_hash=hash_password("Admin@12345"),
                    display_name="管理员",
                    role="admin",
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                ),
                User(
                    id=staff_id,
                    username="entry01",
                    password_hash=hash_password("Staff@12345"),
                    display_name="入口工作人员",
                    role="staff",
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                ),
            ]
        )
        await session.commit()

    async def override_get_db():
        async with factory() as session:
            yield session

    async def override_get_auth_db():
        async with factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_auth_db] = override_get_auth_db

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield AppContext(
            client=client,
            session_factory=factory,
            admin_id=admin_id,
            staff_id=staff_id,
        )

    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def admin_client(app_context: AppContext) -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "admin", "password": "Admin@12345"},
        )
        assert response.status_code == 200, response.text
        yield client


@pytest_asyncio.fixture
async def staff_client(app_context: AppContext) -> AsyncClient:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            "/api/v1/auth/login",
            json={"username": "entry01", "password": "Staff@12345"},
        )
        assert response.status_code == 200, response.text
        yield client


async def create_participant(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    seq_no: int,
    code: str | None = None,
    name: str | None = None,
):
    from app.models import Participant

    now = utcnow_iso()
    participant = Participant(
        id=str(uuid4()),
        seq_no=seq_no,
        code=code or f"G2026-{seq_no:04d}",
        name=name or f"测试{seq_no}",
        email=f"test{seq_no}@example.com",
        qr_token=uuid4().hex + uuid4().hex,
        created_at=now,
        updated_at=now,
    )
    async with session_factory() as session:
        session.add(participant)
        await session.commit()
    return participant