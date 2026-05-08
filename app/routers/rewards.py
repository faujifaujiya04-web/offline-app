from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.reward import Reward, LeaderboardEntry, Referral
from app.utils.dependencies import get_current_user
from app.services.reward_service import spin_wheel, scratch_card, claim_daily_login, get_achievements, update_leaderboard
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/v1/rewards", tags=["Rewards"])


class ReferralRequest(BaseModel):
    code: str


class GiftCardRequest(BaseModel):
    code: str


@router.post("/spin")
def spin(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = spin_wheel(db, user)
    update_leaderboard(db, user)
    return result


@router.post("/scratch")
def scratch(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    result = scratch_card(db, user)
    update_leaderboard(db, user)
    return result


@router.post("/daily-login")
def daily_login(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return claim_daily_login(db, user)


@router.get("/achievements")
def achievements(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return get_achievements(db, user)


@router.get("/leaderboard")
def leaderboard(db: Session = Depends(get_db)):
    entries = db.query(LeaderboardEntry).filter(
        LeaderboardEntry.period == "weekly"
    ).order_by(LeaderboardEntry.score.desc()).limit(20).all()
    return [{"rank": i+1, "username": e.username, "score": e.score} for i, e in enumerate(entries)]


@router.get("/coins")
def get_coins(user: User = Depends(get_current_user)):
    return {"coins": user.coins, "login_streak": user.login_streak}


@router.post("/referral")
def apply_referral(req: ReferralRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if user.referred_by:
        return {"message": "Referral already applied", "status": "already_used"}
    referrer = db.query(User).filter(User.referral_code == req.code).first()
    if not referrer:
        return {"message": "Invalid referral code", "status": "invalid"}
    if referrer.id == user.id:
        return {"message": "Cannot use own code", "status": "invalid"}
    user.referred_by = req.code
    user.balance += 25
    user.coins += 50
    referrer.balance += 50
    referrer.coins += 100
    ref = Referral(referrer_id=referrer.id, referee_id=user.id, bonus_amount=50)
    db.add(ref)
    db.commit()
    return {"message": "Referral applied! +₹25 & 50 coins", "status": "success"}


@router.post("/redeem-gift-card")
def redeem_gift_card(req: GiftCardRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Simulated gift cards
    gift_cards = {"GIFT100": 100, "GIFT500": 500, "GIFT1000": 1000, "WELCOME50": 50}
    amount = gift_cards.get(req.code.upper())
    if not amount:
        return {"message": "Invalid gift card code", "status": "invalid"}
    user.balance += amount
    db.commit()
    return {"message": f"Gift card redeemed! +₹{amount}", "amount": amount, "new_balance": user.balance}


@router.get("/history")
def reward_history(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rewards = db.query(Reward).filter(Reward.user_id == user.id).order_by(Reward.created_at.desc()).limit(50).all()
    return [{"type": r.reward_type, "amount": r.amount, "coins": r.coins, "desc": r.description, "date": str(r.created_at)} for r in rewards]
