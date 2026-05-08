from tests.conftest import auth_headers

def test_login(client):
    r = client.post("/api/v1/auth/login", json={"email": "rahul@demo.com", "password": "demo123"})
    assert r.status_code == 200
    assert "access_token" in r.json()
    assert r.json()["user"]["username"] == "rahul"

def test_login_invalid(client):
    r = client.post("/api/v1/auth/login", json={"email": "bad@test.com", "password": "wrong"})
    assert r.status_code == 401

def test_register(client):
    r = client.post("/api/v1/auth/register", json={"username": "testuser99", "email": "test99@demo.com", "password": "test123"})
    assert r.status_code == 200
    assert r.json()["user"]["username"] == "testuser99"

def test_me(client, auth_token):
    r = client.get("/api/v1/auth/me", headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert r.json()["username"] == "rahul"

def test_set_pin(client, auth_token):
    r = client.post("/api/v1/auth/set-pin", json={"pin": "5678"}, headers=auth_headers(auth_token))
    assert r.status_code == 200

def test_verify_pin(client, auth_token):
    r = client.post("/api/v1/auth/verify-pin", json={"pin": "5678"}, headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert r.json()["verified"] == True

def test_verify_otp(client):
    r = client.post("/api/v1/auth/verify-otp", json={"phone": "9876543210"})
    assert r.status_code == 200
    assert "otp_code" in r.json()
