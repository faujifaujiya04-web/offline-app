import random
from datetime import datetime
from sqlalchemy.orm import Session
from app.models.reward import Reward, Achievement, DailyLogin, LeaderboardEntry
from app.models.user import User


SPIN_PRIZES = [
    {"name": "₹100 Cashback", "amount": 100, "coins": 0, "weight": 5},
    {"name": "₹50 Cashback", "amount": 50, "coins": 0, "weight": 10},
    {"name": "₹25 Cashback", "amount": 25, "coins": 0, "weight": 15},
    {"name": "₹10 Cashback", "amount": 10, "coins": 0, "weight": 20},
    {"name": "50 Coins", "amount": 0, "coins": 50, "weight": 20},
    {"name": "20 Coins", "amount": 0, "coins": 20, "weight": 15},
    {"name": "10 Coins", "amount": 0, "coins": 10, "weight": 10},
    {"name": "Better luck next time!", "amount": 0, "coins": 0, "weight": 5},
]

SCRATCH_PRIZES = [
    {"name": "₹200 Mega Cashback!", "amount": 200, "coins": 0, "chance": 0.02},
    {"name": "₹75 Cashback", "amount": 75, "coins": 0, "chance": 0.08},
    {"name": "₹30 Cashback", "amount": 30, "coins": 0, "chance": 0.15},
    {"name": "100 Coins", "amount": 0, "coins": 100, "chance": 0.10},
    {"name": "30 Coins", "amount": 0, "coins": 30, "chance": 0.25},
    {"name": "Try again!", "amount": 0, "coins": 0, "chance": 0.40},
]

ACHIEVEMENTS = [
    {"name": "First Payment", "icon": "🎯", "desc": "Made your first payment", "condition": "tx_count >= 1"},
    {"name": "Big Spender", "icon": "💰", "desc": "Spent over ₹10,000", "condition": "total_spent >= 10000"},
    {"name": "Social Butterfly", "icon": "🦋", "desc": "Referred 3 friends", "condition": "referrals >= 3"},
    {"name": "Streak Master", "icon": "🔥", "desc": "7-day login streak", "condition": "streak >= 7"},
    {"name": "QR Pro", "icon": "📱", "desc": "10 QR payments", "condition": "qr_payments >= 10"},
    {"name": "Bill Boss", "icon": "📋", "desc": "Paid 5 bills", "condition": "bills_paid >= 5"},
    {"name": "Coin Collector", "icon": "🪙", "desc": "Collected 1000 coins", "condition": "coins >= 1000"},
    {"name": "Centurion", "icon": "⚡", "desc": "100 transactions", "condition": "tx_count >= 100"},
]


def spin_wheel(db: Session, user: User) -> dict:
    weights = [p["weight"] for p in SPIN_PRIZES]
    prize = random.choices(SPIN_PRIZES, weights=weights, k=1)[0]

    if prize["amount"] > 0:
        user.balance += prize["amount"]
    if prize["coins"] > 0:
        user.coins += prize["coins"]

    reward = Reward(
        user_id=user.id,
        reward_type="spin",
        amount=prize["amount"],
        coins=prize["coins"],
        description=prize["name"],
    )
    db.add(reward)
    db.commit()

    return {
        "prize": prize["name"],
        "amount": prize["amount"],
        "coins": prize["coins"],
        "new_balance": user.balance,
        "new_coins": user.coins,
    }


def scratch_card(db: Session, user: User) -> dict:
    rand = random.random()
    cumulative = 0
    prize = SCRATCH_PRIZES[-1]
    for p in SCRATCH_PRIZES:
        cumulative += p["chance"]
        if rand <= cumulative:
            prize = p
            break

    if prize["amount"] > 0:
        user.balance += prize["amount"]
    if prize["coins"] > 0:
        user.coins += prize["coins"]

    reward = Reward(
        user_id=user.id,
        reward_type="scratch",
        amount=prize["amount"],
        coins=prize["coins"],
        description=prize["name"],
    )
    db.add(reward)
    db.commit()

    return {
        "prize": prize["name"],
        "amount": prize["amount"],
        "coins": prize["coins"],
        "new_balance": user.balance,
        "new_coins": user.coins,
    }


def claim_daily_login(db: Session, user: User) -> dict:
    today = datetime.utcnow().strftime("%Y-%m-%d")

    existing = db.query(DailyLogin).filter(
        DailyLogin.user_id == user.id,
        DailyLogin.login_date == today,
    ).first()
    if existing:
        return {"already_claimed": True, "streak": user.login_streak, "coins": 0}

    if user.last_login_date:
        from datetime import timedelta
        yesterday = (datetime.utcnow() - timedelta(days=1)).strftime("%Y-%m-%d")
        if user.last_login_date == yesterday:
            user.login_streak += 1
        else:
            user.login_streak = 1
    else:
        user.login_streak = 1

    # Streak bonus: base 10 + streak multiplier
    coins_earned = 10 + (user.login_streak * 5)
    if user.login_streak >= 7:
        coins_earned += 50  # Weekly bonus
    if user.login_streak >= 30:
        coins_earned += 200  # Monthly bonus

    user.coins += coins_earned
    user.last_login_date = today

    daily = DailyLogin(
        user_id=user.id,
        streak_count=user.login_streak,
        coins_earned=coins_earned,
        login_date=today,
    )
    db.add(daily)
    db.commit()

    return {
        "already_claimed": False,
        "streak": user.login_streak,
        "coins_earned": coins_earned,
        "total_coins": user.coins,
    }


def get_achievements(db: Session, user: User) -> list:
    unlocked = db.query(Achievement).filter(Achievement.user_id == user.id).all()
    unlocked_names = {a.badge_name for a in unlocked}
    result = []
    for ach in ACHIEVEMENTS:
        result.append({
            "name": ach["name"],
            "icon": ach["icon"],
            "description": ach["desc"],
            "unlocked": ach["name"] in unlocked_names,
        })
    return result


def update_leaderboard(db: Session, user: User) -> None:
    entry = db.query(LeaderboardEntry).filter(
        LeaderboardEntry.user_id == user.id,
        LeaderboardEntry.period == "weekly",
    ).first()
    score = user.coins + (user.login_streak * 10)
    if entry:
        entry.score = score
        entry.updated_at = datetime.utcnow()
    else:
        entry = LeaderboardEntry(
            user_id=user.id,
            username=user.username,
            score=score,
            period="weekly",
        )
        db.add(entry)
    db.commit()
