from __future__ import annotations

from typing import Literal

from fastapi import APIRouter, Depends, Query, Request, Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser, get_current_user, require_role
from app.errors import AppError
from app.models import Participant
from app.rate_limit import check
from app.schemas import (
    LookupOut,
    LookupRequest,
    ParticipantCreate,
    ParticipantListOut,
    ParticipantOut,
    ParticipantUpdate,
)
from app.services import checkins as checkin_service
from app.services import participants as participant_service

router = APIRouter(prefix="/participants", tags=["participants"])

StatusFilter = Literal[
    "not_checked_in",
    "checked_in",
    "waiting",
    "on_stage",
    "completed",
]


@router.get("", response_model=ParticipantListOut)
async def list_participants(
    q: str | None = Query(default=None, max_length=100),
    status: StatusFilter | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_role("admin")),
) -> ParticipantListOut:
    items, total = await participant_service.list_participants(
        db, q=q, status=status, page=page, page_size=page_size
    )
    return ParticipantListOut(items=items, total=total, page=page, page_size=page_size)


@router.post("", response_model=ParticipantOut, status_code=201)
async def create_participant(
    payload: ParticipantCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role("admin")),
) -> ParticipantOut:
    return await participant_service.create_participant(
        db,
        payload,
        user,
        request.client.host if request.client else None,
    )


@router.post("/lookup", response_model=LookupOut)
async def lookup_participant(
    payload: LookupRequest,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> LookupOut:
    check(f"lookup:{user.id}", 120)
    return await checkin_service.lookup(
        db, qr_token=payload.qr_token, code=payload.code
    )


@router.get("/{participant_id}", response_model=ParticipantOut)
async def get_participant(
    participant_id: str,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(require_role("admin")),
) -> ParticipantOut:
    return await participant_service.get_participant_detail(db, participant_id)


@router.patch("/{participant_id}", response_model=ParticipantOut)
async def update_participant(
    participant_id: str,
    payload: ParticipantUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(require_role("admin")),
) -> ParticipantOut:
    return await participant_service.update_participant(
        db,
        participant_id,
        payload,
        user,
        request.client.host if request.client else None,
    )


@router.get("/{participant_id}/qr.png")
async def get_qr_png(
    participant_id: str,
    db: AsyncSession = Depends(get_db),
    _user: CurrentUser = Depends(get_current_user),
) -> Response:
    participant = await db.get(Participant, participant_id)
    if not participant:
        raise AppError("PARTICIPANT_NOT_FOUND", 404, "找不到该参与者")
    return Response(
        content=participant_service.make_qr_png(participant),
        media_type="image/png",
        headers={"Cache-Control": "private, no-store"},
    )