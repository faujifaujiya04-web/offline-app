from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.transaction import OfflineToken
from app.utils.dependencies import get_current_user
from app.utils.security import sign_offline_token, verify_offline_token, hash_token, generate_reference_id
from app.services.notification_service import create_notification
from pydantic import BaseModel
from datetime import datetime, timedelta
import json

router = APIRouter(prefix="/api/v1/offline", tags=["Offline"])


class CreateTokenRequest(BaseModel):
    amount: float
    expires_minutes: int = 60


class RedeemTokenRequest(BaseModel):
    token_data: str
    signature: str


@router.post("/create-token")
def create_token(req: CreateTokenRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    user.balance -= req.amount
    token_payload = {
        "creator_id": user.id, "amount": req.amount,
        "created_at": datetime.utcnow().isoformat(), "reference": generate_reference_id(),
    }
    token_data = json.dumps(token_payload)
    signature = sign_offline_token(token_payload)

    offline_token = OfflineToken(
        creator_id=user.id, amount=req.amount, token_data=token_data,
        token_hash=hash_token(token_data), signature=signature,
        expires_at=datetime.utcnow() + timedelta(minutes=req.expires_minutes),
    )
    db.add(offline_token)
    db.commit()
    return {"token_data": token_data, "signature": signature, "amount": req.amount, "new_balance": user.balance}


@router.post("/redeem-token")
def redeem_token(req: RedeemTokenRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    try:
        payload = json.loads(req.token_data)
    except json.JSONDecodeError:
        raise HTTPException(status_code=400, detail="Invalid token data")
    if not verify_offline_token(payload, req.signature):
        raise HTTPException(status_code=400, detail="Invalid signature")

    token_h = hash_token(req.token_data)
    existing = db.query(OfflineToken).filter(OfflineToken.token_hash == token_h).first()
    if not existing:
        raise HTTPException(status_code=404, detail="Token not found")
    if existing.is_redeemed:
        raise HTTPException(status_code=400, detail="Token already redeemed")
    if existing.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="Token expired")

    existing.is_redeemed = True
    existing.redeemed_by = user.id
    existing.redeemed_at = datetime.utcnow()
    user.balance += existing.amount
    db.commit()
    create_notification(db, user.id, "Token Redeemed! 💰", f"₹{existing.amount:,.2f} added", "payment")
    return {"status": "success", "amount": existing.amount, "new_balance": user.balance}


@router.get("/pending")
def pending_tokens(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    tokens = db.query(OfflineToken).filter(OfflineToken.creator_id == user.id, OfflineToken.is_redeemed == False).all()
    return [{"id": t.id, "amount": t.amount, "expires_at": str(t.expires_at)} for t in tokens]


@router.post("/sync")
def sync_transactions(transactions: list, user: User = Depends(get_current_user)):
    return {"synced_count": len(transactions), "status": "ok"}
