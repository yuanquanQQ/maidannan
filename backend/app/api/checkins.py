from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_db
from app.deps import CurrentUser, get_current_user
from app.rate_limit import check
from app.schemas import CheckInCreate, CheckInOut
from app.services import checkins as checkin_service

router = APIRouter(prefix="/checkins", tags=["checkins"])


@router.post("", response_model=CheckInOut, status_code=201)
async def create_check_in(
    payload: CheckInCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: CurrentUser = Depends(get_current_user),
) -> CheckInOut:
    check(f"checkin:{user.id}", 120)
    return await checkin_service.check_in(
        db,
        payload,
        user,
        request.client.host if request.client else None,
    )