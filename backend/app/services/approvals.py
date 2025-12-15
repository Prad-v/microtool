from datetime import datetime
from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Approval


async def create_approval(
    session: AsyncSession,
    *,
    workflow_run_id: UUID,
    gate_name: str,
    required_groups: list[str],
    quorum: int,
    expires_at: datetime | None,
) -> Approval:
    record = Approval(
        workflow_run_id=workflow_run_id,
        gate_name=gate_name,
        required_groups=",".join(required_groups) if required_groups else "",
        quorum=quorum,
        expires_at=expires_at,
        status="pending",
        decisions_json={"decisions": []},
    )
    session.add(record)
    await session.flush()
    return record


async def list_approvals(session: AsyncSession) -> Iterable[Approval]:
    result = await session.execute(select(Approval).order_by(Approval.requested_at.desc()))
    return result.scalars().all()


async def get_approval(session: AsyncSession, approval_id: UUID) -> Optional[Approval]:
    return await session.get(Approval, approval_id)


async def record_decision(
    session: AsyncSession, *, approval_id: UUID, decision: str, actor: str | None, reason: str | None
) -> Approval:
    record = await get_approval(session, approval_id)
    if not record:
        raise ValueError("Approval not found")
    decisions = record.decisions_json or {"decisions": []}
    decisions["decisions"].append(
        {"decision": decision, "actor": actor, "reason": reason, "ts": datetime.utcnow().isoformat()}
    )
    record.decisions_json = decisions
    # simple status update
    if decision == "approve":
        record.status = "approved"
    elif decision == "reject":
        record.status = "rejected"
    elif decision == "break_glass":
        record.status = "break_glass"
    await session.flush()
    return record

