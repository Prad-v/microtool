def test_schedule_flow(client):
    # Seed a workflow and version
    def_resp = client.post(
        "/api/workflows",
        json={"name": "wf-sched", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    assert def_resp.status_code == 201
    definition_id = def_resp.json()["id"]
    ver_resp = client.post(
        f"/api/workflows/{definition_id}/versions", json={"version": 1, "definition_json": {"phases": {}}}
    )
    assert ver_resp.status_code == 201
    version_id = ver_resp.json()["id"]

    # Create schedule (one_time)
    sched_resp = client.post(
        "/api/schedules",
        json={
            "name": "daily-check",
            "owner_team": "team-a",
            "workflow_definition_id": definition_id,
            "workflow_version_id": version_id,
            "scope": {"env": "dev"},
            "params": {"foo": "bar"},
            "type": "one_time",
            "overlap_policy": "skip",
        },
    )
    assert sched_resp.status_code == 201, sched_resp.text
    schedule_id = sched_resp.json()["id"]

    # List
    list_resp = client.get("/api/schedules")
    assert list_resp.status_code == 200
    assert any(s["id"] == schedule_id for s in list_resp.json())

    # Pause / resume
    pause_resp = client.post(f"/api/schedules/{schedule_id}/pause")
    assert pause_resp.status_code == 200
    assert pause_resp.json()["state"] == "paused"

    resume_resp = client.post(f"/api/schedules/{schedule_id}/resume")
    assert resume_resp.status_code == 200
    assert resume_resp.json()["state"] == "active"

    # Delete
    del_resp = client.delete(f"/api/schedules/{schedule_id}")
    assert del_resp.status_code == 204

    # Audit captured
    audit_resp = client.get("/api/audit")
    assert audit_resp.status_code == 200
    events = audit_resp.json()
    assert any(evt["event_type"] == "schedule_created" for evt in events)


def test_schedule_policy_denied(monkeypatch, client):
    from app import services

    monkeypatch.setattr(services.policy, "is_allowed", lambda action, context=None: False)

    def_resp = client.post(
        "/api/workflows",
        json={"name": "wf-sched-pol", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    definition_id = def_resp.json()["id"]
    ver_resp = client.post(
        f"/api/workflows/{definition_id}/versions", json={"version": 1, "definition_json": {"phases": {}}}
    )
    version_id = ver_resp.json()["id"]

    sched_resp = client.post(
        "/api/schedules",
        json={
            "name": "blocked",
            "owner_team": "team-a",
            "workflow_definition_id": definition_id,
            "workflow_version_id": version_id,
            "scope": {},
            "params": {},
            "type": "one_time",
            "overlap_policy": "skip",
        },
    )
    assert sched_resp.status_code == 403

