from tests.conftest import auth_headers

def test_send_money(client, auth_token):
    r = client.post("/api/v1/payments/send", json={"receiver_username": "priya", "amount": 100, "description": "Test payment"}, headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert r.json()["status"] in ("success", "flagged")

def test_send_insufficient(client, auth_token):
    r = client.post("/api/v1/payments/send", json={"receiver_username": "priya", "amount": 999999999}, headers=auth_headers(auth_token))
    assert r.status_code == 400

def test_history(client, auth_token):
    r = client.get("/api/v1/payments/history?limit=5", headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "transactions" in r.json()

def test_wallet_balance(client, auth_token):
    r = client.get("/api/v1/wallet/balance", headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "balance" in r.json()

def test_add_money(client, auth_token):
    r = client.post("/api/v1/wallet/add-money", json={"amount": 500}, headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert r.json()["new_balance"] > 0

def test_offline_token_create(client, auth_token):
    r = client.post("/api/v1/offline/create-token", json={"amount": 50}, headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "token_data" in r.json()
    assert "signature" in r.json()

def test_offline_pending(client, auth_token):
    r = client.get("/api/v1/offline/pending", headers=auth_headers(auth_token))
    assert r.status_code == 200

def test_qr_generate(client, auth_token):
    r = client.get("/api/v1/qr/generate", headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "qr_image" in r.json()

def test_budget_status(client, auth_token):
    r = client.get("/api/v1/budget/status", headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "budgets" in r.json()

def test_budget_set(client, auth_token):
    r = client.post("/api/v1/budget/set", json={"category": "food", "limit_amount": 3000}, headers=auth_headers(auth_token))
    assert r.status_code == 200

def test_savings_goal(client, auth_token):
    r = client.post("/api/v1/budget/goal", json={"goal_name": "Test Goal", "target_amount": 10000}, headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "goal_id" in r.json()

def test_rewards_spin(client, auth_token):
    r = client.post("/api/v1/rewards/spin", json={}, headers=auth_headers(auth_token))
    assert r.status_code == 200
    assert "prize" in r.json()

def test_rewards_scratch(client, auth_token):
    r = client.post("/api/v1/rewards/scratch", json={}, headers=auth_headers(auth_token))
    assert r.status_code == 200

def test_analytics_spending(client, auth_token):
    r = client.get("/api/v1/analytics/spending", headers=auth_headers(auth_token))
    assert r.status_code == 200

def test_notifications(client, auth_token):
    r = client.get("/api/v1/notifications/", headers=auth_headers(auth_token))
    assert r.status_code == 200

def test_admin_stats(client, admin_token):
    r = client.get("/api/v1/admin/stats", headers=auth_headers(admin_token))
    assert r.status_code == 200
    assert "total_users" in r.json()

def test_admin_fraud(client, admin_token):
    r = client.get("/api/v1/admin/fraud-alerts", headers=auth_headers(admin_token))
    assert r.status_code == 200

def test_bills_providers(client):
    r = client.get("/api/v1/bills/providers")
    assert r.status_code == 200
    assert "bills" in r.json()

def test_leaderboard(client):
    r = client.get("/api/v1/rewards/leaderboard")
    assert r.status_code == 200
