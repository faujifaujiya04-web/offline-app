from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.models.notification import SupportMessage
from app.utils.dependencies import get_current_user
from pydantic import BaseModel
import random

router = APIRouter(prefix="/api/v1/support", tags=["Support"])

BOT_RESPONSES = [
    "I understand your concern. Let me help you with that!",
    "Thanks for reaching out! Our team is looking into this.",
    "Your issue has been logged. We'll get back to you within 24 hours.",
    "I can see the transaction. The refund will be processed in 2-3 business days.",
    "For account-related issues, please verify your identity through Settings > Security.",
    "Is there anything else I can help you with?",
    "I've escalated this to our specialist team. You'll receive an update soon.",
]


class MessageRequest(BaseModel):
    message: str


@router.post("/message")
def send_message(req: MessageRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    user_msg = SupportMessage(user_id=user.id, message=req.message, sender="user")
    db.add(user_msg)
    bot_reply = random.choice(BOT_RESPONSES)
    bot_msg = SupportMessage(user_id=user.id, message=bot_reply, sender="bot")
    db.add(bot_msg)
    db.commit()
    return {"user_message": req.message, "bot_reply": bot_reply}


@router.get("/messages")
def get_messages(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msgs = db.query(SupportMessage).filter(SupportMessage.user_id == user.id).order_by(SupportMessage.created_at.asc()).limit(100).all()
    return [{"message": m.message, "sender": m.sender, "date": str(m.created_at)} for m in msgs]
