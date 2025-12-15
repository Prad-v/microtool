def test_tool_registry(client):
    # create tool
    resp = client.post(
        "/api/tools",
        json={
            "name": "k8s.healthcheck",
            "image": "ghcr.io/acme/healthcheck:latest",
            "description": "checks k8s workload",
            "input_schema": {"type": "object"},
            "output_schema": {"type": "object"},
        },
    )
    assert resp.status_code == 201, resp.text
    tool_id = resp.json()["id"]

    # get
    get_resp = client.get(f"/api/tools/{tool_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "k8s.healthcheck"

    # list
    list_resp = client.get("/api/tools")
    assert list_resp.status_code == 200
    assert any(t["id"] == tool_id for t in list_resp.json())


def test_tool_policy_denied(monkeypatch, client):
    from app import services

    monkeypatch.setattr(services.policy, "is_allowed", lambda action, context=None: False)
    resp = client.post(
        "/api/tools",
        json={
            "name": "blocked.tool",
            "image": "repo/image:tag",
            "description": "",
            "input_schema": {},
            "output_schema": {},
        },
    )
    assert resp.status_code == 403

