from typing import Iterable

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditEvent


async def record_event(
    session: AsyncSession,
    *,
    actor: str | None,
    event_type: str,
    entity_type: str,
    entity_id: str,
    payload_json: dict | None = None,
) -> AuditEvent:
    event = AuditEvent(
        actor=actor,
        event_type=event_type,
        entity_type=entity_type,
        entity_id=entity_id,
        payload_json=payload_json,
    )
    session.add(event)
    await session.flush()
    return event


async def list_events(session: AsyncSession) -> Iterable[AuditEvent]:
    result = await session.execute(select(AuditEvent).order_by(AuditEvent.ts.desc()))
    return result.scalars().all()

