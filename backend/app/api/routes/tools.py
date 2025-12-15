from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.schemas.tools import ToolCreate, ToolOut
from app.services import policy, tools

router = APIRouter(prefix="/api/tools", tags=["tools"])


@router.get("", response_model=List[ToolOut])
async def list_tools(db: AsyncSession = Depends(get_db)):
    records = await tools.list_tools(db)
    return list(records)


@router.post("", response_model=ToolOut, status_code=status.HTTP_201_CREATED)
async def create_tool(payload: ToolCreate, db: AsyncSession = Depends(get_db)):
    try:
        policy.ensure_allowed("tool_create", payload.model_dump())
        record = await tools.create_tool(
            db,
            name=payload.name,
            image=payload.image,
            description=payload.description,
            input_schema=payload.input_schema,
            output_schema=payload.output_schema,
        )
        await db.commit()
        await db.refresh(record)
        return record
    except PermissionError as exc:
        await db.rollback()
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except ValueError as exc:
        await db.rollback()
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/{tool_id}", response_model=ToolOut)
async def get_tool(tool_id: UUID, db: AsyncSession = Depends(get_db)):
    record = await tools.get_tool(db, tool_id)
    if not record:
        raise HTTPException(status_code=404, detail="Tool not found")
    return record

