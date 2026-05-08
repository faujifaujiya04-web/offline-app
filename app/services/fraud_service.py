from sqlalchemy.orm import Session
from app.models.transaction import Transaction
from datetime import datetime, timedelta


def assess_risk(db: Session, sender_id: int, amount: float) -> dict:
    """AI-style fraud detection using rule-based heuristics."""
    risk_score = 0.0
    flags = []

    # Rule 1: Large transaction
    if amount > 100000:
        risk_score += 40
        flags.append("Unusually large transaction amount")
    elif amount > 50000:
        risk_score += 20
        flags.append("High-value transaction")

    # Rule 2: Rapid successive transactions (more than 5 in last 5 minutes)
    five_min_ago = datetime.utcnow() - timedelta(minutes=5)
    recent_count = db.query(Transaction).filter(
        Transaction.sender_id == sender_id,
        Transaction.created_at >= five_min_ago,
    ).count()
    if recent_count >= 5:
        risk_score += 30
        flags.append(f"Rapid transactions: {recent_count} in last 5 minutes")
    elif recent_count >= 3:
        risk_score += 15
        flags.append(f"Multiple transactions: {recent_count} in last 5 minutes")

    # Rule 3: First-day large transfer
    one_day_ago = datetime.utcnow() - timedelta(days=1)
    total_sent_today = db.query(Transaction).filter(
        Transaction.sender_id == sender_id,
        Transaction.created_at >= one_day_ago,
    ).count()
    if total_sent_today == 0 and amount > 10000:
        risk_score += 25
        flags.append("Large first transaction on new account")

    # Rule 4: Round amount suspicion
    if amount >= 10000 and amount % 1000 == 0:
        risk_score += 5
        flags.append("Suspiciously round amount")

    # Determine risk level
    if risk_score >= 60:
        level = "critical"
    elif risk_score >= 40:
        level = "high"
    elif risk_score >= 20:
        level = "medium"
    else:
        level = "low"

    return {
        "risk_score": min(risk_score, 100),
        "risk_level": level,
        "flags": flags,
        "should_block": risk_score >= 60,
    }
