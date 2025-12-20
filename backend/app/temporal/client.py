"""
Temporal client helper for starting script execution workflows.
"""
import os
from typing import Any

from temporalio.client import Client


TEMPORAL_ADDRESS = os.getenv("TEMPORAL_ADDRESS", "temporal-frontend.microtool.svc.cluster.local:7233")
TEMPORAL_NAMESPACE = os.getenv("TEMPORAL_NAMESPACE", "default")
SCRIPT_TASK_QUEUE = "script-execution-queue"


_client: Client | None = None


async def get_temporal_client() -> Client:
    """Get or create a Temporal client singleton."""
    global _client
    if _client is None:
        _client = await Client.connect(TEMPORAL_ADDRESS, namespace=TEMPORAL_NAMESPACE)
    return _client


async def start_script_execution(
    execution_id: str,
    script_id: str,
    code: str,
    language: str,
    input_data: dict[str, Any],
) -> tuple[str, str]:
    """
    Start a script execution workflow.
    
    Returns: (workflow_id, run_id)
    """
    from app.temporal.workflows.script_workflow import ScriptExecutionWorkflow, ScriptWorkflowInput
    
    client = await get_temporal_client()
    
    workflow_id = f"script-{execution_id}"
    
    handle = await client.start_workflow(
        ScriptExecutionWorkflow.run,
        ScriptWorkflowInput(
            execution_id=execution_id,
            script_id=script_id,
            code=code,
            language=language,
            input_data=input_data,
        ),
        id=workflow_id,
        task_queue=SCRIPT_TASK_QUEUE,
    )
    
    return handle.id, handle.result_run_id
