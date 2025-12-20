"""
Script executor activity for Temporal.

This activity executes Python scripts in a sandboxed environment
and returns the result.
"""
import io
import sys
import traceback
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from temporalio import activity


@dataclass
class ScriptInput:
    """Input for script execution."""
    script_id: str
    code: str
    language: str
    input_data: dict[str, Any]


@dataclass
class ScriptOutput:
    """Output from script execution."""
    success: bool
    output: dict[str, Any] | None
    logs: str
    error: str | None
    started_at: str
    completed_at: str


def execute_python_script(code: str, input_data: dict[str, Any]) -> tuple[dict[str, Any] | None, str, str | None]:
    """
    Execute a Python script in a sandboxed environment.
    
    The script must define a `main(input)` function that takes a dict
    and returns a dict.
    
    Returns: (output, logs, error)
    """
    # Capture stdout/stderr
    stdout_capture = io.StringIO()
    stderr_capture = io.StringIO()
    
    # Create a restricted globals environment
    script_globals = {
        "__builtins__": {
            # Safe builtins
            "print": lambda *args, **kwargs: print(*args, file=stdout_capture, **kwargs),
            "len": len,
            "str": str,
            "int": int,
            "float": float,
            "bool": bool,
            "list": list,
            "dict": dict,
            "set": set,
            "tuple": tuple,
            "range": range,
            "enumerate": enumerate,
            "zip": zip,
            "map": map,
            "filter": filter,
            "sorted": sorted,
            "reversed": reversed,
            "min": min,
            "max": max,
            "sum": sum,
            "abs": abs,
            "round": round,
            "isinstance": isinstance,
            "type": type,
            "hasattr": hasattr,
            "getattr": getattr,
            "setattr": setattr,
            "None": None,
            "True": True,
            "False": False,
            "Exception": Exception,
            "ValueError": ValueError,
            "TypeError": TypeError,
            "KeyError": KeyError,
        },
        "json": __import__("json"),
        "datetime": __import__("datetime"),
        "re": __import__("re"),
        "math": __import__("math"),
    }
    
    script_locals = {}
    
    try:
        # Execute the script to define the main function
        exec(code, script_globals, script_locals)
        
        # Check if main function exists
        if "main" not in script_locals:
            return None, "", "Script must define a 'main(input)' function"
        
        main_func = script_locals["main"]
        
        # Execute the main function
        result = main_func(input_data)
        
        # Ensure result is a dict
        if result is not None and not isinstance(result, dict):
            result = {"result": result}
        
        logs = stdout_capture.getvalue()
        return result, logs, None
        
    except Exception as e:
        logs = stdout_capture.getvalue()
        error = f"{type(e).__name__}: {str(e)}\n{traceback.format_exc()}"
        return None, logs, error


@activity.defn
async def execute_script(script_input: ScriptInput) -> ScriptOutput:
    """
    Temporal activity that executes a script.
    """
    started_at = datetime.utcnow().isoformat()
    
    if script_input.language != "python":
        return ScriptOutput(
            success=False,
            output=None,
            logs="",
            error=f"Unsupported language: {script_input.language}. Only 'python' is supported.",
            started_at=started_at,
            completed_at=datetime.utcnow().isoformat(),
        )
    
    activity.logger.info(f"Executing script {script_input.script_id}")
    
    output, logs, error = execute_python_script(
        script_input.code,
        script_input.input_data,
    )
    
    completed_at = datetime.utcnow().isoformat()
    
    return ScriptOutput(
        success=error is None,
        output=output,
        logs=logs,
        error=error,
        started_at=started_at,
        completed_at=completed_at,
    )
