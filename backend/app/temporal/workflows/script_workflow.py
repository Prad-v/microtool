"""
Script execution workflow for Temporal.

This workflow orchestrates the execution of a script and updates
the execution record in the database.
"""
from dataclasses import dataclass
from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.temporal.activities.script_executor import ScriptInput, ScriptOutput, execute_script


@dataclass
class ScriptWorkflowInput:
    """Input for the script execution workflow."""
    execution_id: str
    script_id: str
    code: str
    language: str
    input_data: dict[str, Any]


@dataclass
class ScriptWorkflowOutput:
    """Output from the script execution workflow."""
    execution_id: str
    success: bool
    output: dict[str, Any] | None
    logs: str
    error: str | None


@workflow.defn
class ScriptExecutionWorkflow:
    """
    Workflow that executes a user script.
    
    This workflow:
    1. Executes the script via the script_executor activity
    2. Returns the result
    """

    @workflow.run
    async def run(self, workflow_input: ScriptWorkflowInput) -> ScriptWorkflowOutput:
        workflow.logger.info(
            f"Starting script execution workflow for execution {workflow_input.execution_id}"
        )

        # Execute the script
        script_input = ScriptInput(
            script_id=workflow_input.script_id,
            code=workflow_input.code,
            language=workflow_input.language,
            input_data=workflow_input.input_data,
        )

        result: ScriptOutput = await workflow.execute_activity(
            execute_script,
            script_input,
            start_to_close_timeout=timedelta(minutes=5),
            retry_policy=RetryPolicy(
                maximum_attempts=3,
                initial_interval=timedelta(seconds=1),
                maximum_interval=timedelta(seconds=10),
            ),
        )

        workflow.logger.info(
            f"Script execution completed. Success: {result.success}"
        )

        return ScriptWorkflowOutput(
            execution_id=workflow_input.execution_id,
            success=result.success,
            output=result.output,
            logs=result.logs,
            error=result.error,
        )
