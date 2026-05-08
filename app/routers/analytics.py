from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction
from app.utils.dependencies import get_current_user
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/v1/analytics", tags=["Analytics"])


@router.get("/spending")
def spending_breakdown(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    thirty_days = datetime.utcnow() - timedelta(days=30)
    txns = db.query(Transaction).filter(
        Transaction.sender_id == user.id, Transaction.created_at >= thirty_days
    ).all()
    categories = {}
    for t in txns:
        cat = t.category or "other"
        categories[cat] = categories.get(cat, 0) + t.amount
    total = sum(categories.values())
    return {
        "period": "30 days",
        "total_spent": total,
        "categories": [{"name": k, "amount": v, "percent": round(v/total*100, 1) if total else 0} for k, v in categories.items()],
    }


@router.get("/monthly")
def monthly_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    months = []
    for i in range(6):
        start = datetime.utcnow().replace(day=1) - timedelta(days=30*i)
        end = start + timedelta(days=30)
        sent = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.sender_id == user.id, Transaction.created_at >= start, Transaction.created_at < end
        ).scalar()
        received = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
            Transaction.receiver_id == user.id, Transaction.created_at >= start, Transaction.created_at < end
        ).scalar()
        months.append({"month": start.strftime("%b %Y"), "sent": float(sent), "received": float(received)})
    return {"months": list(reversed(months))}


@router.get("/insights")
def spending_insights(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    thirty_days = datetime.utcnow() - timedelta(days=30)
    prev_thirty = thirty_days - timedelta(days=30)
    current = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.sender_id == user.id, Transaction.created_at >= thirty_days
    ).scalar()
    previous = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
        Transaction.sender_id == user.id, Transaction.created_at >= prev_thirty, Transaction.created_at < thirty_days
    ).scalar()
    change = ((float(current) - float(previous)) / float(previous) * 100) if float(previous) > 0 else 0
    insights = []
    if change > 20:
        insights.append({"icon": "📈", "text": f"Spending up {change:.0f}% vs last month", "type": "warning"})
    elif change < -10:
        insights.append({"icon": "📉", "text": f"Great! Spending down {abs(change):.0f}%", "type": "success"})
    tx_count = db.query(Transaction).filter(Transaction.sender_id == user.id, Transaction.created_at >= thirty_days).count()
    insights.append({"icon": "📊", "text": f"{tx_count} transactions this month", "type": "info"})
    insights.append({"icon": "💰", "text": f"Current balance: ₹{user.balance:,.2f}", "type": "info"})
    if user.login_streak >= 7:
        insights.append({"icon": "🔥", "text": f"{user.login_streak}-day login streak!", "type": "success"})
    return {"insights": insights, "current_spending": float(current), "previous_spending": float(previous), "change_percent": round(change, 1)}
