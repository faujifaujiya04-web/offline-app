from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.dependencies import require_admin

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


@router.get("/stats")
def platform_stats(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    total_txns = db.query(Transaction).count()
    total_volume = db.query(func.coalesce(func.sum(Transaction.amount), 0)).scalar()
    flagged = db.query(Transaction).filter(Transaction.status == "flagged").count()
    return {"total_users": total_users, "total_transactions": total_txns, "total_volume": float(total_volume), "flagged_transactions": flagged}


@router.get("/users")
def list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.created_at.desc()).limit(100).all()
    return [{"id": u.id, "username": u.username, "email": u.email, "balance": u.balance, "role": u.role, "active": u.is_active} for u in users]


@router.get("/transactions")
def all_transactions(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    txns = db.query(Transaction).order_by(Transaction.created_at.desc()).limit(100).all()
    return [{"id": t.id, "sender": t.sender_id, "receiver": t.receiver_id, "amount": t.amount, "type": t.tx_type, "status": t.status, "risk": t.risk_score, "date": str(t.created_at)} for t in txns]


@router.get("/fraud-alerts")
def fraud_alerts(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    flagged = db.query(Transaction).filter(Transaction.risk_score >= 40).order_by(Transaction.created_at.desc()).limit(50).all()
    return [{"id": t.id, "sender": t.sender_id, "amount": t.amount, "risk": t.risk_score, "status": t.status, "date": str(t.created_at)} for t in flagged]


@router.post("/freeze-user/{user_id}")
def freeze_user(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    target = db.query(User).filter(User.id == user_id).first()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")
    target.is_active = not target.is_active
    db.commit()
    status = "frozen" if not target.is_active else "unfrozen"
    return {"message": f"User {status}", "user_id": user_id, "is_active": target.is_active}
