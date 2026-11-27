from __future__ import annotations

import asyncio
import secrets
from datetime import timedelta
from uuid import uuid4

from sqlalchemy import func, select

from app.config import get_settings
from app.db import SessionLocal
from app.models import CheckIn, Participant, StageEntry, User
from app.security import hash_password
from app.timeutils import iso, utcnow

settings = get_settings()

PARTICIPANT_NAMES = [
    "张三",
    "李四",
    "王五",
    "赵六",
    "陈七",
    "周八",
    "吴九",
    "郑十",
    "孙晓明",
    "刘思远",
    "林雨桐",
    "黄子涵",
    "何嘉怡",
    "高宇航",
    "罗欣妍",
    "梁俊杰",
    "宋佳琪",
    "唐博文",
    "许梦瑶",
    "邓浩然",
    "冯诗涵",
    "曹一鸣",
    "彭若曦",
    "曾子轩",
    "萧雅静",
    "田睿",
    "董欣然",
    "袁泽宇",
    "潘悦",
    "测试同学",
]


async def seed() -> None:
    async with SessionLocal() as db:
        async with db.begin():
            users = {
                settings.ADMIN_USERNAME.lower(): User(
                    id=str(uuid4()),
                    username=settings.ADMIN_USERNAME.lower(),
                    password_hash=hash_password(settings.ADMIN_PASSWORD),
                    display_name="管理员",
                    role="admin",
                    is_active=True,
                    created_at=iso(utcnow()),
                    updated_at=iso(utcnow()),
                ),
                "entry01": User(
                    id=str(uuid4()),
                    username="entry01",
                    password_hash=hash_password(settings.STAFF_PASSWORD),
                    display_name="入口工作人员",
                    role="staff",
                    is_active=True,
                    created_at=iso(utcnow()),
                    updated_at=iso(utcnow()),
                ),
                "stage01": User(
                    id=str(uuid4()),
                    username="stage01",
                    password_hash=hash_password(settings.STAFF_PASSWORD),
                    display_name="舞台工作人员",
                    role="staff",
                    is_active=True,
                    created_at=iso(utcnow()),
                    updated_at=iso(utcnow()),
                ),
            }

            for username, user in users.items():
                exists = await db.scalar(select(User.id).where(User.username == username))
                if exists:
                    continue
                db.add(user)
            await db.flush()

            admin = await db.scalar(
                select(User).where(User.username == settings.ADMIN_USERNAME.lower())
            )
            if not admin:
                raise RuntimeError("admin user seed failed")

            participant_count = await db.scalar(
                select(func.count()).select_from(Participant)
            )
            created_participants = 0
            if not participant_count:
                participants: list[Participant] = []
                now = utcnow()
                for index, name in enumerate(PARTICIPANT_NAMES, start=1):
                    participant = Participant(
                        id=str(uuid4()),
                        seq_no=index,
                        code=f"G2026-{index:04d}",
                        name=name,
                        email=f"grad{index:02d}@example.com",
                        qr_token=secrets.token_urlsafe(24),
                        created_at=iso(now),
                        updated_at=iso(now),
                    )
                    db.add(participant)
                    participants.append(participant)
                await db.flush()
                created_participants = len(participants)

                if settings.SEED_DEMO_STATE:
                    now = utcnow()
                    # First 12 are checked in.
                    for participant in participants[:12]:
                        db.add(
                            CheckIn(
                                id=str(uuid4()),
                                participant_id=participant.id,
                                checked_in_at=iso(now - timedelta(minutes=20 - participants.index(participant))),
                                operator_id=admin.id,
                                source="manual",
                            )
                        )
                    await db.flush()

                    # Three completed, five waiting, one on stage.
                    for index, participant in enumerate(participants[:3], start=1):
                        db.add(
                            StageEntry(
                                id=str(uuid4()),
                                participant_id=participant.id,
                                status="completed",
                                queued_at=iso(now - timedelta(minutes=30 - index)),
                                called_at=iso(now - timedelta(minutes=25 - index)),
                                completed_at=iso(now - timedelta(minutes=20 - index)),
                                added_by=admin.id,
                                called_by=admin.id,
                                completed_by=admin.id,
                            )
                        )

                    for index, participant in enumerate(participants[5:10], start=1):
                        db.add(
                            StageEntry(
                                id=str(uuid4()),
                                participant_id=participant.id,
                                status="waiting",
                                queued_at=iso(now - timedelta(minutes=10 - index)),
                                added_by=admin.id,
                            )
                        )

                    on_stage = participants[10]
                    db.add(
                        StageEntry(
                            id=str(uuid4()),
                            participant_id=on_stage.id,
                            status="on_stage",
                            queued_at=iso(now - timedelta(minutes=3)),
                            called_at=iso(now - timedelta(minutes=1)),
                            added_by=admin.id,
                            called_by=admin.id,
                        )
                    )
            await db.flush()

        print(
            "SEED_OK "
            f"users={len(users)} "
            f"participants_created={created_participants} "
            f"demo_state={settings.SEED_DEMO_STATE}"
        )


if __name__ == "__main__":
    asyncio.run(seed())