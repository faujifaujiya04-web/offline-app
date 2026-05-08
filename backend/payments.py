from fastapi import APIRouter

router = APIRouter(prefix="/payments", tags=["Payments"])

@router.get("/")
def get_payments():
    return {"message": "Payments endpoint"}
from fastapi import APIRouter

router = APIRouter(prefix="/payments", tags=["Payments"])

@router.post("/send")
def send(sender:int, receiver:int, amount:float):
    return {
        "status":"success",
        "message":"Money Sent",
        "from":sender,
        "to":receiver,
        "amount":amount
    }