from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.utils.security import hash_password, verify_password, create_access_token, generate_referral_code
from app.utils.dependencies import get_current_user
from app.services.notification_service import create_notification
from pydantic import BaseModel
from typing import Optional
import random

router = APIRouter(prefix="/api/v1/auth", tags=["Auth"])


class RegisterRequest(BaseModel):
    username: str
    email: str
    password: str
    phone: Optional[str] = None
    referral_code: Optional[str] = None


class LoginRequest(BaseModel):
    email: str
    password: str


class PinRequest(BaseModel):
    pin: str


class OTPRequest(BaseModel):
    phone: str


@router.post("/register")
def register(req: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(User).filter(User.email == req.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    if db.query(User).filter(User.username == req.username).first():
        raise HTTPException(status_code=400, detail="Username already taken")

    user = User(
        username=req.username,
        email=req.email,
        phone=req.phone,
        password_hash=hash_password(req.password),
        balance=1000.0,  # Welcome bonus
        referral_code=generate_referral_code(req.username),
        referred_by=req.referral_code,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Handle referral bonus
    if req.referral_code:
        referrer = db.query(User).filter(User.referral_code == req.referral_code).first()
        if referrer:
            referrer.balance += 50
            referrer.coins += 100
            user.balance += 25
            db.commit()
            create_notification(db, referrer.id, "Referral Bonus! 🎉", f"{req.username} joined using your code! +₹50 & 100 coins", "reward")

    create_notification(db, user.id, "Welcome to SecurePay! 🚀", "You've received ₹1,000 welcome bonus. Start exploring!", "system")

    token = create_access_token({"sub": str(user.id)})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "balance": user.balance,
            "coins": user.coins,
            "referral_code": user.referral_code,
        },
    }


@router.post("/login")
def login(req: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == req.email).first()
    if not user or not verify_password(req.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid credentials")
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account frozen. Contact support.")

    token = create_access_token({"sub": str(user.id)})
    return {
        "access_token": token,
        "token_type": "bearer",
        "user": {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "balance": user.balance,
            "coins": user.coins,
            "role": user.role,
            "avatar": user.avatar,
            "currency": user.currency,
            "language": user.language,
            "referral_code": user.referral_code,
            "login_streak": user.login_streak,
        },
    }


@router.post("/set-pin")
def set_pin(req: PinRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if len(req.pin) != 4 or not req.pin.isdigit():
        raise HTTPException(status_code=400, detail="PIN must be 4 digits")
    user.pin_hash = hash_password(req.pin)
    db.commit()
    return {"message": "PIN set successfully"}


@router.post("/verify-pin")
def verify_pin(req: PinRequest, user: User = Depends(get_current_user)):
    if not user.pin_hash:
        raise HTTPException(status_code=400, detail="PIN not set")
    if not verify_password(req.pin, user.pin_hash):
        raise HTTPException(status_code=401, detail="Invalid PIN")
    return {"message": "PIN verified", "verified": True}


@router.post("/verify-otp")
def verify_otp(req: OTPRequest):
    # Simulated OTP — returns code for demo
    otp = str(random.randint(1000, 9999))
    return {"message": "OTP sent", "otp_code": otp, "note": "Demo mode: OTP shown here"}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "phone": user.phone,
        "balance": user.balance,
        "coins": user.coins,
        "currency": user.currency,
        "language": user.language,
        "role": user.role,
        "avatar": user.avatar,
        "referral_code": user.referral_code,
        "login_streak": user.login_streak,
        "created_at": str(user.created_at),
    }


@router.put("/profile")
def update_profile(
    currency: Optional[str] = None,
    language: Optional[str] = None,
    avatar: Optional[str] = None,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if currency:
        user.currency = currency
    if language:
        user.language = language
    if avatar:
        user.avatar = avatar
    db.commit()
    return {"message": "Profile updated"}
