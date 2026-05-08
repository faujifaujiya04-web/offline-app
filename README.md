# SecurePay Super App v3.0 🚀

> **Next-Gen Offline-First Payment Super App** — A futuristic fintech ecosystem prototype with anti-gravity holographic UI

![Python](https://img.shields.io/badge/Python-3.9+-blue) ![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green) ![SQLite](https://img.shields.io/badge/SQLite-3-lightgrey) ![License](https://img.shields.io/badge/License-MIT-yellow)

---

## ⚠️ Disclaimer

> **This is an educational prototype.** No real bank accounts or ATM cards are connected. All transactions are simulated safely inside the platform database. The application uses a secure demo wallet ecosystem for testing and educational purposes only.

---

## ✨ Features

| Category | Features |
|----------|----------|
| 💳 **Payments** | Wallet-to-wallet transfer, QR scan/generate, Merchant payments, NFC/Card simulation |
| 📡 **Offline** | Secure offline tokens (HMAC-signed), Auto-sync on reconnect, Emergency QR/BT/NFC modes |
| 🔐 **Security** | JWT auth, PIN verification, Face unlock simulation, OTP, AI fraud detection |
| 🎙️ **Voice** | Voice-assisted payments via Web Speech API |
| 📊 **Analytics** | Spending breakdown, Monthly trends, AI insights, Smart budgeting with SVG rings |
| 🎯 **Budget** | Category budgets, Savings goals with progress tracking, Over-budget alerts |
| 🎮 **Rewards** | Spin wheel, Scratch cards, Daily login streak, Achievements, Leaderboard, Mini games |
| 🏪 **Merchant** | Dashboard, Sales analytics, Invoice management, Subscription tracking |
| 👑 **Admin** | User management, Transaction monitoring, Fraud alerts, Account freeze |
| 🌐 **Multi-lang** | English, Hindi, Spanish support |
| 🎓 **Modes** | Student mode, Business mode, Default mode |
| 📱 **PWA** | Installable on mobile, Service worker caching, Offline-first architecture |
| ⚡ **Real-time** | WebSocket notifications, Live balance updates |

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.9+, FastAPI, SQLAlchemy ORM |
| Database | SQLite (dev) / PostgreSQL (production) |
| Auth | JWT (python-jose), bcrypt (passlib), HMAC token signing |
| QR | qrcode + Pillow |
| Frontend | Vanilla JS SPA, Jinja2 templates, CSS3 glassmorphism |
| Real-time | WebSockets (native FastAPI) |
| PWA | Service Worker, Web App Manifest |
| Deployment | Render.com, Uvicorn ASGI |

---

## 📁 Project Structure

```
offline-app/
├── app/
│   ├── main.py              # FastAPI app, startup, seed data
│   ├── config.py             # Environment config
│   ├── database.py           # SQLAlchemy engine & session
│   ├── models/               # Database models
│   │   ├── user.py           # User, UserSession
│   │   ├── wallet.py         # Wallet, BankAccount, Card
│   │   ├── transaction.py    # Transaction, OfflineToken
│   │   ├── merchant.py       # Merchant, Invoice, Subscription
│   │   ├── reward.py         # Reward, Achievement, Referral
│   │   ├── notification.py   # Notification, SupportMessage
│   │   └── budget.py         # Budget, SavingsGoal
│   ├── routers/              # API endpoints (14 routers)
│   │   ├── auth.py, wallet.py, payments.py, offline.py
│   │   ├── qr.py, bills.py, rewards.py, analytics.py
│   │   ├── merchant.py, admin.py, notifications.py
│   │   ├── support.py, budget.py, websocket.py
│   ├── services/             # Business logic
│   │   ├── fraud_service.py  # AI fraud detection
│   │   ├── reward_service.py # Spin, scratch, achievements
│   │   └── notification_service.py
│   └── utils/                # Helpers
│       ├── security.py       # JWT, HMAC, bcrypt
│       ├── dependencies.py   # Auth middleware
│       └── helpers.py        # i18n, currencies, providers
├── static/
│   ├── css/app.css           # 1300+ lines glassmorphism CSS
│   ├── js/app.js             # 530+ lines SPA logic
│   ├── sw.js                 # Service worker
│   └── manifest.json         # PWA manifest
├── templates/
│   ├── index.html            # Landing page
│   └── app.html              # Main SPA shell
├── tests/                    # pytest test suite
├── docs/                     # Documentation
├── requirements.txt
├── render.yaml               # Render deployment config
├── Procfile
├── .env
└── .gitignore
```

---

## 🚀 Quick Start

```bash
# Clone
git clone https://github.com/your-username/securepay-super-app.git
cd securepay-super-app

# Install
pip install -r requirements.txt

# Run
uvicorn app.main:app --reload

# Open http://localhost:8000
```

**Demo Credentials:**
- User: `rahul@demo.com` / `demo123`
- Admin: `admin@securepay.com` / `demo123`
- PIN: `1234`

---

## 📖 API Documentation

Interactive docs available at `/docs` (Swagger) when server is running.

**Key Endpoints:**
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/auth/login` | JWT login |
| POST | `/api/v1/auth/register` | Create account |
| POST | `/api/v1/payments/send` | Send money |
| POST | `/api/v1/offline/create-token` | Create offline token |
| POST | `/api/v1/offline/redeem-token` | Redeem token |
| GET | `/api/v1/qr/generate` | Generate payment QR |
| GET | `/api/v1/budget/status` | Budget overview |
| POST | `/api/v1/rewards/spin` | Spin wheel |
| GET | `/api/v1/admin/stats` | Platform stats |
| WS | `/ws/{user_id}` | Real-time notifications |

---

## 🌐 Deployment (Render)

1. Push to GitHub
2. Create new Web Service on Render
3. Connect GitHub repo
4. Set environment variables: `SECRET_KEY`, `DATABASE_URL`
5. Build command: `pip install -r requirements.txt`
6. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

---

## 🧪 Testing

```bash
pytest tests/ -v
```

---

## 📄 License

MIT License — Free for educational and portfolio use.
