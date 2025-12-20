from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.workflows import (
    WorkflowDefinitionCreate,
    WorkflowDefinitionUpdate,
    WorkflowDefinitionOut,
    WorkflowVersionCreate,
    WorkflowVersionOut,
)
from app.services import crud_workflows

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


@router.get("", response_model=List[WorkflowDefinitionOut])
async def list_workflows(db: AsyncSession = Depends(get_db)) -> List[WorkflowDefinitionOut]:
    definitions = await crud_workflows.list_definitions(db)
    return [
        WorkflowDefinitionOut(
            id=item.id,
            name=item.name,
            description=item.description,
            owner_team=item.owner_team,
            risk_tier=item.risk_tier,
            tags=item.tags.split(",") if item.tags else [],
            script_id=item.script_id,
            script_name=item.script.name if item.script else None,
            created_at=item.created_at,
            created_by=item.created_by,
        )
        for item in definitions
    ]


@router.post("", response_model=WorkflowDefinitionOut, status_code=status.HTTP_201_CREATED)
async def create_workflow(
    payload: WorkflowDefinitionCreate,
    db: AsyncSession = Depends(get_db),
) -> WorkflowDefinitionOut:
    try:
        definition = await crud_workflows.create_definition(
            db,
            name=payload.name,
            description=payload.description,
            owner_team=payload.owner_team,
            risk_tier=payload.risk_tier,
            tags=payload.tags,
            script_id=payload.script_id,
            created_by=None,
        )
        await db.commit()
        # Re-fetch with script relationship loaded
        definition = await crud_workflows.get_definition(db, definition.id)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return WorkflowDefinitionOut(
        id=definition.id,
        name=definition.name,
        description=definition.description,
        owner_team=definition.owner_team,
        risk_tier=definition.risk_tier,
        tags=definition.tags.split(",") if definition.tags else [],
        script_id=definition.script_id,
        script_name=definition.script.name if definition.script else None,
        created_at=definition.created_at,
        created_by=definition.created_by,
    )


@router.get("/{definition_id}", response_model=WorkflowDefinitionOut)
async def get_workflow(definition_id: UUID, db: AsyncSession = Depends(get_db)) -> WorkflowDefinitionOut:
    definition = await crud_workflows.get_definition(db, definition_id)
    if not definition:
        raise HTTPException(status_code=404, detail="Workflow not found")

    return WorkflowDefinitionOut(
        id=definition.id,
        name=definition.name,
        description=definition.description,
        owner_team=definition.owner_team,
        risk_tier=definition.risk_tier,
        tags=definition.tags.split(",") if definition.tags else [],
        script_id=definition.script_id,
        script_name=definition.script.name if definition.script else None,
        created_at=definition.created_at,
        created_by=definition.created_by,
    )


@router.put("/{definition_id}", response_model=WorkflowDefinitionOut)
async def update_workflow(
    definition_id: UUID,
    payload: WorkflowDefinitionUpdate,
    db: AsyncSession = Depends(get_db),
) -> WorkflowDefinitionOut:
    try:
        definition = await crud_workflows.update_definition(
            db,
            definition_id=definition_id,
            description=payload.description,
            risk_tier=payload.risk_tier,
            tags=payload.tags,
            script_id=payload.script_id,
        )
        await db.commit()
        # Re-fetch with script relationship loaded
        definition = await crud_workflows.get_definition(db, definition_id)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return WorkflowDefinitionOut(
        id=definition.id,
        name=definition.name,
        description=definition.description,
        owner_team=definition.owner_team,
        risk_tier=definition.risk_tier,
        tags=definition.tags.split(",") if definition.tags else [],
        script_id=definition.script_id,
        script_name=definition.script.name if definition.script else None,
        created_at=definition.created_at,
        created_by=definition.created_by,
    )


@router.post("/{definition_id}/versions", response_model=WorkflowVersionOut, status_code=status.HTTP_201_CREATED)
async def create_workflow_version(
    definition_id: UUID,
    payload: WorkflowVersionCreate,
    db: AsyncSession = Depends(get_db),
) -> WorkflowVersionOut:
    try:
        version = await crud_workflows.create_version(
            db,
            definition_id=definition_id,
            version=payload.version,
            definition_json=payload.definition_json,
            actor=None,
        )
        await db.commit()
        await db.refresh(version)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return WorkflowVersionOut(
        id=version.id,
        workflow_definition_id=version.workflow_definition_id,
        version=version.version,
        definition_json=version.definition_json,
        status=version.status,
        published_at=version.published_at,
        published_by=version.published_by,
    )


@router.post("/{definition_id}/versions/{version}/publish", response_model=WorkflowVersionOut)
async def publish_workflow_version(definition_id: UUID, version: int, db: AsyncSession = Depends(get_db)):
    try:
        record = await crud_workflows.update_version_status(
            db, definition_id=definition_id, version=version, status="active", actor=None
        )
        await db.commit()
        await db.refresh(record)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return WorkflowVersionOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        version=record.version,
        definition_json=record.definition_json,
        status=record.status,
        published_at=record.published_at,
        published_by=record.published_by,
    )


@router.post("/{definition_id}/versions/{version}/disable", response_model=WorkflowVersionOut)
async def disable_workflow_version(definition_id: UUID, version: int, db: AsyncSession = Depends(get_db)):
    try:
        record = await crud_workflows.update_version_status(
            db, definition_id=definition_id, version=version, status="disabled", actor=None
        )
        await db.commit()
        await db.refresh(record)
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return WorkflowVersionOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        version=record.version,
        definition_json=record.definition_json,
        status=record.status,
        published_at=record.published_at,
        published_by=record.published_by,
    )


@router.get("/{definition_id}/versions", response_model=List[WorkflowVersionOut])
async def list_workflow_versions(definition_id: UUID, db: AsyncSession = Depends(get_db)):
    versions = await crud_workflows.list_versions(db, definition_id)
    return [
        WorkflowVersionOut(
            id=v.id,
            workflow_definition_id=v.workflow_definition_id,
            version=v.version,
            definition_json=v.definition_json,
            status=v.status,
            published_at=v.published_at,
            published_by=v.published_by,
        )
        for v in versions
    ]


@router.get("/{definition_id}/versions/{version}", response_model=WorkflowVersionOut)
async def get_workflow_version(definition_id: UUID, version: int, db: AsyncSession = Depends(get_db)):
    record = await crud_workflows.get_version(db, definition_id, version)
    if not record:
        raise HTTPException(status_code=404, detail="Version not found")
    return WorkflowVersionOut(
        id=record.id,
        workflow_definition_id=record.workflow_definition_id,
        version=record.version,
        definition_json=record.definition_json,
        status=record.status,
        published_at=record.published_at,
        published_by=record.published_by,
    )

