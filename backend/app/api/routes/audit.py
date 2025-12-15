from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.audit import AuditEventOut
from app.services import audit

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("", response_model=List[AuditEventOut])
async def list_audit(db: AsyncSession = Depends(get_db)) -> list[AuditEventOut]:
    events = await audit.list_events(db)
    return [
        AuditEventOut(
            id=e.id,
            ts=e.ts,
            actor=e.actor,
            event_type=e.event_type,
            entity_type=e.entity_type,
            entity_id=e.entity_id,
            payload_json=e.payload_json,
        )
        for e in events
    ]

