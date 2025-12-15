from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.schedules import ScheduleCreate, ScheduleOut
from app.services import audit, policy, schedules

router = APIRouter(prefix="/api/schedules", tags=["schedules"])


@router.post("", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED)
async def create_schedule(payload: ScheduleCreate, db: AsyncSession = Depends(get_db)):
    try:
        policy.ensure_allowed("schedule_create", payload.model_dump())
        record = await schedules.create_schedule(
            db,
            name=payload.name,
            owner_team=payload.owner_team,
            workflow_definition_id=payload.workflow_definition_id,
            workflow_version_id=payload.workflow_version_id,
            scope=payload.scope,
            params=payload.params,
            type=payload.type,
            start_at=payload.start_at,
            cron_expr=payload.cron_expr,
            interval_seconds=payload.interval_seconds,
            overlap_policy=payload.overlap_policy,
            blackout_policy=payload.blackout_policy,
            created_by=None,
        )
        await audit.record_event(
            db,
            actor=None,
            event_type="schedule_created",
            entity_type="schedule",
            entity_id=str(record.id),
            payload_json={"type": payload.type},
        )
        await db.commit()
        await db.refresh(record)
        return record
    except PermissionError as exc:
        await db.rollback()
        raise HTTPException(status_code=403, detail=str(exc)) from exc


@router.get("", response_model=List[ScheduleOut])
async def list_schedules(db: AsyncSession = Depends(get_db)):
    records = await schedules.list_schedules(db)
    return list(records)


@router.get("/{schedule_id}", response_model=ScheduleOut)
async def get_schedule(schedule_id: UUID, db: AsyncSession = Depends(get_db)):
    record = await schedules.get_schedule(db, schedule_id)
    if not record:
        raise HTTPException(status_code=404, detail="Schedule not found")
    return record


@router.post("/{schedule_id}/pause", response_model=ScheduleOut)
async def pause_schedule(schedule_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        record = await schedules.update_state(db, schedule_id, "paused")
        await audit.record_event(
            db,
            actor=None,
            event_type="schedule_paused",
            entity_type="schedule",
            entity_id=str(schedule_id),
            payload_json=None,
        )
        await db.commit()
        await db.refresh(record)
        return record
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/{schedule_id}/resume", response_model=ScheduleOut)
async def resume_schedule(schedule_id: UUID, db: AsyncSession = Depends(get_db)):
    try:
        record = await schedules.update_state(db, schedule_id, "active")
        await audit.record_event(
            db,
            actor=None,
            event_type="schedule_resumed",
            entity_type="schedule",
            entity_id=str(schedule_id),
            payload_json=None,
        )
        await db.commit()
        await db.refresh(record)
        return record
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_schedule(schedule_id: UUID, db: AsyncSession = Depends(get_db)):
    await schedules.delete_schedule(db, schedule_id)
    await audit.record_event(
        db,
        actor=None,
        event_type="schedule_deleted",
        entity_type="schedule",
        entity_id=str(schedule_id),
        payload_json=None,
    )
    await db.commit()
    return None

