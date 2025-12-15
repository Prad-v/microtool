def test_create_and_get_definition(client):
    payload = {
        "name": "wf1",
        "description": "test workflow",
        "owner_team": "team-a",
        "risk_tier": "low",
        "tags": ["sre", "test"],
    }
    resp = client.post("/api/workflows", json=payload)
    assert resp.status_code == 201, resp.text
    data = resp.json()
    definition_id = data["id"]

    get_resp = client.get(f"/api/workflows/{definition_id}")
    assert get_resp.status_code == 200
    fetched = get_resp.json()
    assert fetched["name"] == payload["name"]
    assert fetched["owner_team"] == payload["owner_team"]


def test_create_version_and_publish(client):
    create_resp = client.post(
        "/api/workflows",
        json={"name": "wf2", "description": None, "owner_team": "team-a", "risk_tier": None, "tags": []},
    )
    assert create_resp.status_code == 201
    definition_id = create_resp.json()["id"]

    version_payload = {"version": 1, "definition_json": {"phases": {"actions": []}}}
    version_resp = client.post(f"/api/workflows/{definition_id}/versions", json=version_payload)
    assert version_resp.status_code == 201, version_resp.text
    assert version_resp.json()["definition_json"] == version_payload["definition_json"]

    publish_resp = client.post(f"/api/workflows/{definition_id}/versions/1/publish")
    assert publish_resp.status_code == 200, publish_resp.text
    assert publish_resp.json()["status"] == "active"

    list_resp = client.get(f"/api/workflows/{definition_id}/versions")
    assert list_resp.status_code == 200
    versions = list_resp.json()
    assert len(versions) == 1
    assert versions[0]["version"] == 1

