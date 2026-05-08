from fastapi import APIRouter

router = APIRouter(prefix="/wallet", tags=["Wallet"])

@router.get("/")
def get_wallet():
    return {"message": "Wallet endpoint"}
from fastapi import APIRouter

router = APIRouter(prefix="/wallet", tags=["Wallet"])

@router.get("/balance/{user_id}")
def balance(user_id:int):
    return {"user_id": user_id, "balance": 5000}