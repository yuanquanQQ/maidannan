from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser, get_current_user
from app.rate_limit import check
from app.realtime import broker
from app.schemas import (
    CallNextOut,
    CompleteOut,
    StageQueueCreate,
    StageQueueOut,
    StageStateOut,
)
from app.services import stage as stage_service

router = APIRouter(prefix="/stage", tags=["stage"])


@router.get("/state", response_model=StageStateOut)
async def get_state(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> StageStateOut:
    state = await stage_service.get_stage_state(db)
    state.version = broker.version
    return state


@router.get("/queue")
async def get_queue(
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> dict:
    return await stage_service.get_stage_queue(db)


@router.post("/queue", response_model=StageQueueOut, status_code=201)
async def add_to_queue(
    payload: StageQueueCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> StageQueueOut:
    check(f"stage-queue:{user.id}", 60)
    return await stage_service.queue_entry(
        db,
        payload.participant_id,
        user,
        request.client.host if request.client else None,
    )


@router.post("/call-next", response_model=CallNextOut)
async def call_next(
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> CallNextOut:
    check(f"stage-call:{user.id}", 60)
    return await stage_service.call_next(
        db,
        user,
        request.client.host if request.client else None,
    )


@router.post("/entries/{entry_id}/complete", response_model=CompleteOut)
async def complete_entry(
    entry_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> CompleteOut:
    check(f"stage-complete:{user.id}", 60)
    return await stage_service.complete_entry(
        db,
        entry_id,
        user,
        request.client.host if request.client else None,
    )