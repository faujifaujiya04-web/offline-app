from sqlalchemy import Column, Integer, String, Float, DateTime
from datetime import datetime
from app.database import Base


class Reward(Base):
    __tablename__ = "rewards"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    reward_type = Column(String(30))  # spin, scratch, cashback, referral, streak, daily, achievement, challenge
    amount = Column(Float, default=0.0)
    coins = Column(Integer, default=0)
    description = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)


class Achievement(Base):
    __tablename__ = "achievements"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    badge_name = Column(String(50))
    badge_icon = Column(String(10))
    description = Column(String(255))
    unlocked_at = Column(DateTime, default=datetime.utcnow)


class Referral(Base):
    __tablename__ = "referrals"

    id = Column(Integer, primary_key=True, index=True)
    referrer_id = Column(Integer, index=True)
    referee_id = Column(Integer, index=True)
    bonus_amount = Column(Float, default=50.0)
    status = Column(String(20), default="completed")
    created_at = Column(DateTime, default=datetime.utcnow)


class DailyLogin(Base):
    __tablename__ = "daily_logins"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    streak_count = Column(Integer, default=1)
    coins_earned = Column(Integer, default=10)
    login_date = Column(String(10))
    created_at = Column(DateTime, default=datetime.utcnow)


class LeaderboardEntry(Base):
    __tablename__ = "leaderboard"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    username = Column(String(50))
    score = Column(Integer, default=0)
    period = Column(String(10), default="weekly")  # daily, weekly, monthly, alltime
    updated_at = Column(DateTime, default=datetime.utcnow)
