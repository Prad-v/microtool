import uuid


def test_create_and_get_run(client):
    # Create definition
    def_resp = client.post(
        "/api/workflows",
        json={"name": "wf-run", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    assert def_resp.status_code == 201, def_resp.text
    definition_id = def_resp.json()["id"]

    # Create version
    version_resp = client.post(
        f"/api/workflows/{definition_id}/versions",
        json={"version": 1, "definition_json": {"phases": {"actions": []}}},
    )
    assert version_resp.status_code == 201, version_resp.text
    version_id = version_resp.json()["id"]

    # Create run
    run_resp = client.post(
        "/api/runs",
        json={
          "workflow_definition_id": definition_id,
          "workflow_version_id": version_id,
          "scope": {"env": "dev"},
          "params": {"foo": "bar"},
        },
    )
    assert run_resp.status_code == 201, run_resp.text
    run_id = run_resp.json()["id"]

    # Get run
    get_resp = client.get(f"/api/runs/{run_id}")
    assert get_resp.status_code == 200
    body = get_resp.json()
    assert body["scope"] == {"env": "dev"}
    assert body["params"] == {"foo": "bar"}

    # List runs
    list_resp = client.get("/api/runs")
    assert list_resp.status_code == 200
    assert any(item["id"] == run_id for item in list_resp.json())

    # Cancel run
    cancel_resp = client.post(f"/api/runs/{run_id}/cancel")
    assert cancel_resp.status_code == 200
    assert cancel_resp.json()["status"] == "canceled"

    # Status endpoint
    status_resp = client.get(f"/api/runs/{run_id}/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "canceled"

    # Audit should contain run events
    audit_resp = client.get("/api/audit")
    assert audit_resp.status_code == 200
    events = audit_resp.json()
    assert any(evt["event_type"] == "run_created" for evt in events)
    assert any(evt["event_type"] == "run_canceled" for evt in events)


def test_run_policy_denied(monkeypatch, client):
    from app import services

    monkeypatch.setattr(services.policy, "is_allowed", lambda action, context=None: False)

    def_resp = client.post(
        "/api/workflows",
        json={"name": "wf-pol", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    definition_id = def_resp.json()["id"]
    ver_resp = client.post(
        f"/api/workflows/{definition_id}/versions", json={"version": 1, "definition_json": {"phases": {}}}
    )
    version_id = ver_resp.json()["id"]

    run_resp = client.post(
        "/api/runs",
        json={
          "workflow_definition_id": definition_id,
          "workflow_version_id": version_id,
          "scope": {"env": "dev"},
          "params": {},
        },
    )
    assert run_resp.status_code == 403


def test_scoped_lock_conflict(client):
    def_resp = client.post(
        "/api/workflows",
        json={"name": "wf-lock", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    definition_id = def_resp.json()["id"]
    ver_resp = client.post(
        f"/api/workflows/{definition_id}/versions", json={"version": 1, "definition_json": {"phases": {}}}
    )
    version_id = ver_resp.json()["id"]

    first = client.post(
        "/api/runs",
        json={
          "workflow_definition_id": definition_id,
          "workflow_version_id": version_id,
          "scope": {"env": "dev"},
          "params": {},
          "lock_key": "env/dev/action/upgrade",
        },
    )
    assert first.status_code == 201

    second = client.post(
        "/api/runs",
        json={
          "workflow_definition_id": definition_id,
          "workflow_version_id": version_id,
          "scope": {"env": "dev"},
          "params": {},
          "lock_key": "env/dev/action/upgrade",
        },
    )
    assert second.status_code == 400

