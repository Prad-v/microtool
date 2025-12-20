"""
MCP Server for Workflows

Exposes workflow and script management tools via the Model Context Protocol.
Run with: fastmcp run app/mcp_server.py:mcp --transport http --port 9000
"""

import os
import httpx
from fastmcp import FastMCP

# API base URL - use environment variable or default
API_BASE = os.getenv("API_BASE", "http://localhost:8000")

mcp = FastMCP("Workflow MCP Server")


@mcp.tool
def list_workflows() -> list:
    """
    List all available workflows.
    
    Returns a list of workflow definitions with their IDs, names, descriptions,
    and linked scripts.
    """
    with httpx.Client() as client:
        resp = client.get(f"{API_BASE}/api/workflows")
        resp.raise_for_status()
        workflows = resp.json()
        return [
            {
                "id": w["id"],
                "name": w["name"],
                "description": w.get("description"),
                "owner_team": w["owner_team"],
                "risk_tier": w.get("risk_tier"),
                "script_name": w.get("script_name"),
            }
            for w in workflows
        ]


@mcp.tool
def get_workflow(workflow_id: str) -> dict:
    """
    Get details of a specific workflow by ID.
    
    Args:
        workflow_id: The UUID of the workflow to retrieve
        
    Returns:
        Workflow details including name, description, and linked script
    """
    with httpx.Client() as client:
        resp = client.get(f"{API_BASE}/api/workflows/{workflow_id}")
        resp.raise_for_status()
        return resp.json()


@mcp.tool
def list_scripts() -> list:
    """
    List all available scripts.
    
    Returns a list of scripts with their IDs, names, descriptions, and language.
    """
    with httpx.Client() as client:
        resp = client.get(f"{API_BASE}/api/scripts")
        resp.raise_for_status()
        scripts = resp.json()
        return [
            {
                "id": s["id"],
                "name": s["name"],
                "description": s.get("description"),
                "language": s["language"],
            }
            for s in scripts
        ]


@mcp.tool
def run_script(script_id: str, input_data: dict = {}) -> dict:
    """
    Execute a script synchronously.
    
    Args:
        script_id: The UUID of the script to execute
        input_data: Input parameters to pass to the script (default: empty dict)
        
    Returns:
        Script execution result including output, logs, and any errors
    """
    with httpx.Client(timeout=60.0) as client:
        resp = client.post(
            f"{API_BASE}/api/scripts/{script_id}/run-sync",
            json={"input_data": input_data}
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool
def run_script_by_name(script_name: str, input_data: dict = {}) -> dict:
    """
    Execute a script by name (synchronously).
    
    Args:
        script_name: The name of the script to execute (e.g., "greet-user")
        input_data: Input parameters to pass to the script (default: empty dict)
        
    Returns:
        Script execution result including output, logs, and any errors
    """
    # First find the script by name
    with httpx.Client(timeout=60.0) as client:
        resp = client.get(f"{API_BASE}/api/scripts")
        resp.raise_for_status()
        scripts = resp.json()
        
        script = next((s for s in scripts if s["name"] == script_name), None)
        if not script:
            return {"error": f"Script '{script_name}' not found"}
        
        # Execute the script
        resp = client.post(
            f"{API_BASE}/api/scripts/{script['id']}/run-sync",
            json={"input_data": input_data}
        )
        resp.raise_for_status()
        return resp.json()


@mcp.tool
def run_workflow_script(workflow_name: str, input_data: dict = {}) -> dict:
    """
    Execute the script linked to a workflow by workflow name.
    
    Args:
        workflow_name: The name of the workflow (e.g., "test-with-script")
        input_data: Input parameters to pass to the linked script
        
    Returns:
        Script execution result or error if no script is linked
    """
    with httpx.Client(timeout=60.0) as client:
        # Find the workflow
        resp = client.get(f"{API_BASE}/api/workflows")
        resp.raise_for_status()
        workflows = resp.json()
        
        workflow = next((w for w in workflows if w["name"] == workflow_name), None)
        if not workflow:
            return {"error": f"Workflow '{workflow_name}' not found"}
        
        script_id = workflow.get("script_id")
        if not script_id:
            return {"error": f"Workflow '{workflow_name}' has no linked script"}
        
        # Execute the linked script
        resp = client.post(
            f"{API_BASE}/api/scripts/{script_id}/run-sync",
            json={"input_data": input_data}
        )
        resp.raise_for_status()
        return resp.json()


if __name__ == "__main__":
    mcp.run()
