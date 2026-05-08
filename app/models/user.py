from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True)
    email = Column(String(120), unique=True, index=True)
    phone = Column(String(20), unique=True, nullable=True)
    password_hash = Column(String(255))
    pin_hash = Column(String(255), nullable=True)
    balance = Column(Float, default=1000.0)
    currency = Column(String(3), default="INR")
    language = Column(String(5), default="en")
    role = Column(String(20), default="user")  # user, merchant, admin
    is_active = Column(Boolean, default=True)
    avatar = Column(String(10), default="👤")
    coins = Column(Integer, default=0)
    referral_code = Column(String(20), unique=True, nullable=True)
    referred_by = Column(String(20), nullable=True)
    login_streak = Column(Integer, default=0)
    last_login_date = Column(String(10), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    token = Column(Text)
    device_info = Column(String(255), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime)
