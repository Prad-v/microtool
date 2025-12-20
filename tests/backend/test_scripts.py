"""Tests for Script API endpoints."""


def test_create_and_get_script(client):
    """Test creating a script and retrieving it."""
    payload = {
        "name": "test-script",
        "description": "A test Python script",
        "language": "python",
        "code": """
def main(input: dict) -> dict:
    return {"message": f"Hello, {input.get('name', 'World')}!"}
""",
        "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}},
        "output_schema": {"type": "object", "properties": {"message": {"type": "string"}}},
        "owner_team": "platform-team",
        "tags": ["test", "python"],
    }

    # Create script
    resp = client.post("/api/scripts", json=payload)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    script_id = data["id"]
    assert data["name"] == payload["name"]
    assert data["language"] == "python"
    assert data["code"] == payload["code"]
    assert data["owner_team"] == payload["owner_team"]
    assert data["tags"] == ["test", "python"]

    # Get script
    get_resp = client.get(f"/api/scripts/{script_id}")
    assert get_resp.status_code == 200
    fetched = get_resp.json()
    assert fetched["name"] == payload["name"]
    assert fetched["code"] == payload["code"]


def test_list_scripts(client):
    """Test listing scripts."""
    # Create a script first
    client.post("/api/scripts", json={
        "name": "list-test-script",
        "code": "def main(): return {}",
    })

    # List scripts
    resp = client.get("/api/scripts")
    assert resp.status_code == 200
    scripts = resp.json()
    assert len(scripts) >= 1


def test_update_script(client):
    """Test updating a script."""
    # Create script
    create_resp = client.post("/api/scripts", json={
        "name": "update-test-script",
        "code": "def main(): return {}",
    })
    assert create_resp.status_code == 201
    script_id = create_resp.json()["id"]

    # Update script
    update_resp = client.put(f"/api/scripts/{script_id}", json={
        "code": "def main(): return {'updated': True}",
        "description": "Updated description",
    })
    assert update_resp.status_code == 200
    updated = update_resp.json()
    assert "updated" in updated["code"]
    assert updated["description"] == "Updated description"


def test_delete_script(client):
    """Test deleting a script."""
    # Create script
    create_resp = client.post("/api/scripts", json={
        "name": "delete-test-script",
        "code": "def main(): return {}",
    })
    assert create_resp.status_code == 201
    script_id = create_resp.json()["id"]

    # Delete script
    delete_resp = client.delete(f"/api/scripts/{script_id}")
    assert delete_resp.status_code == 204

    # Verify deleted
    get_resp = client.get(f"/api/scripts/{script_id}")
    assert get_resp.status_code == 404


def test_run_script(client):
    """Test running a script."""
    # Create script
    create_resp = client.post("/api/scripts", json={
        "name": "run-test-script",
        "code": "def main(input): return {'result': input.get('x', 0) * 2}",
    })
    assert create_resp.status_code == 201
    script_id = create_resp.json()["id"]

    # Run script
    run_resp = client.post(f"/api/scripts/{script_id}/run", json={
        "input": {"x": 5}
    })
    assert run_resp.status_code == 201
    execution = run_resp.json()
    assert execution["script_id"] == script_id
    assert execution["input_json"] == {"x": 5}
    assert execution["status"] == "pending"


def test_list_executions(client):
    """Test listing script executions."""
    # Create script
    create_resp = client.post("/api/scripts", json={
        "name": "executions-test-script",
        "code": "def main(): return {}",
    })
    assert create_resp.status_code == 201
    script_id = create_resp.json()["id"]

    # Run script twice
    client.post(f"/api/scripts/{script_id}/run", json={"input": {"run": 1}})
    client.post(f"/api/scripts/{script_id}/run", json={"input": {"run": 2}})

    # List executions
    list_resp = client.get(f"/api/scripts/{script_id}/executions")
    assert list_resp.status_code == 200
    executions = list_resp.json()
    assert len(executions) >= 2
