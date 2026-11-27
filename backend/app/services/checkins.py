from __future__ import annotations

from uuid import uuid4

from sqlalchemy import exists, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.deps import CurrentUser
from app.errors import AppError
from app.locks import get_write_lock
from app.models import CheckIn, Participant, StageEntry
from app.schemas import (
    CheckInCreate,
    CheckInInfo,
    CheckInOut,
    LookupOut,
    ParticipantBrief,
    StageInfo,
    UserBrief,
)
from app.services.audit import add_audit
from app.timeutils import utcnow_iso


def parse_qr_token(value: str) -> str:
    value = value.strip()
    if not value.startswith("GCK1:"):
        raise AppError("INVALID_QR_FORMAT", 400, "无效二维码，请使用系统生成的码")
    token = value[5:].strip()
    if not token:
        raise AppError("INVALID_QR_FORMAT", 400, "无效二维码，请使用系统生成的码")
    return token


async def _position_for(db: AsyncSession, entry: StageEntry) -> int | None:
    if entry.status != "waiting":
        return None
    before = await db.scalar(
        select(func.count())
        .select_from(StageEntry)
        .where(
            StageEntry.status == "waiting",
            StageEntry.queue_no < entry.queue_no,
        )
    )
    return int(before or 0) + 1


async def lookup(
    db: AsyncSession,
    *,
    qr_token: str | None,
    code: str | None,
) -> LookupOut:
    if qr_token:
        participant = await db.scalar(
            select(Participant).where(Participant.qr_token == parse_qr_token(qr_token))
        )
    elif code:
        participant = await db.scalar(
            select(Participant).where(Participant.code == code)
        )
    else:
        raise AppError("VALIDATION_ERROR", 422, "请提供二维码或编号")

    if not participant:
        raise AppError("PARTICIPANT_NOT_FOUND", 404, "找不到该参与者")

    check_in = await db.scalar(
        select(CheckIn)
        .options(selectinload(CheckIn.operator))
        .where(CheckIn.participant_id == participant.id)
    )
    stage_entry = await db.scalar(
        select(StageEntry).where(StageEntry.participant_id == participant.id)
    )

    stage = None
    if stage_entry:
        stage = StageInfo(
            status=stage_entry.status,
            position=await _position_for(db, stage_entry),
            queue_no=stage_entry.queue_no,
        )

    return LookupOut(
        participant=ParticipantBrief(
            id=participant.id,
            code=participant.code,
            name=participant.name,
        ),
        checked_in=check_in is not None,
        check_in=(
            CheckInInfo(
                checked_in_at=check_in.checked_in_at,
                operator_name=check_in.operator.display_name,
            )
            if check_in
            else None
        ),
        stage=stage,
    )


async def check_in(
    db: AsyncSession,
    data: CheckInCreate,
    actor: CurrentUser,
    ip: str | None,
) -> CheckInOut:
    check_in_id = str(uuid4())
    checked_in_at = utcnow_iso()

    async with get_write_lock():
        async with db.begin():
            participant = await db.get(Participant, data.participant_id)
            if not participant:
                raise AppError("PARTICIPANT_NOT_FOUND", 404, "找不到该参与者")

            statement = (
                sqlite_insert(CheckIn)
                .values(
                    id=check_in_id,
                    participant_id=participant.id,
                    checked_in_at=checked_in_at,
                    operator_id=actor.id,
                    source=data.source,
                    note=data.note,
                )
                .on_conflict_do_nothing(index_elements=["participant_id"])
            )
            result = await db.execute(statement)

            if result.rowcount == 0:
                existing = await db.scalar(
                    select(CheckIn)
                    .options(selectinload(CheckIn.operator))
                    .where(CheckIn.participant_id == participant.id)
                )
                raise AppError(
                    "ALREADY_CHECKED_IN",
                    409,
                    "该参与者已经签到",
                    details={
                        "checked_in_at": existing.checked_in_at if existing else None,
                        "operator_name": (
                            existing.operator.display_name
                            if existing and existing.operator
                            else None
                        ),
                    },
                )

            add_audit(
                db,
                actor_id=actor.id,
                action="checkin.create",
                entity_type="participant",
                entity_id=participant.id,
                detail={"source": data.source},
                ip=ip,
            )

    return CheckInOut(
        id=check_in_id,
        participant=ParticipantBrief(
            id=participant.id,
            code=participant.code,
            name=participant.name,
        ),
        checked_in_at=checked_in_at,
        operator=UserBrief(id=actor.id, display_name=actor.display_name),
        source=data.source,
    )