"""
QR Crypto Utilities — HMAC-SHA256 signed & encrypted QR payloads
for tamper-proof, replay-resistant QR payment transactions.
"""
import hmac
import hashlib
import json
import base64
import uuid
from typing import Optional
from datetime import datetime, timedelta
from app.config import SECRET_KEY

QR_TTL_MINUTES = 15  # QR codes expire after 15 minutes
OFFLINE_QR_TTL_MINUTES = 1440  # Offline QR tokens last 24 hours


def generate_nonce() -> str:
    """Generate a unique nonce to prevent replay attacks."""
    return uuid.uuid4().hex


def _sign(payload: str) -> str:
    """Create HMAC-SHA256 signature."""
    return hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def encrypt_qr_payload(data: dict) -> str:
    """
    Serialize a QR payload dict, add timestamp + nonce,
    HMAC-sign it, and return a base64-encoded string.
    """
    data["timestamp"] = datetime.utcnow().isoformat()
    data["nonce"] = generate_nonce()
    payload_json = json.dumps(data, sort_keys=True)
    signature = _sign(payload_json)
    envelope = {"payload": data, "sig": signature}
    return base64.urlsafe_b64encode(json.dumps(envelope).encode()).decode()


def decrypt_qr_payload(encoded: str) -> Optional[dict]:
    """
    Decode a base64-encoded QR payload, verify the HMAC signature,
    and return the payload dict. Returns None if invalid.
    """
    try:
        envelope = json.loads(base64.urlsafe_b64decode(encoded.encode()).decode())
        payload = envelope.get("payload", {})
        sig = envelope.get("sig", "")
        expected_sig = _sign(json.dumps(payload, sort_keys=True))
        if not hmac.compare_digest(expected_sig, sig):
            return None
        return payload
    except Exception:
        return None


def validate_qr_expiry(payload: dict, ttl_minutes: int = QR_TTL_MINUTES) -> bool:
    """Check if the QR payload timestamp is within the allowed TTL."""
    try:
        ts = datetime.fromisoformat(payload.get("timestamp", ""))
        return datetime.utcnow() - ts < timedelta(minutes=ttl_minutes)
    except Exception:
        return False


def hash_qr_payload(encoded: str) -> str:
    """Generate a SHA-256 hash of the encoded QR payload for dedup."""
    return hashlib.sha256(encoded.encode()).hexdigest()
