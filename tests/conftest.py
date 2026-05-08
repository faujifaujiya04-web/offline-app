import pytest
from fastapi.testclient import TestClient
from app.main import app

@pytest.fixture(scope="module")
def client():
    return TestClient(app)

@pytest.fixture(scope="module")
def auth_token(client):
    r = client.post("/api/v1/auth/login", json={"email": "rahul@demo.com", "password": "demo123"})
    assert r.status_code == 200
    return r.json()["access_token"]

@pytest.fixture(scope="module")
def admin_token(client):
    r = client.post("/api/v1/auth/login", json={"email": "admin@securepay.com", "password": "demo123"})
    assert r.status_code == 200
    return r.json()["access_token"]

def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}
