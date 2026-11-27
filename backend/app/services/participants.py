from __future__ import annotations

import io
import secrets
from uuid import uuid4

import qrcode
from qrcode.constants import ERROR_CORRECT_M
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import CurrentUser
from app.errors import AppError
from app.locks import get_write_lock
from app.models import CheckIn, Participant, StageEntry, User
from app.schemas import ParticipantCreate, ParticipantOut, ParticipantUpdate
from app.services.audit import add_audit
from app.timeutils import utcnow_iso


def _participant_out(
    participant: Participant,
    check_in: CheckIn | None,
    operator: User | None,
    stage_entry: StageEntry | None,
) -> ParticipantOut:
    return ParticipantOut(
        id=participant.id,
        code=participant.code,
        name=participant.name,
        email=participant.email,
        checked_in=check_in is not None,
        checked_in_at=check_in.checked_in_at if check_in else None,
        checked_in_by=operator.display_name if operator else None,
        stage_status=stage_entry.status if stage_entry else None,
    )


def _base_query():
    return (
        select(Participant, CheckIn, User, StageEntry)
        .outerjoin(CheckIn, CheckIn.participant_id == Participant.id)
        .outerjoin(User, User.id == CheckIn.operator_id)
        .outerjoin(StageEntry, StageEntry.participant_id == Participant.id)
    )


def _count_query():
    return (
        select(func.count())
        .select_from(Participant)
        .outerjoin(CheckIn, CheckIn.participant_id == Participant.id)
        .outerjoin(StageEntry, StageEntry.participant_id == Participant.id)
    )


async def list_participants(
    db: AsyncSession,
    *,
    q: str | None,
    status: str | None,
    page: int,
    page_size: int,
) -> tuple[list[ParticipantOut], int]:
    conditions = []
    if q:
        escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        conditions.append(
            or_(
                Participant.name.like(pattern, escape="\\"),
                Participant.code.like(pattern, escape="\\"),
                Participant.email.like(pattern, escape="\\"),
            )
        )

    if status == "not_checked_in":
        conditions.append(CheckIn.id.is_(None))
    elif status == "checked_in":
        conditions.append(CheckIn.id.is_not(None))
    elif status == "waiting":
        conditions.append(StageEntry.status == "waiting")
    elif status == "on_stage":
        conditions.append(StageEntry.status == "on_stage")
    elif status == "completed":
        conditions.append(StageEntry.status == "completed")

    total = await db.scalar(_count_query().where(*conditions)) or 0
    rows = (
        await db.execute(
            _base_query()
            .where(*conditions)
            .order_by(Participant.created_at.desc(), Participant.seq_no.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        )
    ).all()

    items = [_participant_out(participant, check_in, operator, stage) for participant, check_in, operator, stage in rows]
    return items, int(total)


async def get_participant_detail(db: AsyncSession, participant_id: str) -> ParticipantOut:
    row = (
        await db.execute(
            _base_query().where(Participant.id == participant_id)
        )
    ).first()
    if not row:
        raise AppError("PARTICIPANT_NOT_FOUND", 404, "找不到该参与者")
    participant, check_in, operator, stage = row
    return _participant_out(participant, check_in, operator, stage)


async def create_participant(
    db: AsyncSession,
    data: ParticipantCreate,
    actor: CurrentUser,
    ip: str | None,
) -> ParticipantOut:
    try:
        async with get_write_lock():
            async with db.begin():
                seq_no = (
                    await db.scalar(select(func.coalesce(func.max(Participant.seq_no), 0)))
                ) + 1
                code = data.code or f"G2026-{seq_no:04d}"

                duplicate = await db.scalar(
                    select(Participant.id).where(Participant.code == code)
                )
                if duplicate:
                    raise AppError("PARTICIPANT_CODE_EXISTS", 409, "编号已被使用")

                participant = Participant(
                    id=str(uuid4()),
                    seq_no=seq_no,
                    code=code,
                    name=data.name,
                    email=str(data.email),
                    qr_token=secrets.token_urlsafe(24),
                    created_at=utcnow_iso(),
                    updated_at=utcnow_iso(),
                )
                db.add(participant)
                await db.flush()
                add_audit(
                    db,
                    actor_id=actor.id,
                    action="participant.create",
                    entity_type="participant",
                    entity_id=participant.id,
                    detail={"code": code, "name": data.name},
                    ip=ip,
                )
    except IntegrityError:
        raise AppError("PARTICIPANT_CODE_EXISTS", 409, "编号已被使用") from None

    return ParticipantOut(
        id=participant.id,
        code=participant.code,
        name=participant.name,
        email=participant.email,
        checked_in=False,
        checked_in_at=None,
        checked_in_by=None,
        stage_status=None,
    )


async def update_participant(
    db: AsyncSession,
    participant_id: str,
    data: ParticipantUpdate,
    actor: CurrentUser,
    ip: str | None,
) -> ParticipantOut:
    try:
        async with get_write_lock():
            async with db.begin():
                participant = await db.get(Participant, participant_id)
                if not participant:
                    raise AppError("PARTICIPANT_NOT_FOUND", 404, "找不到该参与者")

                if data.code is not None and data.code != participant.code:
                    checked = await db.scalar(
                        select(CheckIn.id).where(CheckIn.participant_id == participant_id)
                    )
                    if checked:
                        raise AppError(
                            "PARTICIPANT_LOCKED", 409, "该参与者已签到，编号不可修改"
                        )
                    duplicate = await db.scalar(
                        select(Participant.id).where(
                            Participant.code == data.code,
                            Participant.id != participant_id,
                        )
                    )
                    if duplicate:
                        raise AppError("PARTICIPANT_CODE_EXISTS", 409, "编号已被使用")
                    participant.code = data.code

                if data.name is not None:
                    participant.name = data.name
                if data.email is not None:
                    participant.email = str(data.email)
                participant.updated_at = utcnow_iso()

                add_audit(
                    db,
                    actor_id=actor.id,
                    action="participant.update",
                    entity_type="participant",
                    entity_id=participant.id,
                    detail={
                        "fields": [
                            field
                            for field, value in (
                                ("name", data.name),
                                ("email", data.email),
                                ("code", data.code),
                            )
                            if value is not None
                        ]
                    },
                    ip=ip,
                )
    except IntegrityError:
        raise AppError("PARTICIPANT_CODE_EXISTS", 409, "编号已被使用") from None

    return await get_participant_detail(db, participant_id)


def make_qr_png(participant: Participant) -> bytes:
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(f"GCK1:{participant.qr_token}")
    qr.make(fit=True)
    image = qr.make_image(fill_color="black", back_color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()