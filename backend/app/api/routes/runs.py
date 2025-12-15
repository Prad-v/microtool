from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.runs import RunCreate, RunOut
from app.services import audit, crud_runs, locks, policy

router = APIRouter(prefix="/api/runs", tags=["runs"])


@router.post("", response_model=RunOut, status_code=status.HTTP_201_CREATED)
async def create_run(payload: RunCreate, db: AsyncSession = Depends(get_db)) -> RunOut:
    try:
        policy.ensure_allowed("run_create", payload.model_dump())
        if payload.lock_key:
            await locks.acquire_lock(db, lock_key=payload.lock_key, holder=None)

        record = await crud_runs.create_run(
            db,
            definition_id=payload.workflow_definition_id,
            version_id=payload.workflow_version_id,
            scope=payload.scope,
            params=payload.params,
            requested_by=None,
        )
        await audit.record_event(
            db,
            actor=None,
            event_type="run_created",
            entity_type="run",
            entity_id=str(record.id),
            payload_json={
                "definition_id": str(payload.workflow_definition_id),
                "version_id": str(payload.workflow_version_id),
                "lock_key": payload.lock_key,
            },
        )
        await db.commit()
        await db.refresh(record)
    except PermissionError as exc:
        await db.rollback()
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return RunOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        workflow_version_id=record.workflow_version_id,
        requested_by=record.requested_by,
        requested_at=record.requested_at,
        scope=record.scope_json,
        params=record.params_json,
        status=record.status,
        temporal_namespace=record.temporal_namespace,
        temporal_workflow_id=record.temporal_workflow_id,
        temporal_run_id=record.temporal_run_id,
    )


@router.post("/{run_id}/cancel", response_model=RunOut)
async def cancel_run(run_id: UUID, db: AsyncSession = Depends(get_db)) -> RunOut:
    record = await crud_runs.update_status(db, run_id=run_id, status="canceled")
    # release lock if present
    if record.scope_json and record.scope_json.get("lock_key"):
        await locks.release_lock(db, lock_key=record.scope_json["lock_key"])
    await audit.record_event(
        db,
        actor=None,
        event_type="run_canceled",
        entity_type="run",
        entity_id=str(run_id),
        payload_json=None,
    )
    await db.commit()
    await db.refresh(record)
    return RunOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        workflow_version_id=record.workflow_version_id,
        requested_by=record.requested_by,
        requested_at=record.requested_at,
        scope=record.scope_json,
        params=record.params_json,
        status=record.status,
        temporal_namespace=record.temporal_namespace,
        temporal_workflow_id=record.temporal_workflow_id,
        temporal_run_id=record.temporal_run_id,
    )


@router.get("/{run_id}/status", response_model=RunOut)
async def get_run_status(run_id: UUID, db: AsyncSession = Depends(get_db)) -> RunOut:
    record = await crud_runs.get_run(db, run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        workflow_version_id=record.workflow_version_id,
        requested_by=record.requested_by,
        requested_at=record.requested_at,
        scope=record.scope_json,
        params=record.params_json,
        status=record.status,
        temporal_namespace=record.temporal_namespace,
        temporal_workflow_id=record.temporal_workflow_id,
        temporal_run_id=record.temporal_run_id,
    )


@router.get("", response_model=List[RunOut])
async def list_runs(db: AsyncSession = Depends(get_db)) -> List[RunOut]:
    records = await crud_runs.list_runs(db)
    return [
        RunOut(
            id=r.id,
            workflow_definition_id=r.workflow_definition_id,
            workflow_version_id=r.workflow_version_id,
            requested_by=r.requested_by,
            requested_at=r.requested_at,
            scope=r.scope_json,
            params=r.params_json,
            status=r.status,
            temporal_namespace=r.temporal_namespace,
            temporal_workflow_id=r.temporal_workflow_id,
            temporal_run_id=r.temporal_run_id,
        )
        for r in records
    ]


@router.get("/{run_id}", response_model=RunOut)
async def get_run(run_id: UUID, db: AsyncSession = Depends(get_db)) -> RunOut:
    record = await crud_runs.get_run(db, run_id)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
    return RunOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        workflow_version_id=record.workflow_version_id,
        requested_by=record.requested_by,
        requested_at=record.requested_at,
        scope=record.scope_json,
        params=record.params_json,
        status=record.status,
        temporal_namespace=record.temporal_namespace,
        temporal_workflow_id=record.temporal_workflow_id,
        temporal_run_id=record.temporal_run_id,
    )

