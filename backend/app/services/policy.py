"""
Simple policy stub. Extend with real rules/OPA later.
"""


def is_allowed(action: str, context: dict | None = None) -> bool:
    # Always allow in stub; hook for future checks.
    return True


def ensure_allowed(action: str, context: dict | None = None):
    if not is_allowed(action, context):
        raise PermissionError(f"Policy denied: {action}")

