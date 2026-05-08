from fastapi import APIRouter

router = APIRouter(prefix="/offline", tags=["Offline"])

@router.get("/")
def get_offline():
    return {"message": "Offline endpoint"}
from fastapi import APIRouter

router = APIRouter(prefix="/offline", tags=["Offline"])

queue = []

@router.post("/store")
def store(sender:int, receiver:int, amount:float):
    queue.append({
        "sender": sender,
        "receiver": receiver,
        "amount": amount
    })
    return {"status":"stored offline"}

@router.get("/sync")
def sync():
    return {"synced": queue}