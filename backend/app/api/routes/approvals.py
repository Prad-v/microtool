from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.approvals import ApprovalCreate, ApprovalDecision, ApprovalOut
from app.services import approvals, audit

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


@router.get("", response_model=List[ApprovalOut])
async def list_approvals(db: AsyncSession = Depends(get_db)):
    records = await approvals.list_approvals(db)
    return [
        ApprovalOut(
            id=r.id,
            workflow_run_id=r.workflow_run_id,
            gate_name=r.gate_name,
            required_groups=r.required_groups.split(",") if r.required_groups else [],
            quorum=r.quorum,
            status=r.status,
            requested_at=r.requested_at,
            expires_at=r.expires_at,
            decisions_json=r.decisions_json,
        )
        for r in records
    ]


@router.post("", response_model=ApprovalOut, status_code=status.HTTP_201_CREATED)
async def create_approval(payload: ApprovalCreate, db: AsyncSession = Depends(get_db)):
    record = await approvals.create_approval(
        db,
        workflow_run_id=payload.workflow_run_id,
        gate_name=payload.gate_name,
        required_groups=payload.required_groups,
        quorum=payload.quorum,
        expires_at=payload.expires_at,
    )
    await audit.record_event(
        db,
        actor=None,
        event_type="approval_created",
        entity_type="approval",
        entity_id=str(record.id),
        payload_json={"run_id": str(payload.workflow_run_id)},
    )
    await db.commit()
    await db.refresh(record)
    return ApprovalOut(
        id=record.id,
        workflow_run_id=record.workflow_run_id,
        gate_name=record.gate_name,
        required_groups=record.required_groups.split(",") if record.required_groups else [],
        quorum=record.quorum,
        status=record.status,
        requested_at=record.requested_at,
        expires_at=record.expires_at,
        decisions_json=record.decisions_json,
    )


@router.get("/{approval_id}", response_model=ApprovalOut)
async def get_approval(approval_id: UUID, db: AsyncSession = Depends(get_db)):
    record = await approvals.get_approval(db, approval_id)
    if not record:
        raise HTTPException(status_code=404, detail="Approval not found")
    return ApprovalOut(
        id=record.id,
        workflow_run_id=record.workflow_run_id,
        gate_name=record.gate_name,
        required_groups=record.required_groups.split(",") if record.required_groups else [],
        quorum=record.quorum,
        status=record.status,
        requested_at=record.requested_at,
        expires_at=record.expires_at,
        decisions_json=record.decisions_json,
    )


@router.post("/{approval_id}/decision", response_model=ApprovalOut)
async def decide_approval(
    approval_id: UUID, payload: ApprovalDecision, db: AsyncSession = Depends(get_db)
):
    try:
        record = await approvals.record_decision(
            db, approval_id=approval_id, decision=payload.decision, actor=payload.actor, reason=payload.reason
        )
        await audit.record_event(
            db,
            actor=payload.actor,
            event_type="approval_decided",
            entity_type="approval",
            entity_id=str(approval_id),
            payload_json={"decision": payload.decision, "reason": payload.reason},
        )
        await db.commit()
        await db.refresh(record)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ApprovalOut(
        id=record.id,
        workflow_run_id=record.workflow_run_id,
        gate_name=record.gate_name,
        required_groups=record.required_groups.split(",") if record.required_groups else [],
        quorum=record.quorum,
        status=record.status,
        requested_at=record.requested_at,
        expires_at=record.expires_at,
        decisions_json=record.decisions_json,
    )

