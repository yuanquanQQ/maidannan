from __future__ import annotations

import pytest
from sqlalchemy import func, select

from app.models import CheckIn, StageEntry
from tests.conftest import AppContext, create_participant


@pytest.mark.asyncio
async def test_auth_and_rbac(admin_client, staff_client):
    me = await admin_client.get("/api/v1/auth/me")
    assert me.status_code == 200
    assert me.json()["role"] == "admin"

    forbidden = await staff_client.get("/api/v1/participants")
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "FORBIDDEN"

    unauthorized = await admin_client.post("/api/v1/auth/logout")
    assert unauthorized.status_code == 204
    after_logout = await admin_client.get("/api/v1/auth/me")
    assert after_logout.status_code == 401


@pytest.mark.asyncio
async def test_participant_create_search_filter(admin_client, app_context: AppContext):
    response = await admin_client.post(
        "/api/v1/participants",
        json={"name": "测试新增", "email": "new@example.com", "code": "G2026-9001"},
    )
    assert response.status_code == 201, response.text
    created = response.json()
    assert created["code"] == "G2026-9001"
    assert created["checked_in"] is False

    duplicate = await admin_client.post(
        "/api/v1/participants",
        json={"name": "重复", "email": "dup@example.com", "code": "G2026-9001"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "PARTICIPANT_CODE_EXISTS"

    search = await admin_client.get("/api/v1/participants", params={"q": "9001"})
    assert search.status_code == 200
    assert search.json()["total"] == 1

    filtered = await admin_client.get(
        "/api/v1/participants", params={"status": "not_checked_in"}
    )
    assert filtered.status_code == 200
    assert all(item["checked_in"] is False for item in filtered.json()["items"])


@pytest.mark.asyncio
async def test_checkin_lookup_duplicate(admin_client, staff_client, app_context: AppContext):
    participant = await create_participant(app_context.session_factory, seq_no=1)

    lookup = await staff_client.post(
        "/api/v1/participants/lookup", json={"code": participant.code}
    )
    assert lookup.status_code == 200
    assert lookup.json()["checked_in"] is False

    checkin = await staff_client.post(
        "/api/v1/checkins",
        json={"participant_id": participant.id, "source": "manual"},
    )
    assert checkin.status_code == 201, checkin.text
    assert checkin.json()["participant"]["code"] == participant.code

    duplicate = await staff_client.post(
        "/api/v1/checkins",
        json={"participant_id": participant.id, "source": "manual"},
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "ALREADY_CHECKED_IN"

    async with app_context.session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(CheckIn))
    assert count == 1


@pytest.mark.asyncio
async def test_stage_requires_checkin_and_fifo(admin_client, staff_client, app_context: AppContext):
    p1 = await create_participant(app_context.session_factory, seq_no=1)
    p2 = await create_participant(app_context.session_factory, seq_no=2)

    not_checked = await staff_client.post(
        "/api/v1/stage/queue", json={"participant_id": p1.id}
    )
    assert not_checked.status_code == 409
    assert not_checked.json()["error"]["code"] == "NOT_CHECKED_IN"

    for participant in (p1, p2):
        response = await staff_client.post(
            "/api/v1/checkins",
            json={"participant_id": participant.id, "source": "manual"},
        )
        assert response.status_code == 201

    q1 = await staff_client.post("/api/v1/stage/queue", json={"participant_id": p1.id})
    q2 = await staff_client.post("/api/v1/stage/queue", json={"participant_id": p2.id})
    assert q1.status_code == 201
    assert q2.status_code == 201
    assert q1.json()["entry"]["queue_no"] < q2.json()["entry"]["queue_no"]

    duplicate = await staff_client.post(
        "/api/v1/stage/queue", json={"participant_id": p1.id}
    )
    assert duplicate.status_code == 409
    assert duplicate.json()["error"]["code"] == "ALREADY_QUEUED"

    first = await staff_client.post("/api/v1/stage/call-next")
    assert first.status_code == 200
    assert first.json()["current"]["participant"]["code"] == p1.code

    busy = await staff_client.post("/api/v1/stage/call-next")
    assert busy.status_code == 409
    assert busy.json()["error"]["code"] == "STAGE_BUSY"

    completed = await staff_client.post(
        f"/api/v1/stage/entries/{first.json()['current']['entry_id']}/complete"
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "completed"

    second = await staff_client.post("/api/v1/stage/call-next")
    assert second.status_code == 200
    assert second.json()["current"]["participant"]["code"] == p2.code

    async with app_context.session_factory() as session:
        on_stage = await session.scalar(
            select(func.count())
            .select_from(StageEntry)
            .where(StageEntry.status == "on_stage")
        )
    assert on_stage == 1