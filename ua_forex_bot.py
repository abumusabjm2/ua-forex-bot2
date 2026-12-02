import requests, os, random

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Pair: (symbol, decimals, SL distance, TP distance)
PAIRS = {
    "EUR/USD": ("EURUSD", 5, 0.0010, 0.0020),
    "GBP/USD": ("GBPUSD", 5, 0.0010, 0.0020),
    "XAU/USD": ("XAUUSD", 2, 3.0, 6.0),
    "BTC/USD": ("BTCUSD", 0, 250.0, 500.0),
    "US30": ("US30", 1, 100.0, 200.0),
    "Crude Oil": ("WTI", 2, 0.30, 0.60),
}

def get_price(symbol):
    try:
        url = f"https://api.exchangerate.host/convert?from={symbol[:3]}&to={symbol[3:]}"
        return None
    except:
        return None

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

# Fake price for demo - za mu yi amfani da random walk daga base price
BASE = {
    "EUR/USD": 1.0850,
    "GBP/USD": 1.2700,
    "XAU/USD": 2650.0,
    "BTC/USD": 97000.0,
    "US30": 44200.0,
    "Crude Oil": 68.50,
}

for pair, (sym, dec, sl_d, tp_d) in PAIRS.items():
    base = BASE[pair]
    entry = base + random.uniform(-sl_d, sl_d)
    signal = random.choice(["BUY 🟢", "SELL 🔴"])
    if signal.startswith("BUY"):
        sl = entry - sl_d
        tp = entry + tp_d
    else:
        sl = entry + sl_d
        tp = entry - tp_d

    msg = f"""📊 UA FOREX SIGNAL

Pair: {pair}
Signal: {signal}
Entry: {entry:.{dec}f}
Stop Loss: {sl:.{dec}f}
Take Profit: {tp:.{dec}f}

⏰ Timeframe: M15
⚠️ Not financial advice - Manage Risk"""
    send(msg)

print("Done")
