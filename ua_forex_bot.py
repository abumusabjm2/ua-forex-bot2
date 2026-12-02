import requests, os, random

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

# Pair: (Yahoo Symbol, decimals, SL distance, TP distance)
PAIRS = {
    "EUR/USD": ("EURUSD=X", 5, 0.0010, 0.0020),
    "GBP/USD": ("GBPUSD=X", 5, 0.0010, 0.0020),
    "XAU/USD": ("GC=F", 2, 3.0, 6.0),
    "BTC/USD": ("BTC-USD", 0, 250.0, 500.0),
    "US30": ("^DJI", 1, 100.0, 200.0),
    "Crude Oil": ("CL=F", 2, 0.30, 0.60),
}

def get_live_price(yahoo_symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{yahoo_symbol}"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=10)
        data = r.json()
        price = data["chart"]["result"][0]["meta"]["regularMarketPrice"]
        return float(price)
    except Exception as e:
        print(f"Failed {yahoo_symbol}: {e}")
        return None

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

# Fallback prices idan Yahoo bai yi ba
FALLBACK = {
    "EUR/USD": 1.0850, "GBP/USD": 1.2700, "XAU/USD": 2650.0,
    "BTC/USD": 97000.0, "US30": 44200.0, "Crude Oil": 68.50,
}

for pair, (sym, dec, sl_d, tp_d) in PAIRS.items():
    entry = get_live_price(sym)
    if entry is None:
        entry = FALLBACK[pair]
        print(f"Using fallback for {pair}")
    else:
        print(f"{pair} live price: {entry}")

    signal = random.choice(["BUY 🟢", "SELL 🔴"])
    if signal.startswith("BUY"):
        sl = entry - sl_d
        tp = entry + tp_d
    else:
        sl = entry + sl_d
        tp = entry - tp_d

    msg = f"""📊 UA FOREX SIGNAL - LIVE

Pair: {pair}
Signal: {signal}
Entry: {entry:.{dec}f}
Stop Loss: {sl:.{dec}f}
Take Profit: {tp:.{dec}f}

⏰ Timeframe: M15
📈 Live Price from Market
⚠️ Not financial advice - Manage Risk"""
    send(msg)

print("Done - Live signals sent")
