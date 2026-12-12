def test_login_success(client):
    res = client.post("/api/auth/login", json={"login": "mllp01", "password": "mllp01"})
    assert res.status_code == 200
    body = res.json()
    assert body["ok"] is True
    assert body["token"]


def test_login_bad_password(client):
    res = client.post("/api/auth/login", json={"login": "mllp01", "password": "wrong"})
    assert res.json()["ok"] is False