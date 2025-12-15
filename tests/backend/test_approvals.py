def test_approval_flow(client):
    # Seed a run
    def_resp = client.post(
        "/api/workflows",
        json={"name": "wf-approve", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    assert def_resp.status_code == 201
    definition_id = def_resp.json()["id"]
    ver_resp = client.post(
        f"/api/workflows/{definition_id}/versions", json={"version": 1, "definition_json": {"phases": {}}}
    )
    assert ver_resp.status_code == 201
    version_id = ver_resp.json()["id"]
    run_resp = client.post(
        "/api/runs",
        json={"workflow_definition_id": definition_id, "workflow_version_id": version_id, "scope": {}, "params": {}},
    )
    assert run_resp.status_code == 201
    run_id = run_resp.json()["id"]

    # Create approval
    appr_resp = client.post(
        "/api/approvals",
        json={"workflow_run_id": run_id, "gate_name": "g1", "required_groups": ["sre"], "quorum": 1},
    )
    assert appr_resp.status_code == 201, appr_resp.text
    approval_id = appr_resp.json()["id"]

    # List and get
    list_resp = client.get("/api/approvals")
    assert list_resp.status_code == 200
    assert any(a["id"] == approval_id for a in list_resp.json())

    get_resp = client.get(f"/api/approvals/{approval_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["status"] == "pending"

    # Decide approve
    decision_resp = client.post(
        f"/api/approvals/{approval_id}/decision", json={"decision": "approve", "actor": "user1", "reason": "ok"}
    )
    assert decision_resp.status_code == 200
    assert decision_resp.json()["status"] == "approved"

    # Audit captured
    audit_resp = client.get("/api/audit")
    assert audit_resp.status_code == 200
    events = audit_resp.json()
    assert any(evt["event_type"] == "approval_created" for evt in events)
    assert any(evt["event_type"] == "approval_decided" for evt in events)

