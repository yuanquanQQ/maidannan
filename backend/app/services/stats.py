from __future__ import annotations

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.schemas import StatsOut
from app.timeutils import utcnow_iso

DASHBOARD_SQL = """
SELECT
  (SELECT COUNT(*) FROM participants) AS total,
  (SELECT COUNT(*) FROM check_ins) AS checked_in,
  (SELECT COUNT(*) FROM participants) - (SELECT COUNT(*) FROM check_ins) AS not_checked_in,
  (SELECT COUNT(*) FROM stage_entries WHERE status = 'waiting') AS waiting,
  (SELECT COUNT(*) FROM stage_entries WHERE status = 'on_stage') AS on_stage,
  (SELECT COUNT(*) FROM stage_entries WHERE status = 'completed') AS completed
"""


async def dashboard(db: AsyncSession) -> StatsOut:
    row = (await db.execute(text(DASHBOARD_SQL))).mappings().one()
    return StatsOut(
        total=int(row["total"] or 0),
        checked_in=int(row["checked_in"] or 0),
        not_checked_in=int(row["not_checked_in"] or 0),
        waiting=int(row["waiting"] or 0),
        on_stage=int(row["on_stage"] or 0),
        completed=int(row["completed"] or 0),
        as_of=utcnow_iso(),
    )