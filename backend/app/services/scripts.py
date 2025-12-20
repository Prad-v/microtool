"""Service layer for Script CRUD operations."""
from typing import Iterable
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Script, ScriptExecution


async def create_script(
    session: AsyncSession,
    *,
    name: str,
    code: str,
    language: str = "python",
    description: str | None = None,
    input_schema: dict | None = None,
    output_schema: dict | None = None,
    owner_team: str | None = None,
    tags: list[str] | None = None,
    created_by: str | None = None,
) -> Script:
    """Create a new script."""
    script = Script(
        name=name,
        code=code,
        language=language,
        description=description,
        input_schema=input_schema,
        output_schema=output_schema,
        owner_team=owner_team,
        tags=",".join(tags) if tags else None,
        created_by=created_by,
    )
    session.add(script)
    await session.flush()
    return script


async def get_script(session: AsyncSession, script_id: UUID) -> Script | None:
    """Get a script by ID."""
    result = await session.execute(select(Script).where(Script.id == script_id))
    return result.scalar_one_or_none()


async def get_script_by_name(session: AsyncSession, name: str) -> Script | None:
    """Get a script by name."""
    result = await session.execute(select(Script).where(Script.name == name))
    return result.scalar_one_or_none()


async def list_scripts(session: AsyncSession) -> Iterable[Script]:
    """List all scripts."""
    result = await session.execute(select(Script).order_by(Script.created_at.desc()))
    return result.scalars().all()


async def update_script(
    session: AsyncSession,
    script: Script,
    *,
    name: str | None = None,
    code: str | None = None,
    description: str | None = None,
    input_schema: dict | None = None,
    output_schema: dict | None = None,
    owner_team: str | None = None,
    tags: list[str] | None = None,
) -> Script:
    """Update an existing script."""
    if name is not None:
        script.name = name
    if code is not None:
        script.code = code
    if description is not None:
        script.description = description
    if input_schema is not None:
        script.input_schema = input_schema
    if output_schema is not None:
        script.output_schema = output_schema
    if owner_team is not None:
        script.owner_team = owner_team
    if tags is not None:
        script.tags = ",".join(tags)
    await session.flush()
    return script


async def delete_script(session: AsyncSession, script: Script) -> None:
    """Delete a script."""
    await session.delete(script)
    await session.flush()


async def create_execution(
    session: AsyncSession,
    *,
    script_id: UUID,
    input_json: dict | None = None,
    requested_by: str | None = None,
) -> ScriptExecution:
    """Create a new script execution record."""
    execution = ScriptExecution(
        script_id=script_id,
        input_json=input_json,
        requested_by=requested_by,
        status="pending",
    )
    session.add(execution)
    await session.flush()
    return execution


async def get_execution(session: AsyncSession, execution_id: UUID) -> ScriptExecution | None:
    """Get an execution by ID."""
    result = await session.execute(select(ScriptExecution).where(ScriptExecution.id == execution_id))
    return result.scalar_one_or_none()


async def list_executions(session: AsyncSession, script_id: UUID) -> Iterable[ScriptExecution]:
    """List executions for a script."""
    result = await session.execute(
        select(ScriptExecution)
        .where(ScriptExecution.script_id == script_id)
        .order_by(ScriptExecution.created_at.desc())
    )
    return result.scalars().all()


async def update_execution(
    session: AsyncSession,
    execution: ScriptExecution,
    *,
    status: str | None = None,
    output_json: dict | None = None,
    logs: str | None = None,
    error_message: str | None = None,
    started_at=None,
    completed_at=None,
    temporal_workflow_id: str | None = None,
    temporal_run_id: str | None = None,
) -> ScriptExecution:
    """Update an execution record."""
    if status is not None:
        execution.status = status
    if output_json is not None:
        execution.output_json = output_json
    if logs is not None:
        execution.logs = logs
    if error_message is not None:
        execution.error_message = error_message
    if started_at is not None:
        execution.started_at = started_at
    if completed_at is not None:
        execution.completed_at = completed_at
    if temporal_workflow_id is not None:
        execution.temporal_workflow_id = temporal_workflow_id
    if temporal_run_id is not None:
        execution.temporal_run_id = temporal_run_id
    await session.flush()
    return execution
