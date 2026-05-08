from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text
from datetime import datetime
from app.database import Base


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    sender_id = Column(Integer, index=True)
    receiver_id = Column(Integer, index=True)
    amount = Column(Float)
    currency = Column(String(3), default="INR")
    tx_type = Column(String(30))  # send, receive, bill, recharge, merchant, bank_transfer, card_pay, nfc
    status = Column(String(20), default="success")  # success, pending, failed, flagged
    reference_id = Column(String(50), unique=True, index=True)
    description = Column(String(255), nullable=True)
    category = Column(String(50), nullable=True)  # food, transport, shopping, bills, entertainment, other
    risk_score = Column(Float, default=0.0)
    metadata_json = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class OfflineToken(Base):
    __tablename__ = "offline_tokens"

    id = Column(Integer, primary_key=True, index=True)
    creator_id = Column(Integer, index=True)
    amount = Column(Float)
    token_data = Column(Text)
    token_hash = Column(String(64), unique=True, index=True)
    signature = Column(String(128))
    is_redeemed = Column(Boolean, default=False)
    expires_at = Column(DateTime)
    redeemed_by = Column(Integer, nullable=True)
    redeemed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class QRScanLog(Base):
    __tablename__ = "qr_scan_logs"

    id = Column(Integer, primary_key=True, index=True)
    scanner_id = Column(Integer, index=True)
    scanned_user_id = Column(Integer, nullable=True)
    merchant_id = Column(Integer, nullable=True)
    amount = Column(Float, default=0.0)
    scan_type = Column(String(30))  # pay, receive, merchant, offline, multi
    qr_payload_hash = Column(String(64), nullable=True)
    status = Column(String(20), default="success")  # success, failed, fraud_blocked
    fraud_score = Column(Float, default=0.0)
    is_offline = Column(Boolean, default=False)
    synced = Column(Boolean, default=True)
    reference_id = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
