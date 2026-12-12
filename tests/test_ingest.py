def _token(client):
    res = client.post("/api/auth/login", json={"login": "mllp01", "password": "mllp01"})
    return res.json()["token"]


def test_ingest_sample_oru(client):
    token = _token(client)
    res = client.post(
        "/api/ingest/sample_oru",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["report"]["control_id"] == "SAMPLE001"


def test_seg_catalog_api(client):
    token = _token(client)
    res = client.get("/api/seg_catalog", headers={"Authorization": f"Bearer {token}"})
    assert res.status_code == 200
    assert res.json()["summary"]["total"] == 15