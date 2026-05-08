from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from app.database import get_db
from app.models.user import User
from app.models.budget import Budget, SavingsGoal
from app.models.transaction import Transaction
from app.utils.dependencies import get_current_user
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta

router = APIRouter(prefix="/api/v1/budget", tags=["Budget"])


class SetBudgetRequest(BaseModel):
    category: str
    limit_amount: float
    period: str = "monthly"


class SavingsGoalRequest(BaseModel):
    goal_name: str
    target_amount: float
    icon: str = "🎯"
    deadline_days: Optional[int] = None


class AddSavingsRequest(BaseModel):
    goal_id: int
    amount: float


@router.post("/set")
def set_budget(req: SetBudgetRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.limit_amount <= 0:
        raise HTTPException(status_code=400, detail="Limit must be positive")

    existing = db.query(Budget).filter(
        Budget.user_id == user.id, Budget.category == req.category, Budget.period == req.period
    ).first()
    if existing:
        existing.limit_amount = req.limit_amount
        existing.is_active = True
    else:
        existing = Budget(user_id=user.id, category=req.category, limit_amount=req.limit_amount, period=req.period)
        db.add(existing)
    db.commit()
    return {"message": f"Budget set for {req.category}", "limit": req.limit_amount, "period": req.period}


@router.get("/status")
def budget_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    budgets = db.query(Budget).filter(Budget.user_id == user.id, Budget.is_active == True).all()
    if not budgets:
        return {"budgets": [], "message": "No budgets set"}

    results = []
    for b in budgets:
        if b.period == "weekly":
            start = datetime.utcnow() - timedelta(days=7)
        else:
            start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0)

        if b.category == "total":
            spent = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
                Transaction.sender_id == user.id, Transaction.created_at >= start
            ).scalar()
        else:
            spent = db.query(func.coalesce(func.sum(Transaction.amount), 0)).filter(
                Transaction.sender_id == user.id, Transaction.category == b.category, Transaction.created_at >= start
            ).scalar()

        spent = float(spent)
        pct = round((spent / b.limit_amount) * 100, 1) if b.limit_amount > 0 else 0
        results.append({
            "id": b.id, "category": b.category, "limit": b.limit_amount,
            "spent": spent, "remaining": max(0, b.limit_amount - spent),
            "percent": min(pct, 100), "period": b.period,
            "over_budget": spent > b.limit_amount,
        })
    return {"budgets": results}


@router.get("/alerts")
def budget_alerts(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    status = budget_status(user, db)
    alerts = []
    for b in status.get("budgets", []):
        if b["over_budget"]:
            alerts.append({"icon": "🚨", "text": f"{b['category'].title()}: Over budget by ₹{b['spent'] - b['limit']:,.0f}", "type": "danger", "category": b["category"]})
        elif b["percent"] >= 80:
            alerts.append({"icon": "⚠️", "text": f"{b['category'].title()}: {b['percent']}% used", "type": "warning", "category": b["category"]})
    return {"alerts": alerts, "total_alerts": len(alerts)}


@router.post("/goal")
def create_goal(req: SavingsGoalRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    deadline = datetime.utcnow() + timedelta(days=req.deadline_days) if req.deadline_days else None
    goal = SavingsGoal(
        user_id=user.id, goal_name=req.goal_name, target_amount=req.target_amount,
        icon=req.icon, deadline=deadline,
    )
    db.add(goal)
    db.commit()
    return {"message": "Goal created", "goal_id": goal.id}


@router.post("/goal/add")
def add_to_goal(req: AddSavingsRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goal = db.query(SavingsGoal).filter(SavingsGoal.id == req.goal_id, SavingsGoal.user_id == user.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if user.balance < req.amount:
        raise HTTPException(status_code=400, detail="Insufficient balance")

    user.balance -= req.amount
    goal.current_amount += req.amount
    if goal.current_amount >= goal.target_amount:
        goal.is_completed = True
    db.commit()
    return {"message": f"Added ₹{req.amount:,.0f} to {goal.goal_name}", "current": goal.current_amount, "target": goal.target_amount, "completed": goal.is_completed, "new_balance": user.balance}


@router.get("/goals")
def get_goals(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goals = db.query(SavingsGoal).filter(SavingsGoal.user_id == user.id).order_by(SavingsGoal.created_at.desc()).all()
    return [{
        "id": g.id, "name": g.goal_name, "icon": g.icon,
        "target": g.target_amount, "current": g.current_amount,
        "percent": round((g.current_amount / g.target_amount) * 100, 1) if g.target_amount > 0 else 0,
        "completed": g.is_completed,
        "deadline": str(g.deadline) if g.deadline else None,
    } for g in goals]


@router.delete("/goal/{goal_id}")
def delete_goal(goal_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    goal = db.query(SavingsGoal).filter(SavingsGoal.id == goal_id, SavingsGoal.user_id == user.id).first()
    if not goal:
        raise HTTPException(status_code=404, detail="Goal not found")
    if goal.current_amount > 0:
        user.balance += goal.current_amount
    db.delete(goal)
    db.commit()
    return {"message": "Goal deleted", "refunded": goal.current_amount}
