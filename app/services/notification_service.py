from sqlalchemy.orm import Session
from app.models.notification import Notification


def create_notification(db: Session, user_id: int, title: str, message: str, notif_type: str = "system"):
    notif = Notification(
        user_id=user_id,
        title=title,
        message=message,
        notif_type=notif_type,
    )
    db.add(notif)
    db.commit()
    return notif


def get_unread_count(db: Session, user_id: int) -> int:
    return db.query(Notification).filter(
        Notification.user_id == user_id,
        Notification.is_read == False,
    ).count()
