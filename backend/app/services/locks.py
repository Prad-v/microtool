from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import ScopedLock


async def acquire_lock(session: AsyncSession, *, lock_key: str, holder: str | None) -> ScopedLock:
    existing = await session.execute(select(ScopedLock).where(ScopedLock.lock_key == lock_key))
    if existing.scalar_one_or_none():
        raise ValueError("Lock already held")
    record = ScopedLock(lock_key=lock_key, holder=holder)
    session.add(record)
    await session.flush()
    return record


async def release_lock(session: AsyncSession, *, lock_key: str):
    existing = await session.execute(select(ScopedLock).where(ScopedLock.lock_key == lock_key))
    record = existing.scalar_one_or_none()
    if record:
        await session.delete(record)

