from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from datetime import datetime
from app.database import Base


class Merchant(Base):
    __tablename__ = "merchants"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, unique=True, index=True)
    business_name = Column(String(150))
    business_type = Column(String(50))  # retail, food, services, online
    qr_code_data = Column(Text, nullable=True)
    is_verified = Column(Boolean, default=True)
    total_sales = Column(Float, default=0.0)
    total_transactions = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)


class Invoice(Base):
    __tablename__ = "invoices"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(Integer, index=True)
    customer_id = Column(Integer, nullable=True)
    customer_name = Column(String(100), nullable=True)
    amount = Column(Float)
    items_json = Column(Text)
    status = Column(String(20), default="pending")  # pending, paid, overdue, cancelled
    due_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class MerchantSubscription(Base):
    __tablename__ = "merchant_subscriptions"

    id = Column(Integer, primary_key=True, index=True)
    merchant_id = Column(Integer, index=True)
    customer_id = Column(Integer, index=True)
    plan_name = Column(String(100))
    amount = Column(Float)
    interval = Column(String(20), default="monthly")  # weekly, monthly, yearly
    next_billing = Column(DateTime)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
