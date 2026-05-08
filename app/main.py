from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base, SessionLocal
from app.models import *
from app.routers import auth, wallet, payments, offline, qr, bills, rewards, analytics, merchant, admin, notifications, support, budget, websocket
from app.utils.security import hash_password, generate_referral_code
import os

app = FastAPI(title="SecurePay Super App", version="3.0.0", description="Next-Gen Offline-First Payment Super App — Educational Prototype")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# Static files & templates
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
app.mount("/static", StaticFiles(directory=os.path.join(BASE_DIR, "static")), name="static")
templates = Jinja2Templates(directory=os.path.join(BASE_DIR, "templates"))

# Include all routers
for r in [auth, wallet, payments, offline, qr, bills, rewards, analytics, merchant, admin, notifications, support, budget, websocket]:
    app.include_router(r.router)


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    seed_demo_data()


def seed_demo_data():
    db = SessionLocal()
    try:
        if db.query(User).count() > 0:
            return

        # Create demo users
        users_data = [
            {"username": "admin", "email": "admin@securepay.com", "role": "admin", "balance": 100000, "avatar": "👑", "coins": 5000},
            {"username": "rahul", "email": "rahul@demo.com", "role": "user", "balance": 15000, "avatar": "🧑", "coins": 850, "login_streak": 12},
            {"username": "priya", "email": "priya@demo.com", "role": "user", "balance": 22000, "avatar": "👩", "coins": 1200, "login_streak": 7},
            {"username": "merchant_store", "email": "store@demo.com", "role": "merchant", "balance": 75000, "avatar": "🏪", "coins": 2000},
            {"username": "ankit", "email": "ankit@demo.com", "role": "user", "balance": 8500, "avatar": "👨", "coins": 300},
            {"username": "neha", "email": "neha@demo.com", "role": "user", "balance": 18000, "avatar": "👧", "coins": 650, "login_streak": 3},
        ]

        from app.models.user import User as UserModel
        from app.models.merchant import Merchant as MerchantModel
        from app.models.transaction import Transaction as TxModel
        from app.models.reward import LeaderboardEntry, Achievement
        from app.models.notification import Notification
        from app.models.budget import Budget as BudgetModel, SavingsGoal as GoalModel
        from datetime import datetime, timedelta
        import random

        created_users = []
        for ud in users_data:
            u = UserModel(
                username=ud["username"], email=ud["email"],
                password_hash=hash_password("demo123"),
                pin_hash=hash_password("1234"),
                balance=ud["balance"], role=ud["role"], avatar=ud.get("avatar", "👤"),
                coins=ud.get("coins", 0), login_streak=ud.get("login_streak", 0),
                referral_code=generate_referral_code(ud["username"]),
            )
            db.add(u)
            created_users.append(u)
        db.commit()

        # Create merchant
        store_user = [u for u in created_users if u.username == "merchant_store"][0]
        m = MerchantModel(user_id=store_user.id, business_name="QuickMart Store", business_type="retail", total_sales=125000, total_transactions=342)
        db.add(m)

        # Create demo transactions
        categories = ["food", "transport", "shopping", "bills", "entertainment", "transfer"]
        for i in range(30):
            sender = random.choice(created_users[:3])
            receiver = random.choice([u for u in created_users if u.id != sender.id])
            tx = TxModel(
                sender_id=sender.id, receiver_id=receiver.id,
                amount=random.randint(50, 5000),
                tx_type=random.choice(["send", "bill", "recharge", "merchant"]),
                status="success",
                reference_id=f"TXN{random.randint(100000, 999999)}",
                description=f"Demo transaction #{i+1}",
                category=random.choice(categories),
                created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30), hours=random.randint(0, 23)),
            )
            db.add(tx)

        # Leaderboard
        for u in created_users:
            lb = LeaderboardEntry(user_id=u.id, username=u.username, score=u.coins + u.login_streak * 10, period="weekly")
            db.add(lb)

        # Achievements for rahul
        rahul = created_users[1]
        for badge in [("First Payment", "🎯", "Made first payment"), ("Streak Master", "🔥", "7-day streak")]:
            a = Achievement(user_id=rahul.id, badge_name=badge[0], badge_icon=badge[1], description=badge[2])
            db.add(a)

        # Demo budgets for rahul
        for cat, lim in [("food", 5000), ("transport", 2000), ("shopping", 8000), ("total", 20000)]:
            b = BudgetModel(user_id=rahul.id, category=cat, limit_amount=lim, period="monthly")
            db.add(b)

        # Demo savings goal for rahul
        g = GoalModel(user_id=rahul.id, goal_name="New Phone", target_amount=25000, current_amount=8500, icon="📱", deadline=datetime.utcnow() + timedelta(days=60))
        db.add(g)
        g2 = GoalModel(user_id=rahul.id, goal_name="Emergency Fund", target_amount=50000, current_amount=12000, icon="🛡️")
        db.add(g2)

        # Welcome notifications
        for u in created_users:
            n = Notification(user_id=u.id, title="Welcome to SecurePay! 🚀", message="Your account is ready. Explore the app!", notif_type="system")
            db.add(n)

        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Seed error: {e}")
    finally:
        db.close()


# Page routes
@app.get("/")
async def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/app")
@app.get("/app/{path:path}")
async def app_page(request: Request):
    return templates.TemplateResponse("app.html", {"request": request})
