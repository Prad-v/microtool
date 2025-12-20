"""API routes for scripts."""
from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.scripts import (
    ScriptCreate,
    ScriptExecutionOut,
    ScriptOut,
    ScriptRunRequest,
    ScriptUpdate,
)
from app.services import scripts as script_service


router = APIRouter(prefix="/api/scripts", tags=["scripts"])


def _tags_from_model(tags_str: str | None) -> list[str]:
    """Convert comma-separated tags string to list."""
    if not tags_str:
        return []
    return [t.strip() for t in tags_str.split(",") if t.strip()]


@router.get("", response_model=List[ScriptOut])
async def list_scripts(db: AsyncSession = Depends(get_db)) -> list[ScriptOut]:
    """List all scripts."""
    scripts = await script_service.list_scripts(db)
    return [
        ScriptOut(
            id=s.id,
            name=s.name,
            description=s.description,
            language=s.language,
            code=s.code,
            input_schema=s.input_schema,
            output_schema=s.output_schema,
            owner_team=s.owner_team,
            tags=_tags_from_model(s.tags),
            is_published=s.is_published,
            created_at=s.created_at,
            updated_at=s.updated_at,
            created_by=s.created_by,
        )
        for s in scripts
    ]


@router.post("", response_model=ScriptOut, status_code=201)
async def create_script(payload: ScriptCreate, db: AsyncSession = Depends(get_db)) -> ScriptOut:
    """Create a new script."""
    existing = await script_service.get_script_by_name(db, payload.name)
    if existing:
        raise HTTPException(status_code=409, detail="Script with this name already exists")

    script = await script_service.create_script(
        db,
        name=payload.name,
        code=payload.code,
        language=payload.language,
        description=payload.description,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        owner_team=payload.owner_team,
        tags=payload.tags,
    )
    await db.commit()
    return ScriptOut(
        id=script.id,
        name=script.name,
        description=script.description,
        language=script.language,
        code=script.code,
        input_schema=script.input_schema,
        output_schema=script.output_schema,
        owner_team=script.owner_team,
        tags=_tags_from_model(script.tags),
        is_published=script.is_published,
        created_at=script.created_at,
        updated_at=script.updated_at,
        created_by=script.created_by,
    )


@router.get("/{script_id}", response_model=ScriptOut)
async def get_script(script_id: UUID, db: AsyncSession = Depends(get_db)) -> ScriptOut:
    """Get a script by ID."""
    script = await script_service.get_script(db, script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    return ScriptOut(
        id=script.id,
        name=script.name,
        description=script.description,
        language=script.language,
        code=script.code,
        input_schema=script.input_schema,
        output_schema=script.output_schema,
        owner_team=script.owner_team,
        tags=_tags_from_model(script.tags),
        is_published=script.is_published,
        created_at=script.created_at,
        updated_at=script.updated_at,
        created_by=script.created_by,
    )


@router.put("/{script_id}", response_model=ScriptOut)
async def update_script(
    script_id: UUID, payload: ScriptUpdate, db: AsyncSession = Depends(get_db)
) -> ScriptOut:
    """Update a script."""
    script = await script_service.get_script(db, script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")

    script = await script_service.update_script(
        db,
        script,
        name=payload.name,
        code=payload.code,
        description=payload.description,
        input_schema=payload.input_schema,
        output_schema=payload.output_schema,
        owner_team=payload.owner_team,
        tags=payload.tags,
    )
    await db.commit()
    return ScriptOut(
        id=script.id,
        name=script.name,
        description=script.description,
        language=script.language,
        code=script.code,
        input_schema=script.input_schema,
        output_schema=script.output_schema,
        owner_team=script.owner_team,
        tags=_tags_from_model(script.tags),
        is_published=script.is_published,
        created_at=script.created_at,
        updated_at=script.updated_at,
        created_by=script.created_by,
    )


@router.delete("/{script_id}", status_code=204)
async def delete_script(script_id: UUID, db: AsyncSession = Depends(get_db)) -> None:
    """Delete a script."""
    script = await script_service.get_script(db, script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")
    await script_service.delete_script(db, script)
    await db.commit()


@router.post("/{script_id}/run", response_model=ScriptExecutionOut, status_code=201)
async def run_script(
    script_id: UUID, payload: ScriptRunRequest, db: AsyncSession = Depends(get_db)
) -> ScriptExecutionOut:
    """Execute a script. Creates an execution record and triggers the Temporal workflow."""
    script = await script_service.get_script(db, script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")

    execution = await script_service.create_execution(
        db,
        script_id=script_id,
        input_json=payload.input,
    )
    await db.commit()

    # Try to trigger Temporal workflow
    try:
        from app.temporal.client import start_script_execution
        workflow_id, run_id = await start_script_execution(
            execution_id=str(execution.id),
            script_id=str(script.id),
            code=script.code,
            language=script.language,
            input_data=payload.input or {},
        )
        # Update execution with workflow IDs
        execution = await script_service.update_execution(
            db,
            execution,
            status="running",
            temporal_workflow_id=workflow_id,
            temporal_run_id=run_id,
        )
        await db.commit()
    except Exception as e:
        # If Temporal is not available, log the error but don't fail
        # The execution is still created and can be retrieved later
        import logging
        logging.getLogger(__name__).warning(f"Failed to start Temporal workflow: {e}")

    return ScriptExecutionOut(
        id=execution.id,
        script_id=execution.script_id,
        input_json=execution.input_json,
        output_json=execution.output_json,
        logs=execution.logs,
        status=execution.status,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
        requested_by=execution.requested_by,
        temporal_workflow_id=execution.temporal_workflow_id,
        temporal_run_id=execution.temporal_run_id,
    )


@router.post("/{script_id}/run-sync", response_model=ScriptExecutionOut, status_code=201)
async def run_script_sync(
    script_id: UUID, payload: ScriptRunRequest, db: AsyncSession = Depends(get_db)
) -> ScriptExecutionOut:
    """
    Execute a script synchronously (without Temporal).
    
    This is useful for testing and development. The script is executed
    immediately and the result is returned.
    """
    from datetime import datetime
    from app.temporal.activities.script_executor import execute_python_script
    
    script = await script_service.get_script(db, script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")

    if script.language != "python":
        raise HTTPException(status_code=400, detail=f"Unsupported language: {script.language}")

    # Create execution record
    execution = await script_service.create_execution(
        db,
        script_id=script_id,
        input_json=payload.input,
    )
    
    # Execute the script
    started_at = datetime.utcnow()
    output, logs, error = execute_python_script(script.code, payload.input or {})
    completed_at = datetime.utcnow()
    
    # Update execution with results
    execution = await script_service.update_execution(
        db,
        execution,
        status="completed" if error is None else "failed",
        output_json=output,
        logs=logs,
        error_message=error,
        started_at=started_at,
        completed_at=completed_at,
    )
    await db.commit()

    return ScriptExecutionOut(
        id=execution.id,
        script_id=execution.script_id,
        input_json=execution.input_json,
        output_json=execution.output_json,
        logs=execution.logs,
        status=execution.status,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
        requested_by=execution.requested_by,
        temporal_workflow_id=execution.temporal_workflow_id,
        temporal_run_id=execution.temporal_run_id,
    )


@router.get("/{script_id}/executions", response_model=List[ScriptExecutionOut])
async def list_executions(script_id: UUID, db: AsyncSession = Depends(get_db)) -> list[ScriptExecutionOut]:
    """List executions for a script."""
    script = await script_service.get_script(db, script_id)
    if not script:
        raise HTTPException(status_code=404, detail="Script not found")

    executions = await script_service.list_executions(db, script_id)
    return [
        ScriptExecutionOut(
            id=e.id,
            script_id=e.script_id,
            input_json=e.input_json,
            output_json=e.output_json,
            logs=e.logs,
            status=e.status,
            error_message=e.error_message,
            started_at=e.started_at,
            completed_at=e.completed_at,
            created_at=e.created_at,
            requested_by=e.requested_by,
            temporal_workflow_id=e.temporal_workflow_id,
            temporal_run_id=e.temporal_run_id,
        )
        for e in executions
    ]


@router.get("/{script_id}/executions/{execution_id}", response_model=ScriptExecutionOut)
async def get_execution(
    script_id: UUID, execution_id: UUID, db: AsyncSession = Depends(get_db)
) -> ScriptExecutionOut:
    """Get a specific execution."""
    execution = await script_service.get_execution(db, execution_id)
    if not execution or execution.script_id != script_id:
        raise HTTPException(status_code=404, detail="Execution not found")
    return ScriptExecutionOut(
        id=execution.id,
        script_id=execution.script_id,
        input_json=execution.input_json,
        output_json=execution.output_json,
        logs=execution.logs,
        status=execution.status,
        error_message=execution.error_message,
        started_at=execution.started_at,
        completed_at=execution.completed_at,
        created_at=execution.created_at,
        requested_by=execution.requested_by,
        temporal_workflow_id=execution.temporal_workflow_id,
        temporal_run_id=execution.temporal_run_id,
    )
