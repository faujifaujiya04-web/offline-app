from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction, QRScanLog
from app.models.merchant import Merchant
from app.utils.dependencies import get_current_user
from app.utils.security import generate_reference_id
from app.utils.qr_crypto import (
    encrypt_qr_payload, decrypt_qr_payload, validate_qr_expiry,
    hash_qr_payload, generate_nonce, OFFLINE_QR_TTL_MINUTES,
)
from app.services.fraud_service import assess_risk
from app.services.notification_service import create_notification
from pydantic import BaseModel
from typing import Optional, List
import qrcode
import io
import base64
import json
from datetime import datetime

router = APIRouter(prefix="/api/v1/qr", tags=["QR Scanner"])


# ── Pydantic Schemas ─────────────────────────────────────────

class ScanPayRequest(BaseModel):
    qr_data: str  # raw scanned string (base64 encoded payload OR plain JSON)
    amount: Optional[float] = None  # override amount if QR doesn't include one
    is_offline: bool = False


class GenerateMerchantQRRequest(BaseModel):
    amount: Optional[float] = None
    description: Optional[str] = ""


class GenerateDynamicQRRequest(BaseModel):
    amount: float
    description: Optional[str] = ""
    is_offline: bool = False


class OfflineValidateRequest(BaseModel):
    qr_data: str


class MultiPayRequest(BaseModel):
    qr_data: str
    splits: List[dict]  # [{"username": "x", "amount": 100}, ...]


# ── Helper: make base64 QR image ─────────────────────────────

def _make_qr_image(data: str) -> str:
    """Generate a QR code PNG and return as data-URI base64 string."""
    img = qrcode.make(data, box_size=8, border=2)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()
    return f"data:image/png;base64,{b64}"


# ── 1) Basic QR Generation (kept for backward compat) ────────

@router.get("/generate")
def generate_qr(user: User = Depends(get_current_user)):
    """Generate a simple payment QR for the current user."""
    payload = {
        "user_id": user.id,
        "username": user.username,
        "type": "pay",
    }
    encoded = encrypt_qr_payload(payload)
    return {
        "qr_image": _make_qr_image(encoded),
        "qr_data": encoded,
    }


@router.get("/generate-amount")
def generate_qr_amount(amount: float, user: User = Depends(get_current_user)):
    """Generate a QR with a fixed amount."""
    payload = {
        "user_id": user.id,
        "username": user.username,
        "amount": amount,
        "type": "pay",
    }
    encoded = encrypt_qr_payload(payload)
    return {
        "qr_image": _make_qr_image(encoded),
        "qr_data": encoded,
        "amount": amount,
    }


# ── 2) Scan & Pay ────────────────────────────────────────────

@router.post("/scan-pay")
def scan_pay(
    req: ScanPayRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Process a scanned QR code: decrypt → validate → fraud-check → transfer.
    Supports both encrypted payloads and legacy plain-JSON QR codes.
    """
    # Try decrypting the payload (new encrypted format)
    payload = decrypt_qr_payload(req.qr_data)

    # Fallback: try parsing as plain JSON (legacy QR codes)
    if payload is None:
        try:
            payload = json.loads(req.qr_data)
        except Exception:
            _log_scan(db, user.id, None, None, 0, "pay", req.qr_data, "failed", 0, req.is_offline)
            raise HTTPException(status_code=400, detail="Invalid or tampered QR code")

    # Check expiry (only for encrypted QRs that have timestamps)
    if "timestamp" in payload and not validate_qr_expiry(payload):
        _log_scan(db, user.id, payload.get("user_id"), None, 0, "pay", req.qr_data, "failed", 0, req.is_offline)
        raise HTTPException(status_code=400, detail="QR code has expired")

    # Determine receiver
    receiver_id = payload.get("user_id")
    if not receiver_id:
        raise HTTPException(status_code=400, detail="QR code missing receiver info")

    receiver = db.query(User).filter(User.id == receiver_id).first()
    if not receiver:
        _log_scan(db, user.id, receiver_id, None, 0, "pay", req.qr_data, "failed", 0, req.is_offline)
        raise HTTPException(status_code=404, detail="Payee not found")

    if receiver.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot pay yourself")

    # Determine amount
    amount = req.amount or payload.get("amount")
    if not amount or amount <= 0:
        raise HTTPException(status_code=400, detail="Amount is required")

    if user.balance < amount:
        _log_scan(db, user.id, receiver.id, None, amount, "pay", req.qr_data, "failed", 0, req.is_offline)
        raise HTTPException(status_code=400, detail="Insufficient balance")

    # AI Fraud check
    risk = assess_risk(db, user.id, amount)
    if risk["should_block"]:
        _log_scan(db, user.id, receiver.id, None, amount, "pay", req.qr_data, "fraud_blocked", risk["risk_score"], req.is_offline)
        return {
            "status": "fraud_blocked",
            "message": "Transaction flagged by AI fraud detection",
            "risk": risk,
        }

    # Process payment
    user.balance -= amount
    receiver.balance += amount

    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=user.id,
        receiver_id=receiver.id,
        amount=amount,
        tx_type="qr_pay",
        status="success",
        reference_id=ref_id,
        description=f"QR payment to {receiver.username}",
        category="transfer",
        risk_score=risk["risk_score"],
    )
    db.add(tx)

    # Log the scan
    _log_scan(db, user.id, receiver.id, None, amount, "pay", req.qr_data, "success", risk["risk_score"], req.is_offline, ref_id)

    db.commit()

    # Notifications
    create_notification(db, receiver.id, "QR Payment Received! 📱💸",
                        f"₹{amount:,.2f} from {user.username}", "payment")
    create_notification(db, user.id, "QR Payment Sent ✅",
                        f"₹{amount:,.2f} to {receiver.username}", "payment")

    return {
        "status": "success",
        "reference_id": ref_id,
        "amount": amount,
        "receiver": receiver.username,
        "receiver_avatar": receiver.avatar if hasattr(receiver, 'avatar') else "👤",
        "new_balance": user.balance,
        "risk": risk,
        "timestamp": datetime.utcnow().isoformat(),
    }


# ── 3) Merchant QR ───────────────────────────────────────────

@router.post("/generate-merchant")
def generate_merchant_qr(
    req: GenerateMerchantQRRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a merchant-specific QR code with business details."""
    merchant = db.query(Merchant).filter(Merchant.user_id == user.id).first()
    if not merchant:
        # Auto-create a merchant profile
        merchant = Merchant(
            user_id=user.id,
            business_name=f"{user.username}'s Business",
            business_type="retail",
        )
        db.add(merchant)
        db.commit()
        db.refresh(merchant)

    payload = {
        "user_id": user.id,
        "merchant_id": merchant.id,
        "business_name": merchant.business_name,
        "type": "merchant",
    }
    if req.amount:
        payload["amount"] = req.amount
    if req.description:
        payload["description"] = req.description

    encoded = encrypt_qr_payload(payload)
    return {
        "qr_image": _make_qr_image(encoded),
        "qr_data": encoded,
        "merchant": merchant.business_name,
        "amount": req.amount,
    }


# ── 4) Dynamic QR ────────────────────────────────────────────

@router.post("/generate-dynamic")
def generate_dynamic_qr(
    req: GenerateDynamicQRRequest,
    user: User = Depends(get_current_user),
):
    """Generate a dynamic QR with encrypted payload + signature."""
    payload = {
        "user_id": user.id,
        "username": user.username,
        "amount": req.amount,
        "type": "dynamic",
        "description": req.description or "",
    }
    encoded = encrypt_qr_payload(payload)
    return {
        "qr_image": _make_qr_image(encoded),
        "qr_data": encoded,
        "amount": req.amount,
        "expires_in": "15 minutes",
    }


# ── 5) Offline QR Token ──────────────────────────────────────

@router.post("/generate-offline-qr")
def generate_offline_qr(
    req: GenerateDynamicQRRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Generate a self-contained offline QR token that can be validated
    without server connectivity. Debits the sender's balance immediately.
    """
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    user.balance -= req.amount

    payload = {
        "user_id": user.id,
        "username": user.username,
        "amount": req.amount,
        "type": "offline",
        "description": req.description or "Offline QR payment",
        "offline_token_id": generate_nonce(),
    }
    encoded = encrypt_qr_payload(payload)
    db.commit()

    return {
        "qr_image": _make_qr_image(encoded),
        "qr_data": encoded,
        "amount": req.amount,
        "new_balance": user.balance,
        "expires_in": "24 hours",
    }


@router.post("/validate-offline")
def validate_offline_qr(
    req: OfflineValidateRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Validate an offline QR token: verify signature + check expiry.
    If valid and not yet synced, credit the receiver.
    """
    payload = decrypt_qr_payload(req.qr_data)
    if payload is None:
        raise HTTPException(status_code=400, detail="Invalid or tampered offline QR")

    if not validate_qr_expiry(payload, OFFLINE_QR_TTL_MINUTES):
        raise HTTPException(status_code=400, detail="Offline QR has expired")

    # Check for duplicate redemption
    payload_hash = hash_qr_payload(req.qr_data)
    existing = db.query(QRScanLog).filter(
        QRScanLog.qr_payload_hash == payload_hash,
        QRScanLog.status == "success",
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="This offline QR has already been redeemed")

    amount = payload.get("amount", 0)
    sender_id = payload.get("user_id")

    # Credit receiver
    user.balance += amount

    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=sender_id,
        receiver_id=user.id,
        amount=amount,
        tx_type="offline_qr",
        status="success",
        reference_id=ref_id,
        description=payload.get("description", "Offline QR redemption"),
        category="transfer",
    )
    db.add(tx)

    _log_scan(db, user.id, sender_id, None, amount, "offline", req.qr_data, "success", 0, True, ref_id)
    db.commit()

    create_notification(db, user.id, "Offline QR Redeemed! 💰",
                        f"₹{amount:,.2f} received", "payment")

    return {
        "status": "success",
        "valid": True,
        "amount": amount,
        "sender": payload.get("username", "Unknown"),
        "reference_id": ref_id,
        "new_balance": user.balance,
    }


# ── 6) Scan History ───────────────────────────────────────────

@router.get("/scan-history")
def scan_history(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return paginated scan history for the current user."""
    query = db.query(QRScanLog).filter(QRScanLog.scanner_id == user.id)
    total = query.count()
    scans = query.order_by(QRScanLog.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    return {
        "total": total,
        "page": page,
        "scans": [
            {
                "id": s.id,
                "amount": s.amount,
                "scan_type": s.scan_type,
                "status": s.status,
                "fraud_score": s.fraud_score,
                "is_offline": s.is_offline,
                "reference_id": s.reference_id,
                "created_at": str(s.created_at),
            }
            for s in scans
        ],
    }


# ── 7) Multi-Pay QR (Bill Split) ─────────────────────────────

@router.post("/multi-pay")
def multi_pay(
    req: MultiPayRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Process a multi-payment QR that splits across multiple recipients."""
    payload = decrypt_qr_payload(req.qr_data)
    if payload is None:
        try:
            payload = json.loads(req.qr_data)
        except Exception:
            raise HTTPException(status_code=400, detail="Invalid QR data")

    results = []
    total = sum(s.get("amount", 0) for s in req.splits)

    if user.balance < total:
        raise HTTPException(status_code=400, detail=f"Insufficient balance for total ₹{total:,.2f}")

    for split in req.splits:
        username = split.get("username", "")
        amount = split.get("amount", 0)
        if not username or amount <= 0:
            results.append({"username": username, "status": "skipped", "reason": "invalid"})
            continue

        receiver = db.query(User).filter(User.username == username).first()
        if not receiver or receiver.id == user.id:
            results.append({"username": username, "status": "failed", "reason": "user not found"})
            continue

        user.balance -= amount
        receiver.balance += amount
        ref_id = generate_reference_id()
        tx = Transaction(
            sender_id=user.id, receiver_id=receiver.id, amount=amount,
            tx_type="multi_qr", status="success", reference_id=ref_id,
            description=f"Split payment to {username}", category="transfer",
        )
        db.add(tx)
        results.append({"username": username, "status": "success", "amount": amount, "ref": ref_id})

    _log_scan(db, user.id, None, None, total, "multi", req.qr_data, "success", 0, False)
    db.commit()

    return {"status": "success", "total": total, "splits": results, "new_balance": user.balance}


# ── 8) Legacy verify endpoint ────────────────────────────────

@router.post("/verify")
def verify_qr(qr_data: str, db: Session = Depends(get_db)):
    """Legacy QR verification endpoint (backward compatible)."""
    # Try encrypted format first
    payload = decrypt_qr_payload(qr_data)
    if payload:
        uid = payload.get("user_id")
        u = db.query(User).filter(User.id == uid).first()
        if u:
            return {"valid": True, "username": u.username, "user_id": u.id,
                    "amount": payload.get("amount"), "type": payload.get("type")}

    # Fallback to plain JSON
    try:
        parsed = json.loads(qr_data)
        u = db.query(User).filter(User.id == parsed.get("user_id")).first()
        if not u:
            return {"valid": False, "error": "User not found"}
        return {"valid": True, "username": u.username, "user_id": u.id, "amount": parsed.get("amount")}
    except Exception:
        return {"valid": False, "error": "Invalid QR data"}


# ── Internal helper ───────────────────────────────────────────

def _log_scan(
    db: Session, scanner_id: int, scanned_user_id=None,
    merchant_id=None, amount: float = 0, scan_type: str = "",
    qr_data: str = "", status: str = "success", fraud_score: float = 0,
    is_offline: bool = False, reference_id=None,
):
    """Record a QR scan event in the database."""
    log = QRScanLog(
        scanner_id=scanner_id,
        scanned_user_id=scanned_user_id,
        merchant_id=merchant_id,
        amount=amount,
        scan_type=scan_type,
        qr_payload_hash=hash_qr_payload(qr_data) if qr_data else None,
        status=status,
        fraud_score=fraud_score,
        is_offline=is_offline,
        synced=not is_offline,
        reference_id=reference_id,
    )
    db.add(log)
