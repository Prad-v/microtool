"""
Temporal worker for script execution.

This worker registers the script execution workflow and activities
and polls for work on the script execution task queue.
"""
import asyncio
import os

from temporalio.client import Client
from temporalio.worker import Worker

from app.temporal.activities.script_executor import execute_script
from app.temporal.workflows.script_workflow import ScriptExecutionWorkflow


TEMPORAL_ADDRESS = os.getenv("TEMPORAL_ADDRESS", "temporal-frontend.microtool.svc.cluster.local:7233")
TEMPORAL_NAMESPACE = os.getenv("TEMPORAL_NAMESPACE", "default")
SCRIPT_TASK_QUEUE = "script-execution-queue"


async def start_worker():
    """Start the Temporal worker for script execution."""
    print(f"Connecting to Temporal at {TEMPORAL_ADDRESS}...")
    client = await Client.connect(TEMPORAL_ADDRESS, namespace=TEMPORAL_NAMESPACE)
    
    print(f"Starting worker on task queue: {SCRIPT_TASK_QUEUE}")
    worker = Worker(
        client,
        task_queue=SCRIPT_TASK_QUEUE,
        workflows=[ScriptExecutionWorkflow],
        activities=[execute_script],
    )
    
    print("Worker started, waiting for tasks...")
    await worker.run()


async def main():
    """Entry point for running the worker."""
    await start_worker()


if __name__ == "__main__":
    asyncio.run(main())
