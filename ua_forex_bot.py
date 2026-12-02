import os, random, requests

TOKEN = os.getenv("TELEGRAM_TOKEN")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")

pairs = {
    "EUR/USD": (1.0800, 1.0900),
    "GBP/USD": (1.2600, 1.2750),
    "USD/JPY": (149.00, 151.50),
    "AUD/USD": (0.6500, 0.6600),
    "USD/CAD": (1.3500, 1.3650),
    "USD/CHF": (0.8800, 0.8950),
    "NZD/USD": (0.6000, 0.6150),
    "EUR/GBP": (0.8500, 0.8600),
    "EUR/JPY": (162.00, 164.00),
    "GBP/JPY": (190.00, 192.50),
    "AUD/JPY": (98.00, 100.00),
    "EUR/AUD": (1.6400, 1.6600),
    "GBP/AUD": (1.9200, 1.9450),
    "EUR/CAD": (1.4700, 1.4900),
    "GBP/CAD": (1.7200, 1.7450),
    "USD/ZAR": (18.20, 18.60),
    "XAU/USD": (2650, 2680),
    "XAG/USD": (30.50, 31.50),
    "BTC/USD": (97000, 99000),
    "ETH/USD": (3400, 3600),
    "US30": (44200, 44500),
    "US100": (21300, 21500),
    "SPX500": (5950, 6030),
    "UK100": (8250, 8350),
    "USOIL (WTI)": (68.00, 72.50),
    "UKOIL (Brent)": (72.00, 76.50),
    "NGAS": (2.80, 3.20),
}

pair = random.choice(list(pairs.keys()))
low, high = pairs[pair]
price = round(random.uniform(low, high), 2)
action = random.choice(["BUY 🟢", "SELL 🔴"])

if "JPY" in pair:
    sl = round(price - 0.50, 2) if "BUY" in action else round(price + 0.50, 2)
    tp = round(price + 1.00, 2) if "BUY" in action else round(price - 1.00, 2)
elif "XAU" in pair or "XAG" in pair or "BTC" in pair or "ETH" in pair or "OIL" in pair or "NGAS" in pair:
    sl = round(price * 0.998, 2) if "BUY" in action else round(price * 1.002, 2)
    tp = round(price * 1.004, 2) if "BUY" in action else round(price * 0.996, 2)
else:
    sl = round(price - 0.0020, 4) if "BUY" in action else round(price + 0.0020, 4)
    tp = round(price + 0.0040, 4) if "BUY" in action else round(price - 0.0040, 4)

msg = f"📊 UA FOREX SIGNAL\n\nPair: {pair}\nSignal: {action}\nEntry: {price}\nStop Loss: {sl}\nTake Profit: {tp}\n\n⏰ Timeframe: M15\n⚠️ Not financial advice - Manage Risk"

url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
requests.post(url, data={"chat_id": CHAT_ID, "text": msg})
print(f"Sent {pair} {action}")
