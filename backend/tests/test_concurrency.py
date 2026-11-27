from __future__ import annotations

import asyncio

import pytest
from sqlalchemy import func, select

from app.models import CheckIn, StageEntry
from tests.conftest import AppContext, create_participant


@pytest.mark.asyncio
async def test_concurrent_checkin_only_one_wins(app_context: AppContext, staff_client):
    participant = await create_participant(app_context.session_factory, seq_no=1)

    async def hit():
        return await staff_client.post(
            "/api/v1/checkins",
            json={"participant_id": participant.id, "source": "manual"},
        )

    results = await asyncio.gather(*[hit() for _ in range(10)])
    assert sum(result.status_code == 201 for result in results) == 1
    assert sum(result.status_code == 409 for result in results) == 9

    async with app_context.session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(CheckIn))
    assert count == 1


@pytest.mark.asyncio
async def test_concurrent_queue_only_one_wins(app_context: AppContext, staff_client):
    participant = await create_participant(app_context.session_factory, seq_no=1)
    checkin = await staff_client.post(
        "/api/v1/checkins",
        json={"participant_id": participant.id, "source": "manual"},
    )
    assert checkin.status_code == 201

    async def hit():
        return await staff_client.post(
            "/api/v1/stage/queue", json={"participant_id": participant.id}
        )

    results = await asyncio.gather(*[hit() for _ in range(10)])
    assert sum(result.status_code == 201 for result in results) == 1
    assert sum(result.status_code == 409 for result in results) == 9

    async with app_context.session_factory() as session:
        count = await session.scalar(select(func.count()).select_from(StageEntry))
    assert count == 1


@pytest.mark.asyncio
async def test_concurrent_call_next_only_one_wins(app_context: AppContext, staff_client):
    participants = []
    for index in range(1, 5):
        participant = await create_participant(
            app_context.session_factory, seq_no=index
        )
        participants.append(participant)
        checkin = await staff_client.post(
            "/api/v1/checkins",
            json={"participant_id": participant.id, "source": "manual"},
        )
        assert checkin.status_code == 201
        queued = await staff_client.post(
            "/api/v1/stage/queue", json={"participant_id": participant.id}
        )
        assert queued.status_code == 201

    async def hit():
        return await staff_client.post("/api/v1/stage/call-next")

    results = await asyncio.gather(*[hit() for _ in range(5)])
    assert sum(result.status_code == 200 for result in results) == 1
    assert sum(result.status_code == 409 for result in results) == 4

    async with app_context.session_factory() as session:
        on_stage = await session.scalar(
            select(func.count())
            .select_from(StageEntry)
            .where(StageEntry.status == "on_stage")
        )
    assert on_stage == 1