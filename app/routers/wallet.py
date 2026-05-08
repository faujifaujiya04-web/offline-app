from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.wallet import Wallet, BankAccount, Card
from app.utils.dependencies import get_current_user
from app.utils.helpers import SUPPORTED_CURRENCIES
from app.services.notification_service import create_notification
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/api/v1/wallet", tags=["Wallet"])


class AddMoneyRequest(BaseModel):
    amount: float
    source: Optional[str] = "bank"


class LinkCardRequest(BaseModel):
    card_type: str
    last_four: str
    expiry: str


class LinkBankRequest(BaseModel):
    bank_name: str
    account_number: str
    ifsc: str


@router.get("/balance")
def get_balance(user: User = Depends(get_current_user)):
    return {
        "balance": user.balance,
        "currency": user.currency,
        "coins": user.coins,
        "is_frozen": False,
    }


@router.post("/add-money")
def add_money(req: AddMoneyRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be positive")
    if req.amount > 500000:
        raise HTTPException(status_code=400, detail="Maximum add limit is ₹5,00,000")

    user.balance += req.amount
    db.commit()

    create_notification(db, user.id, "Money Added 💰", f"₹{req.amount:,.2f} added to wallet via {req.source}", "payment")

    return {
        "message": "Money added successfully",
        "added": req.amount,
        "new_balance": user.balance,
    }


@router.get("/cards")
def get_cards(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cards = db.query(Card).filter(Card.user_id == user.id, Card.is_active == True).all()
    return [
        {"id": c.id, "type": c.card_type, "last_four": c.last_four, "expiry": c.expiry}
        for c in cards
    ]


@router.post("/link-card")
def link_card(req: LinkCardRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    card = Card(
        user_id=user.id,
        card_type=req.card_type,
        last_four=req.last_four,
        expiry=req.expiry,
    )
    db.add(card)
    db.commit()
    create_notification(db, user.id, "Card Linked 💳", f"{req.card_type.upper()} card ending {req.last_four} linked", "system")
    return {"message": "Card linked successfully", "card_id": card.id}


@router.post("/link-bank")
def link_bank(req: LinkBankRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    bank = BankAccount(
        user_id=user.id,
        bank_name=req.bank_name,
        account_number_encrypted=req.account_number[-4:].rjust(len(req.account_number), "*"),
        ifsc=req.ifsc,
    )
    db.add(bank)
    db.commit()
    return {"message": "Bank account linked", "bank_id": bank.id}


@router.get("/banks")
def get_banks(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    banks = db.query(BankAccount).filter(BankAccount.user_id == user.id).all()
    return [
        {"id": b.id, "bank_name": b.bank_name, "account": b.account_number_encrypted, "ifsc": b.ifsc, "verified": b.is_verified}
        for b in banks
    ]


@router.get("/currencies")
def get_currencies():
    return SUPPORTED_CURRENCIES
