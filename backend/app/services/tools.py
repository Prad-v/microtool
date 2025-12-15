from typing import Iterable, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Tool


async def list_tools(session: AsyncSession) -> Iterable[Tool]:
    result = await session.execute(select(Tool).order_by(Tool.created_at.desc()))
    return result.scalars().all()


async def get_tool(session: AsyncSession, tool_id: UUID) -> Optional[Tool]:
    return await session.get(Tool, tool_id)


async def get_tool_by_name(session: AsyncSession, name: str) -> Optional[Tool]:
    result = await session.execute(select(Tool).where(Tool.name == name))
    return result.scalar_one_or_none()


async def create_tool(
    session: AsyncSession,
    *,
    name: str,
    image: str,
    description: str | None,
    input_schema: dict | None,
    output_schema: dict | None,
) -> Tool:
    existing = await get_tool_by_name(session, name)
    if existing:
        raise ValueError("Tool already exists")
    record = Tool(
        name=name,
        image=image,
        description=description,
        input_schema=input_schema,
        output_schema=output_schema,
    )
    session.add(record)
    await session.flush()
    return record

