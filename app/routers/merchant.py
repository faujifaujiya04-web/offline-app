from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.merchant import Merchant, Invoice, MerchantSubscription
from app.models.transaction import Transaction
from app.utils.dependencies import get_current_user, require_merchant
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
import json

router = APIRouter(prefix="/api/v1/merchant", tags=["Merchant"])


class CreateInvoiceRequest(BaseModel):
    customer_name: str
    amount: float
    items: str
    due_days: int = 7


@router.get("/dashboard")
def merchant_dashboard(user: User = Depends(require_merchant), db: Session = Depends(get_db)):
    merchant = db.query(Merchant).filter(Merchant.user_id == user.id).first()
    if not merchant:
        merchant = Merchant(user_id=user.id, business_name=f"{user.username}'s Business", business_type="retail")
        db.add(merchant)
        db.commit()
        db.refresh(merchant)
    recent = db.query(Transaction).filter(Transaction.receiver_id == user.id).order_by(Transaction.created_at.desc()).limit(10).all()
    return {
        "business_name": merchant.business_name,
        "total_sales": merchant.total_sales,
        "total_transactions": merchant.total_transactions,
        "recent": [{"amount": t.amount, "desc": t.description, "date": str(t.created_at)} for t in recent],
    }


@router.get("/transactions")
def merchant_transactions(user: User = Depends(require_merchant), db: Session = Depends(get_db)):
    txns = db.query(Transaction).filter(Transaction.receiver_id == user.id).order_by(Transaction.created_at.desc()).limit(50).all()
    return [{"id": t.id, "amount": t.amount, "type": t.tx_type, "desc": t.description, "date": str(t.created_at)} for t in txns]


@router.post("/invoice")
def create_invoice(req: CreateInvoiceRequest, user: User = Depends(require_merchant), db: Session = Depends(get_db)):
    merchant = db.query(Merchant).filter(Merchant.user_id == user.id).first()
    from datetime import timedelta
    inv = Invoice(
        merchant_id=merchant.id if merchant else 0, customer_name=req.customer_name,
        amount=req.amount, items_json=req.items,
        due_date=datetime.utcnow() + timedelta(days=req.due_days),
    )
    db.add(inv)
    db.commit()
    return {"message": "Invoice created", "invoice_id": inv.id, "amount": req.amount}


@router.get("/invoices")
def list_invoices(user: User = Depends(require_merchant), db: Session = Depends(get_db)):
    merchant = db.query(Merchant).filter(Merchant.user_id == user.id).first()
    if not merchant:
        return []
    invoices = db.query(Invoice).filter(Invoice.merchant_id == merchant.id).order_by(Invoice.created_at.desc()).limit(50).all()
    return [{"id": i.id, "customer": i.customer_name, "amount": i.amount, "status": i.status, "date": str(i.created_at)} for i in invoices]


@router.get("/analytics")
def merchant_analytics(user: User = Depends(require_merchant), db: Session = Depends(get_db)):
    from sqlalchemy import func
    from datetime import timedelta
    seven_days = datetime.utcnow() - timedelta(days=7)
    daily = []
    for i in range(7):
        day = datetime.utcnow() - timedelta(days=6-i)
        start = day.replace(hour=0, minute=0, second=0)
        end = start + timedelta(days=1)
        total = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.receiver_id == user.id, Transaction.created_at >= start, Transaction.created_at < end
        ).scalar()
        daily.append({"day": start.strftime("%a"), "amount": float(total)})
    return {"daily_sales": daily}
