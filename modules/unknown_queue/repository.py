from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from infrastructure.database.models import UnknownQueue


async def list_unknown_queue_records(db: AsyncSession) -> list[UnknownQueue]:
    query = (
        select(UnknownQueue)
        .where(UnknownQueue.resolved_at.is_(None))
        .order_by(UnknownQueue.last_seen_at.desc())
    )
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_unknown_queue_record(db: AsyncSession, queue_id: int) -> UnknownQueue | None:
    query = select(UnknownQueue).where(
        UnknownQueue.id == queue_id,
        UnknownQueue.resolved_at.is_(None),
    )
    result = await db.execute(query)
    return result.scalar_one_or_none()
