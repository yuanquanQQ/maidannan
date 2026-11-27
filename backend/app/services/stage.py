from __future__ import annotations

import logging
from uuid import uuid4

from sqlalchemy import exists, func, select, update
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import CurrentUser
from app.errors import AppError
from app.locks import get_write_lock
from app.models import CheckIn, StageEntry
from app.realtime import broker
from app.schemas import (
    CallNextOut,
    CompleteOut,
    CurrentOnStage,
    ParticipantBrief,
    StageEntryOut,
    StageQueueOut,
    StageStateOut,
)
from app.services.audit import add_audit
from app.timeutils import utcnow_iso

logger = logging.getLogger(__name__)


def _current(entry: StageEntry) -> CurrentOnStage:
    return CurrentOnStage(
        entry_id=entry.id,
        participant=ParticipantBrief(
            id=entry.participant.id,
            code=entry.participant.code,
            name=entry.participant.name,
        ),
        called_at=entry.called_at,
    )


async def _position(db: AsyncSession, entry: StageEntry) -> int | None:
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


async def get_stage_state(db: AsyncSession) -> StageStateOut:
    current = await db.scalar(
        select(StageEntry).where(StageEntry.status == "on_stage")
    )
    waiting_count = await db.scalar(
        select(func.count()).select_from(StageEntry).where(StageEntry.status == "waiting")
    )
    completed_count = await db.scalar(
        select(func.count()).select_from(StageEntry).where(StageEntry.status == "completed")
    )
    return StageStateOut(
        version=0,
        current=_current(current) if current else None,
        waiting_count=int(waiting_count or 0),
        completed_count=int(completed_count or 0),
    )


async def get_stage_queue(db: AsyncSession) -> dict:
    current = await db.scalar(
        select(StageEntry).where(StageEntry.status == "on_stage")
    )
    waiting = (
        await db.scalars(
            select(StageEntry)
            .where(StageEntry.status == "waiting")
            .order_by(StageEntry.queue_no.asc())
            .limit(50)
        )
    ).all()
    waiting_count = await db.scalar(
        select(func.count()).select_from(StageEntry).where(StageEntry.status == "waiting")
    )
    completed_count = await db.scalar(
        select(func.count()).select_from(StageEntry).where(StageEntry.status == "completed")
    )
    return {
        "version": broker.version,
        "current": _current(current).model_dump() if current else None,
        "waiting": [
            {
                "entry": StageEntryOut(
                    id=entry.id,
                    queue_no=entry.queue_no,
                    status=entry.status,
                    position=index + 1,
                    queued_at=entry.queued_at,
                    called_at=entry.called_at,
                    completed_at=entry.completed_at,
                ).model_dump(),
                "participant": ParticipantBrief(
                    id=entry.participant.id,
                    code=entry.participant.code,
                    name=entry.participant.name,
                ).model_dump(),
            }
            for index, entry in enumerate(waiting)
        ],
        "waiting_count": int(waiting_count or 0),
        "completed_count": int(completed_count or 0),
    }


async def _publish_state(db: AsyncSession) -> None:
    try:
        state = await get_stage_state(db)
        await broker.publish(state)
    except Exception:
        logger.exception("failed to publish stage update")


async def queue_entry(
    db: AsyncSession,
    participant_id: str,
    actor: CurrentUser,
    ip: str | None,
) -> StageQueueOut:
    async with get_write_lock():
        async with db.begin():
            checked = await db.scalar(
                select(exists().where(CheckIn.participant_id == participant_id))
            )
            if not checked:
                raise AppError("NOT_CHECKED_IN", 409, "请先完成签到")

            statement = (
                sqlite_insert(StageEntry)
                .values(
                    id=str(uuid4()),
                    participant_id=participant_id,
                    status="waiting",
                    queued_at=utcnow_iso(),
                    added_by=actor.id,
                )
                .on_conflict_do_nothing(index_elements=["participant_id"])
            )
            result = await db.execute(statement)

            if result.rowcount == 0:
                existing = await db.scalar(
                    select(StageEntry).where(StageEntry.participant_id == participant_id)
                )
                if existing and existing.status == "completed":
                    raise AppError("ALREADY_COMPLETED", 409, "该参与者已完成上台")
                if existing and existing.status == "on_stage":
                    raise AppError("ALREADY_ON_STAGE", 409, "该参与者正在上台")
                position = await _position(db, existing) if existing else None
                raise AppError(
                    "ALREADY_QUEUED",
                    409,
                    "该参与者已在等候队列",
                    details={"position": position},
                )

            entry = await db.scalar(
                select(StageEntry).where(StageEntry.participant_id == participant_id)
            )
            if not entry:
                raise AppError("INTERNAL_ERROR", 500, "加入队列失败，请重试")

            add_audit(
                db,
                actor_id=actor.id,
                action="stage.queue",
                entity_type="stage_entry",
                entity_id=entry.id,
                detail={"queue_no": entry.queue_no},
                ip=ip,
            )

    await _publish_state(db)

    return StageQueueOut(
        entry=StageEntryOut(
            id=entry.id,
            queue_no=entry.queue_no,
            status=entry.status,
            position=await _position(db, entry),
            queued_at=entry.queued_at,
            called_at=entry.called_at,
            completed_at=entry.completed_at,
        ),
        participant=ParticipantBrief(
            id=entry.participant.id,
            code=entry.participant.code,
            name=entry.participant.name,
        ),
    )


async def call_next(
    db: AsyncSession,
    actor: CurrentUser,
    ip: str | None,
) -> CallNextOut:
    async with get_write_lock():
        async with db.begin():
            current = await db.scalar(
                select(StageEntry).where(StageEntry.status == "on_stage")
            )
            if current:
                raise AppError(
                    "STAGE_BUSY",
                    409,
                    "当前已有人在上台，请先确认完成",
                    details={"current": _current(current).model_dump()},
                )

            next_entry = await db.scalar(
                select(StageEntry)
                .where(StageEntry.status == "waiting")
                .order_by(StageEntry.queue_no.asc())
                .limit(1)
            )
            if not next_entry:
                raise AppError("QUEUE_EMPTY", 409, "等候队列为空")

            next_entry.status = "on_stage"
            next_entry.called_at = utcnow_iso()
            next_entry.called_by = actor.id

            add_audit(
                db,
                actor_id=actor.id,
                action="stage.call_next",
                entity_type="stage_entry",
                entity_id=next_entry.id,
                detail={"queue_no": next_entry.queue_no},
                ip=ip,
            )

    await _publish_state(db)
    waiting_count = await db.scalar(
        select(func.count()).select_from(StageEntry).where(StageEntry.status == "waiting")
    )
    return CallNextOut(
        current=_current(next_entry),
        waiting_count=int(waiting_count or 0),
    )


async def complete_entry(
    db: AsyncSession,
    entry_id: str,
    actor: CurrentUser,
    ip: str | None,
) -> CompleteOut:
    completed_at = utcnow_iso()

    async with get_write_lock():
        async with db.begin():
            result = await db.execute(
                update(StageEntry)
                .where(
                    StageEntry.id == entry_id,
                    StageEntry.status == "on_stage",
                )
                .values(
                    status="completed",
                    completed_at=completed_at,
                    completed_by=actor.id,
                )
            )
            if result.rowcount == 0:
                entry = await db.scalar(
                    select(StageEntry).where(StageEntry.id == entry_id)
                )
                if not entry:
                    raise AppError("STAGE_ENTRY_NOT_FOUND", 404, "找不到舞台记录")
                if entry.status == "completed":
                    return CompleteOut(
                        entry_id=entry.id,
                        status=entry.status,
                        completed_at=entry.completed_at,
                        participant=ParticipantBrief(
                            id=entry.participant.id,
                            code=entry.participant.code,
                            name=entry.participant.name,
                        ),
                    )
                raise AppError("NOT_ON_STAGE", 409, "该参与者当前不在台上")

            entry = await db.scalar(
                select(StageEntry).where(StageEntry.id == entry_id)
            )
            add_audit(
                db,
                actor_id=actor.id,
                action="stage.complete",
                entity_type="stage_entry",
                entity_id=entry_id,
                detail={"queue_no": entry.queue_no if entry else None},
                ip=ip,
            )

    await _publish_state(db)
    if not entry:
        raise AppError("STAGE_ENTRY_NOT_FOUND", 404, "找不到舞台记录")
    return CompleteOut(
        entry_id=entry.id,
        status=entry.status,
        completed_at=entry.completed_at,
        participant=ParticipantBrief(
            id=entry.participant.id,
            code=entry.participant.code,
            name=entry.participant.name,
        ),
    )