from passlib.context import CryptContext
from jose import JWTError, jwt
from datetime import datetime, timedelta
from app.config import SECRET_KEY, ALGORITHM, ACCESS_TOKEN_EXPIRE_MINUTES
import hashlib
import hmac
import json
import uuid

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except JWTError:
        return None


def generate_reference_id() -> str:
    return f"TXN{uuid.uuid4().hex[:12].upper()}"


def generate_referral_code(username: str) -> str:
    return f"SP{username[:4].upper()}{uuid.uuid4().hex[:4].upper()}"


def sign_offline_token(data: dict) -> str:
    payload = json.dumps(data, sort_keys=True)
    return hmac.new(SECRET_KEY.encode(), payload.encode(), hashlib.sha256).hexdigest()


def verify_offline_token(data: dict, signature: str) -> bool:
    expected = sign_offline_token(data)
    return hmac.compare_digest(expected, signature)


def hash_token(data: str) -> str:
    return hashlib.sha256(data.encode()).hexdigest()
