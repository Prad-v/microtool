import uuid
from datetime import datetime

from sqlalchemy import JSON, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.db.session import Base


class WorkflowDefinition(Base):
    __tablename__ = "workflow_definitions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    owner_team = Column(String(255), nullable=False)
    risk_tier = Column(String(64), nullable=True)
    tags = Column(Text, nullable=True)  # comma separated for v1
    script_id = Column(UUID(as_uuid=True), ForeignKey("scripts.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)

    versions = relationship("WorkflowVersion", back_populates="definition", cascade="all, delete")
    script = relationship("Script")


class WorkflowVersion(Base):
    __tablename__ = "workflow_versions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_definition_id = Column(UUID(as_uuid=True), ForeignKey("workflow_definitions.id"), nullable=False)
    version = Column(Integer, nullable=False)
    definition_json = Column(JSON, nullable=False)
    status = Column(String(32), nullable=False, default="draft")
    published_at = Column(DateTime, nullable=True)
    published_by = Column(String(255), nullable=True)

    definition = relationship("WorkflowDefinition", back_populates="versions")


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_definition_id = Column(UUID(as_uuid=True), ForeignKey("workflow_definitions.id"), nullable=False)
    workflow_version_id = Column(UUID(as_uuid=True), ForeignKey("workflow_versions.id"), nullable=False)
    requested_by = Column(String(255), nullable=True)
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    scope_json = Column(JSON, nullable=True)
    params_json = Column(JSON, nullable=True)
    status = Column(String(32), nullable=False, default="pending")
    temporal_namespace = Column(String(255), nullable=True)
    temporal_workflow_id = Column(String(255), nullable=True)
    temporal_run_id = Column(String(255), nullable=True)

    definition = relationship("WorkflowDefinition")
    version = relationship("WorkflowVersion")


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ts = Column(DateTime, default=datetime.utcnow, nullable=False)
    actor = Column(String(255), nullable=True)
    event_type = Column(String(128), nullable=False)
    entity_type = Column(String(128), nullable=False)
    entity_id = Column(String(255), nullable=False)
    payload_json = Column(JSON, nullable=True)


class Approval(Base):
    __tablename__ = "approvals"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    workflow_run_id = Column(UUID(as_uuid=True), ForeignKey("workflow_runs.id"), nullable=False)
    gate_name = Column(String(255), nullable=False)
    required_groups = Column(Text, nullable=True)  # comma separated
    quorum = Column(Integer, nullable=False, default=1)
    status = Column(String(32), nullable=False, default="pending")
    requested_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    decisions_json = Column(JSON, nullable=True)

    run = relationship("WorkflowRun")


class Schedule(Base):
    __tablename__ = "schedules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    owner_team = Column(String(255), nullable=True)
    workflow_definition_id = Column(UUID(as_uuid=True), ForeignKey("workflow_definitions.id"), nullable=False)
    workflow_version_id = Column(UUID(as_uuid=True), ForeignKey("workflow_versions.id"), nullable=False)
    scope_json = Column(JSON, nullable=True)
    params_json = Column(JSON, nullable=True)
    type = Column(String(32), nullable=False)  # one_time | cron | interval
    start_at = Column(DateTime, nullable=True)
    cron_expr = Column(String(255), nullable=True)
    interval_seconds = Column(Integer, nullable=True)
    overlap_policy = Column(String(32), nullable=False, default="skip")
    blackout_policy_json = Column(JSON, nullable=True)
    state = Column(String(32), nullable=False, default="active")
    temporal_schedule_id = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)


class ScopedLock(Base):
    __tablename__ = "scoped_locks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lock_key = Column(String(255), unique=True, nullable=False)
    holder = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Tool(Base):
    __tablename__ = "tools"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    image = Column(String(512), nullable=False)
    description = Column(Text, nullable=True)
    input_schema = Column(JSON, nullable=True)
    output_schema = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class Script(Base):
    """Stores user-defined scripts that can be executed as workflows."""
    __tablename__ = "scripts"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    language = Column(String(32), nullable=False, default="python")  # python | typescript
    code = Column(Text, nullable=False)
    input_schema = Column(JSON, nullable=True)  # JSON Schema for inputs
    output_schema = Column(JSON, nullable=True)  # JSON Schema for outputs
    owner_team = Column(String(255), nullable=True)
    tags = Column(Text, nullable=True)  # comma separated
    is_published = Column(String(8), nullable=False, default="false")  # true | false
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    created_by = Column(String(255), nullable=True)

    executions = relationship("ScriptExecution", back_populates="script", cascade="all, delete")


class ScriptExecution(Base):
    """Stores execution history for scripts."""
    __tablename__ = "script_executions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    script_id = Column(UUID(as_uuid=True), ForeignKey("scripts.id"), nullable=False)
    input_json = Column(JSON, nullable=True)
    output_json = Column(JSON, nullable=True)
    logs = Column(Text, nullable=True)
    status = Column(String(32), nullable=False, default="pending")  # pending | running | completed | failed
    error_message = Column(Text, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    requested_by = Column(String(255), nullable=True)
    temporal_workflow_id = Column(String(255), nullable=True)
    temporal_run_id = Column(String(255), nullable=True)

    script = relationship("Script", back_populates="executions")
