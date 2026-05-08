from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.dependencies import get_current_user
from app.utils.security import generate_reference_id
from app.utils.helpers import BILL_PROVIDERS, RECHARGE_PROVIDERS
from app.services.notification_service import create_notification
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/v1/bills", tags=["Bills"])


class BillPayRequest(BaseModel):
    provider: str
    account_number: str
    amount: float


class RechargeRequest(BaseModel):
    provider: str
    phone: str
    plan: float


class SubscriptionPayRequest(BaseModel):
    service_name: str
    amount: float


@router.post("/pay")
def pay_bill(req: BillPayRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    user.balance -= req.amount
    ref_id = generate_reference_id()
    tx = Transaction(sender_id=user.id, receiver_id=0, amount=req.amount, tx_type="bill",
                     status="success", reference_id=ref_id, description=f"Bill: {req.provider}", category="bills")
    db.add(tx)
    db.commit()
    create_notification(db, user.id, "Bill Paid ✅", f"₹{req.amount:,.2f} - {req.provider}", "payment")
    return {"status": "success", "reference_id": ref_id, "new_balance": user.balance}


@router.post("/recharge")
def recharge(req: RechargeRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.balance < req.plan:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    user.balance -= req.plan
    ref_id = generate_reference_id()
    tx = Transaction(sender_id=user.id, receiver_id=0, amount=req.plan, tx_type="recharge",
                     status="success", reference_id=ref_id, description=f"Recharge: {req.provider} - {req.phone}", category="bills")
    db.add(tx)
    db.commit()
    create_notification(db, user.id, "Recharge Done ✅", f"₹{req.plan:,.0f} - {req.provider}", "payment")
    return {"status": "success", "reference_id": ref_id, "new_balance": user.balance}


@router.post("/subscription")
def pay_subscription(req: SubscriptionPayRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")
    user.balance -= req.amount
    ref_id = generate_reference_id()
    tx = Transaction(sender_id=user.id, receiver_id=0, amount=req.amount, tx_type="bill",
                     status="success", reference_id=ref_id, description=f"Subscription: {req.service_name}", category="bills")
    db.add(tx)
    db.commit()
    return {"status": "success", "reference_id": ref_id, "new_balance": user.balance}


@router.get("/providers")
def get_providers():
    return {"bills": BILL_PROVIDERS, "recharge": RECHARGE_PROVIDERS}
