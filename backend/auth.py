from fastapi import APIRouter
from jose import jwt
from datetime import datetime, timedelta

SECRET_KEY = "your-secret-key-here"  # Replace with a secure secret key
ALGORITHM = "HS256"

router = APIRouter(prefix="/auth", tags=["Auth"])

@router.post("/login")
def login(email:str,password:str):
    expire = datetime.utcnow() + timedelta(minutes=60)
    token = jwt.encode(
        {"sub": email, "exp": expire},
        SECRET_KEY,
        algorithm=ALGORITHM
    )
    return {"access_token": token}