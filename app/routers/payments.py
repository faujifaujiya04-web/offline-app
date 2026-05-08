from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.dependencies import get_current_user
from app.utils.security import generate_reference_id
from app.services.fraud_service import assess_risk
from app.services.notification_service import create_notification
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

router = APIRouter(prefix="/api/v1/payments", tags=["Payments"])


class SendRequest(BaseModel):
    receiver_username: str
    amount: float
    description: Optional[str] = ""
    category: Optional[str] = "other"


class BankTransferRequest(BaseModel):
    bank_name: str
    account_number: str
    ifsc: str
    amount: float
    description: Optional[str] = ""


class CardPayRequest(BaseModel):
    card_id: int
    amount: float
    merchant_name: str


class NFCPayRequest(BaseModel):
    amount: float
    merchant_name: str


class MerchantPayRequest(BaseModel):
    merchant_id: int
    amount: float


@router.post("/send")
def send_money(req: SendRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    receiver = db.query(User).filter(User.username == req.receiver_username).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="Receiver not found")
    if receiver.id == user.id:
        raise HTTPException(status_code=400, detail="Cannot send to yourself")

    # Fraud check
    risk = assess_risk(db, user.id, req.amount)
    status = "flagged" if risk["should_block"] else "success"

    if not risk["should_block"]:
        user.balance -= req.amount
        receiver.balance += req.amount

    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=user.id,
        receiver_id=receiver.id,
        amount=req.amount,
        tx_type="send",
        status=status,
        reference_id=ref_id,
        description=req.description or f"Sent to {receiver.username}",
        category=req.category,
        risk_score=risk["risk_score"],
    )
    db.add(tx)
    db.commit()

    if not risk["should_block"]:
        create_notification(db, receiver.id, "Money Received! 💸", f"₹{req.amount:,.2f} from {user.username}", "payment")
        create_notification(db, user.id, "Money Sent ✅", f"₹{req.amount:,.2f} to {receiver.username}", "payment")

    return {
        "status": status,
        "reference_id": ref_id,
        "amount": req.amount,
        "receiver": receiver.username,
        "new_balance": user.balance,
        "risk": risk,
    }


@router.post("/request")
def request_money(
    receiver_username: str,
    amount: float,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    receiver = db.query(User).filter(User.username == receiver_username).first()
    if not receiver:
        raise HTTPException(status_code=404, detail="User not found")

    create_notification(db, receiver.id, "Payment Request 📨",
                        f"{user.username} is requesting ₹{amount:,.2f}", "payment")
    return {"message": "Payment request sent", "amount": amount, "to": receiver_username}


@router.post("/bank-transfer")
def bank_transfer(req: BankTransferRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    user.balance -= req.amount
    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=user.id,
        receiver_id=0,
        amount=req.amount,
        tx_type="bank_transfer",
        status="success",
        reference_id=ref_id,
        description=f"Bank transfer to {req.bank_name}",
        category="transfer",
    )
    db.add(tx)
    db.commit()
    create_notification(db, user.id, "Bank Transfer ✅", f"₹{req.amount:,.2f} transferred to {req.bank_name}", "payment")
    return {"status": "success", "reference_id": ref_id, "new_balance": user.balance}


@router.post("/card-pay")
def card_pay(req: CardPayRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=user.id, receiver_id=0, amount=req.amount,
        tx_type="card_pay", status="success", reference_id=ref_id,
        description=f"Card payment to {req.merchant_name}", category="shopping",
    )
    db.add(tx)
    db.commit()
    return {"status": "success", "reference_id": ref_id, "merchant": req.merchant_name}


@router.post("/nfc")
def nfc_pay(req: NFCPayRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    user.balance -= req.amount
    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=user.id, receiver_id=0, amount=req.amount,
        tx_type="nfc", status="success", reference_id=ref_id,
        description=f"NFC payment at {req.merchant_name}", category="shopping",
    )
    db.add(tx)
    db.commit()
    return {"status": "success", "reference_id": ref_id, "new_balance": user.balance}


@router.post("/merchant")
def pay_merchant(req: MerchantPayRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.models.merchant import Merchant
    merchant = db.query(Merchant).filter(Merchant.id == req.merchant_id).first()
    if not merchant:
        raise HTTPException(status_code=404, detail="Merchant not found")
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    merchant_user = db.query(User).filter(User.id == merchant.user_id).first()
    user.balance -= req.amount
    if merchant_user:
        merchant_user.balance += req.amount
    merchant.total_sales += req.amount
    merchant.total_transactions += 1

    ref_id = generate_reference_id()
    tx = Transaction(
        sender_id=user.id, receiver_id=merchant.user_id, amount=req.amount,
        tx_type="merchant", status="success", reference_id=ref_id,
        description=f"Payment to {merchant.business_name}", category="shopping",
    )
    db.add(tx)
    db.commit()
    create_notification(db, user.id, "Payment Complete ✅", f"₹{req.amount:,.2f} paid to {merchant.business_name}", "payment")
    return {"status": "success", "reference_id": ref_id, "merchant": merchant.business_name, "new_balance": user.balance}


@router.get("/history")
def transaction_history(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    tx_type: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Transaction).filter(
        (Transaction.sender_id == user.id) | (Transaction.receiver_id == user.id)
    )
    if tx_type:
        query = query.filter(Transaction.tx_type == tx_type)

    total = query.count()
    transactions = query.order_by(Transaction.created_at.desc()).offset((page - 1) * limit).limit(limit).all()

    return {
        "total": total,
        "page": page,
        "transactions": [
            {
                "id": t.id,
                "amount": t.amount,
                "type": t.tx_type,
                "status": t.status,
                "description": t.description,
                "category": t.category,
                "reference_id": t.reference_id,
                "is_credit": t.receiver_id == user.id,
                "created_at": str(t.created_at),
            }
            for t in transactions
        ],
    }
