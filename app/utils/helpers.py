from datetime import datetime


def format_currency(amount: float, currency: str = "INR") -> str:
    symbols = {"INR": "₹", "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥"}
    symbol = symbols.get(currency, currency)
    return f"{symbol}{amount:,.2f}"


def time_ago(dt: datetime) -> str:
    if not dt:
        return "Unknown"
    diff = datetime.utcnow() - dt
    seconds = int(diff.total_seconds())
    if seconds < 60:
        return "Just now"
    elif seconds < 3600:
        return f"{seconds // 60}m ago"
    elif seconds < 86400:
        return f"{seconds // 3600}h ago"
    elif seconds < 604800:
        return f"{seconds // 86400}d ago"
    else:
        return dt.strftime("%b %d, %Y")


SUPPORTED_CURRENCIES = {
    "INR": {"name": "Indian Rupee", "symbol": "₹", "rate": 1.0},
    "USD": {"name": "US Dollar", "symbol": "$", "rate": 0.012},
    "EUR": {"name": "Euro", "symbol": "€", "rate": 0.011},
    "GBP": {"name": "British Pound", "symbol": "£", "rate": 0.0095},
    "JPY": {"name": "Japanese Yen", "symbol": "¥", "rate": 1.82},
}

BILL_PROVIDERS = [
    {"id": "elec", "name": "Electricity", "icon": "⚡", "providers": ["BSES", "Tata Power", "Adani"]},
    {"id": "water", "name": "Water", "icon": "💧", "providers": ["Jal Board", "Municipal Corp"]},
    {"id": "gas", "name": "Gas", "icon": "🔥", "providers": ["Indane", "HP Gas", "Bharat Gas"]},
    {"id": "internet", "name": "Internet", "icon": "🌐", "providers": ["Jio Fiber", "Airtel", "ACT"]},
    {"id": "dth", "name": "DTH", "icon": "📡", "providers": ["Tata Play", "Airtel DTH", "Dish TV"]},
    {"id": "insurance", "name": "Insurance", "icon": "🛡️", "providers": ["LIC", "HDFC Life", "ICICI Pru"]},
]

RECHARGE_PROVIDERS = [
    {"id": "jio", "name": "Jio", "icon": "📱", "plans": [149, 239, 299, 449, 599, 999]},
    {"id": "airtel", "name": "Airtel", "icon": "📱", "plans": [179, 265, 299, 479, 599, 899]},
    {"id": "vi", "name": "Vi", "icon": "📱", "plans": [155, 249, 299, 449, 599, 795]},
    {"id": "bsnl", "name": "BSNL", "icon": "📱", "plans": [107, 187, 247, 447, 599, 997]},
]

I18N = {
    "en": {
        "app_name": "SecurePay",
        "home": "Home",
        "send": "Send",
        "receive": "Receive",
        "scan": "Scan",
        "rewards": "Rewards",
        "wallet": "Wallet",
        "history": "History",
        "settings": "Settings",
        "balance": "Balance",
        "send_money": "Send Money",
        "receive_money": "Receive Money",
        "quick_actions": "Quick Actions",
        "recent_transactions": "Recent Transactions",
        "bill_payments": "Bill Payments",
        "mobile_recharge": "Mobile Recharge",
    },
    "hi": {
        "app_name": "सिक्योरपे",
        "home": "होम",
        "send": "भेजें",
        "receive": "प्राप्त करें",
        "scan": "स्कैन",
        "rewards": "पुरस्कार",
        "wallet": "वॉलेट",
        "history": "इतिहास",
        "settings": "सेटिंग्स",
        "balance": "शेष राशि",
        "send_money": "पैसे भेजें",
        "receive_money": "पैसे प्राप्त करें",
        "quick_actions": "त्वरित कार्य",
        "recent_transactions": "हालिया लेनदेन",
        "bill_payments": "बिल भुगतान",
        "mobile_recharge": "मोबाइल रिचार्ज",
    },
    "es": {
        "app_name": "SecurePay",
        "home": "Inicio",
        "send": "Enviar",
        "receive": "Recibir",
        "scan": "Escanear",
        "rewards": "Premios",
        "wallet": "Billetera",
        "history": "Historial",
        "settings": "Ajustes",
        "balance": "Saldo",
        "send_money": "Enviar Dinero",
        "receive_money": "Recibir Dinero",
        "quick_actions": "Acciones Rápidas",
        "recent_transactions": "Transacciones Recientes",
        "bill_payments": "Pagos de Facturas",
        "mobile_recharge": "Recarga Móvil",
    },
}
