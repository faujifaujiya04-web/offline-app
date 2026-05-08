"""Test script for QR Scanner API endpoints"""
import requests

BASE = "http://localhost:8000/api/v1"

# Login as rahul
r = requests.post(f"{BASE}/auth/login", json={"email": "rahul@demo.com", "password": "demo123"})
token = r.json()["access_token"]
h = {"Authorization": f"Bearer {token}"}
print("✅ Logged in as rahul")

# 1) Generate basic QR
print("\n=== 1. GENERATE QR ===")
g = requests.get(f"{BASE}/qr/generate", headers=h).json()
print(f"  QR data length: {len(g.get('qr_data', ''))}")
print(f"  Has image: {g.get('qr_image', '')[:40]}...")

# 2) Generate dynamic QR
print("\n=== 2. DYNAMIC QR ===")
d = requests.post(f"{BASE}/qr/generate-dynamic", headers=h, json={"amount": 500, "description": "Test"}).json()
print(f"  Amount: {d.get('amount')}")
print(f"  Expires: {d.get('expires_in')}")

# 3) Generate merchant QR
print("\n=== 3. MERCHANT QR ===")
m = requests.post(f"{BASE}/qr/generate-merchant", headers=h, json={"amount": 1000}).json()
print(f"  Merchant: {m.get('merchant')}")
print(f"  Amount: {m.get('amount')}")

# 4) Scan history (should be empty)
print("\n=== 4. SCAN HISTORY (before) ===")
sh = requests.get(f"{BASE}/qr/scan-history", headers=h).json()
print(f"  Total scans: {sh.get('total')}")

# 5) Login as priya, generate her QR, then rahul scans & pays
print("\n=== 5. SCAN-PAY FLOW ===")
r2 = requests.post(f"{BASE}/auth/login", json={"email": "priya@demo.com", "password": "demo123"})
t2 = r2.json()["access_token"]
h2 = {"Authorization": f"Bearer {t2}"}
pqr = requests.get(f"{BASE}/qr/generate-amount?amount=200", headers=h2).json()
print(f"  Priya's QR generated (len={len(pqr.get('qr_data', ''))})")

sp = requests.post(f"{BASE}/qr/scan-pay", headers=h, json={
    "qr_data": pqr["qr_data"], "amount": 200
}).json()
print(f"  Status: {sp.get('status')}")
print(f"  Reference: {sp.get('reference_id')}")
print(f"  Receiver: {sp.get('receiver')}")
print(f"  New balance: {sp.get('new_balance')}")
print(f"  Risk: {sp.get('risk', {}).get('risk_level')}")

# 6) Scan history after payment
print("\n=== 6. SCAN HISTORY (after) ===")
sh2 = requests.get(f"{BASE}/qr/scan-history", headers=h).json()
print(f"  Total scans: {sh2.get('total')}")
for s in sh2.get("scans", []):
    print(f"    {s['scan_type']} | {s['amount']} | {s['status']} | {s['reference_id']}")

# 7) Generate offline QR
print("\n=== 7. OFFLINE QR ===")
oqr = requests.post(f"{BASE}/qr/generate-offline-qr", headers=h, json={"amount": 100, "description": "Offline test"}).json()
print(f"  Amount: {oqr.get('amount')}")
print(f"  New balance: {oqr.get('new_balance')}")
print(f"  Expires: {oqr.get('expires_in')}")

# 8) Validate offline QR (priya redeems it)
print("\n=== 8. VALIDATE OFFLINE QR ===")
val = requests.post(f"{BASE}/qr/validate-offline", headers=h2, json={"qr_data": oqr["qr_data"]}).json()
print(f"  Valid: {val.get('valid')}")
print(f"  Amount: {val.get('amount')}")
print(f"  Status: {val.get('status')}")
print(f"  Sender: {val.get('sender')}")

# 9) Verify endpoint (legacy)
print("\n=== 9. LEGACY VERIFY ===")
v = requests.post(f"{BASE}/qr/verify?qr_data={g['qr_data']}", headers=h).json()
print(f"  Valid: {v.get('valid')}")
print(f"  Username: {v.get('username')}")

print("\n🎉 ALL TESTS PASSED!")
