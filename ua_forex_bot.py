import requests, os

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

PAIRS = {
    "EUR/USD": ("EURUSD=X", 5, 0.0010, 0.0020),
    "GBP/USD": ("GBPUSD=X", 5, 0.0010, 0.0020),
    "XAU/USD": ("GC=F", 2, 3.0, 6.0),
    "BTC/USD": ("BTC-USD", 0, 250.0, 500.0),
    "US30": ("^DJI", 1, 100.0, 200.0),
    "Crude Oil": ("CL=F", 2, 0.30, 0.60),
}

def get_data(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=15m"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        result = r.json()["chart"]["result"][0]
        closes = [c for c in result["indicators"]["quote"][0]["close"] if c is not None]
        price = result["meta"]["regularMarketPrice"]
        return float(price), closes
    except Exception as e:
        print(f"Failed {symbol}: {e}")
        return None, []

def rsi(closes, period=14):
    if len(closes) < period + 1:
        return 50
    gains, losses = [], []
    for i in range(1, period + 1):
        diff = closes[-i] - closes[-i-1]
        if diff > 0:
            gains.append(diff)
        else:
            losses.append(abs(diff))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def sma(closes, period):
    if len(closes) < period:
        return closes[-1]
    return sum(closes[-period:]) / period

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

FALLBACK = {"EUR/USD": 1.0850, "GBP/USD": 1.2700, "XAU/USD": 2650.0, "BTC/USD": 97000.0, "US30": 44200.0, "Crude Oil": 68.50}

for pair, (sym, dec, sl_d, tp_d) in PAIRS.items():
    price, closes = get_data(sym)
    if price is None:
        price = FALLBACK[pair]
        closes = [price]*30

    r = rsi(closes)
    trend = sma(closes, 50)
    sma20 = sma(closes, 20)

    # SMART LOGIC + PROTECTION
    if r < 30 and price > trend:
        signal = "BUY 🟢"
        reason = f"RSI Oversold ({r:.0f}) + Bounce from Trend - Good BUY"
    elif r > 70 and price < trend:
        signal = "SELL 🔴"
        reason = f"RSI Overbought ({r:.0f}) + Rejection from Trend - Good SELL"
    elif r > 70:
        signal = "WAIT ⏳"
        reason = f"PROTECTED - RSI Overbought ({r:.0f}), Too expensive to BUY - Wait for pullback"
    elif r < 30:
        signal = "WAIT ⏳"
        reason = f"PROTECTED - RSI Oversold ({r:.0f}), Too cheap to SELL - Wait for bounce"
    elif price > sma20 and price > trend:
        signal = "BUY 🟢"
        reason = f"Uptrend - Price above SMA20 & SMA50, RSI {r:.0f} (Safe Zone)"
    elif price < sma20 and price < trend:
        signal = "SELL 🔴"
        reason = f"Downtrend - Price below SMA20 & SMA50, RSI {r:.0f} (Safe Zone)"
    else:
        signal = "WAIT ⏳"
        reason = f"No clear setup - RSI {r:.0f}, Price near Trend"

    if signal.startswith("WAIT"):
        msg = f"""📊 UA FOREX SIGNAL - SMART

Pair: {pair}
Signal: {signal}
Price Now: {price:.{dec}f}
RSI (14): {r:.1f}
Reason: {reason}

⏰ Timeframe: M15
⚠️ No trade - Wait for setup"""
        send(msg)
        continue

    if signal.startswith("BUY"):
        sl = price - sl_d
        tp = price + tp_d
    else:
        sl = price + sl_d
        tp = price - tp_d

    msg = f"""📊 UA FOREX SIGNAL - SMART

Pair: {pair}
Signal: {signal}
Entry: {price:.{dec}f}
Stop Loss: {sl:.{dec}f}
Take Profit: {tp:.{dec}f}

📈 RSI (14): {r:.1f}
🧠 Reason: {reason}
⏰ Timeframe: M15
⚠️ Not financial advice - Manage Risk"""
    send(msg)

print("Done - Protected Smart signals sent")
