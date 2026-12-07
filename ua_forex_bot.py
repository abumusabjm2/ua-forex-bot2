import datetime as dt
import requests, os, json, datetime

TOKEN = os.environ["TELEGRAM_TOKEN"]
CHAT_ID = os.environ["TELEGRAM_CHAT_ID"]

PAIRS = {
    "EUR/USD": ("EURUSD=X", 5, 0.0010, 0.0020, 0.0035),
    "GBP/USD": ("GBPUSD=X", 5, 0.0010, 0.0020, 0.0035),
    "XAU/USD": ("GC=F", 2, 3.0, 6.0, 10.0),
    "BTC/USD": ("BTC-USD", 0, 250.0, 500.0, 900.0),
    "US30": ("^DJI", 1, 100.0, 200.0, 350.0),
    "Crude Oil": ("CL=F", 2, 0.30, 0.60, 1.00),
}
# Format: (symbol, decimals, SL_dist, TP1_dist, TP2_dist)

def get_session():
    hour = dt.datetime.utcnow().hour
    if hour >= 22 or hour < 0:
        return "Sydney 🌏"
    elif hour < 8:
        return "Tokyo / Asia 🌏"
    elif hour < 13:
        return "London 🇬🇧"
    else:
        return "New York 🇺🇸"
        
HISTORY_FILE = "signals_history.json"

def get_data(symbol):
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?range=1d&interval=15m"
        headers = {"User-Agent": "Mozilla/5.0"}
        r = requests.get(url, headers=headers, timeout=15)
        result = r.json()["chart"]["result"][0]
        closes = [c for c in result["indicators"]["quote"][0]["close"] if c is not None]
        price = result["meta"]["regularMarketPrice"]
        return float(price), closes
    except:
        return None, []

def rsi(closes, period=14):
    if len(closes) < period + 1: return 50
    gains, losses = [], []
    for i in range(1, period + 1):
        diff = closes[-i] - closes[-i-1]
        if diff > 0: gains.append(diff)
        else: losses.append(abs(diff))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0: return 100
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def sma(closes, period):
    if len(closes) < period: return closes[-1]
    return sum(closes[-period:]) / period

def send(msg):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    requests.post(url, json={"chat_id": CHAT_ID, "text": msg})

def load_history():
    try:
        with open(HISTORY_FILE, "r") as f: return json.load(f)
    except: return []

def save_history(h):
    with open(HISTORY_FILE, "w") as f: json.dump(h, f, indent=2)

FALLBACK = {"EUR/USD": 1.0850, "GBP/USD": 1.2700, "XAU/USD": 2650.0, "BTC/USD": 97000.0, "US30": 44200.0, "Crude Oil": 68.50}
history = load_history()
# --- ECONOMIC CALENDAR ---
def get_news():
    try:
        url = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"
        r = requests.get(url, timeout=15)
        return r.json()
    except:
        return []

NEWS_MAP = {
    "EUR/USD": ["EUR","USD"],
    "GBP/USD": ["GBP","USD"],
    "XAU/USD": ["USD"],
    "BTC/USD": ["USD"],
    "US30": ["USD"],
    "Crude Oil": ["USD"],
}

def check_news(pair):
    events = get_news()
    now = dt.datetime.utcnow()
    warnings = []
    bias = None  # "BUY" or "SELL" for the pair
    for e in events:
        curr = e.get("country","")
        if curr not in NEWS_MAP.get(pair, []):
            continue
        if e.get("impact","") != "High":
            continue
        # Time na Forex Factory yana UTC
        try:
            event_time = dt.datetime.strptime(e.get("date",""), "%Y-%m-%dT%H:%M:%S")
        except:
            continue
        diff_hours = (event_time - now).total_seconds() / 3600
        # Lagos time = UTC + 1
        lagos_time = event_time + dt.timedelta(hours=1)
        title = e.get("title","")
        actual = e.get("actual","")
        forecast = e.get("forecast","")
        previous = e.get("previous","")

        # 1. News yana zuwa cikin 2 hours
        if 0 <= diff_hours <= 2:
            warnings.append(f"⛔ {title} ({curr}) - {lagos_time.strftime('%A %H:%M')} Lagos - HIGH IMPACT")
        # 2. News ya riga ya fito a cikin 1h da ta wuce, mu duba Actual vs Forecast
        if -1 <= diff_hours < 0 and actual not in ["", None] and forecast not in ["", None]:
            try:
                a, f = float(str(actual).replace("%","").replace("K","")), float(str(forecast).replace("%","").replace("K",""))
                # Idan curr shine base currency na pair, BUY = currency ta yi karfi
                is_base = pair.startswith(curr) or (curr=="USD" and pair in ["XAU/USD","BTC/USD","US30","Crude Oil"])
                if a > f:
                    bias = "BUY" if is_base else "SELL"
                    warnings.append(f"📰 {title}: Actual {actual} > Forecast {forecast} = {curr} Strong")
                elif a < f:
                    bias = "SELL" if is_base else "BUY"
                    warnings.append(f"📰 {title}: Actual {actual} < Forecast {forecast} = {curr} Weak")
            except:
                pass
    return warnings, bias
# --- 1. DUBA OLD SIGNALS: Shin sun ci nasara? ---
updated = []
for h in history:
    if h.get("status") != "OPEN": 
        updated.append(h); continue
    # Duba farashi yanzu
    sym = PAIRS[h["pair"]][0]
    price_now, _ = get_data(sym)
    if price_now is None: 
        updated.append(h); continue
    win = loss = False
    if h["signal"] == "BUY":
        if price_now >= h["tp2"]: win = True; result = "WIN TP2 🏆"
        elif price_now >= h["tp1"]: win = True; result = "WIN TP1 ✅"
        elif price_now <= h["sl"]: loss = True; result = "LOSS ❌"
        else: updated.append(h); continue
    else: # SELL
        if price_now <= h["tp2"]: win = True; result = "WIN TP2 🏆"
        elif price_now <= h["tp1"]: win = True; result = "WIN TP1 ✅"
        elif price_now >= h["sl"]: loss = True; result = "LOSS ❌"
        else: updated.append(h); continue
    
    h["status"] = "CLOSED"
    h["result"] = result
    h["closed_price"] = price_now
    updated.append(h)
    send(f"📊 RESULT UPDATE\n\nPair: {h['pair']}\nSignal: {h['signal']} @ {h['entry']}\nResult: {result}\nClosed Price: {price_now}")

history = updated
save_history(history)

# --- 2. WIN RATE ---
def get_winrate(pair):
    closed = [x for x in history if x["pair"] == pair and x.get("status") == "CLOSED"]
    if not closed: return "No data yet"
    wins = len([x for x in closed if "WIN" in x["result"]])
    rate = wins / len(closed) * 100
    return f"{wins}/{len(closed)} Wins = {rate:.0f}%"

# --- 3. SABON SIGNALS ---
for pair, (sym, dec, sl_d, tp1_d, tp2_d) in PAIRS.items():
    price, closes = get_data(sym)
    if price is None:
        price = FALLBACK[pair]; closes = [price]*30
    r = rsi(closes); trend = sma(closes, 50); sma20 = sma(closes, 20)
    news_warnings, news_bias = check_news(pair)
    if news_warnings:
        if any("⛔" in w for w in news_warnings):
            msg = f"""📊 UA FOREX SIGNAL - NEWS FILTER
Pair: {pair}
Session: {get_session()}
Signal: WAIT ⏳ - NEWS COMING
Price Now: {price:.{dec}f}

{chr(10).join(news_warnings)}

⚠️ Kada ka shiga trade har sai News ya wuce"""
            send(msg)
            continue
    if r < 30 and price > trend:
        signal = "BUY"; reason = f"RSI Oversold ({r:.0f}) + Bounce - Good BUY"
    elif r > 70 and price < trend:
        signal = "SELL"; reason = f"RSI Overbought ({r:.0f}) + Rejection - Good SELL"
    elif r > 70:
        signal = "WAIT"; reason = f"PROTECTED - RSI Overbought ({r:.0f}), Too expensive to BUY"
    elif r < 30:
        signal = "WAIT"; reason = f"PROTECTED - RSI Oversold ({r:.0f}), Too cheap to SELL"
    elif price > sma20 and price > trend:
        signal = "BUY"; reason = f"Uptrend, RSI {r:.0f} (Safe Zone)"
    elif price < sma20 and price < trend:
        signal = "SELL"; reason = f"Downtrend, RSI {r:.0f} (Safe Zone)"
    else:
        signal = "WAIT"; reason = f"No setup - RSI {r:.0f}"

    winrate = get_winrate(pair)

    if signal == "WAIT":
    # Kada ka tsallake, ka tura WAIT suma don sanin bot yana aiki
    send(f"""⏳ UA FOREX - WAIT
Pair: {pair}
Price: {price:.2f}
Reason: {reason}
RSI: {r:.1f}
Bot yana aiki, babu setup yanzu.""")
    continue

    if signal == "BUY":
        sl = price - sl_d; tp1 = price + tp1_d; tp2 = price + tp2_d
        emoji = "🟢"
    else:
        sl = price + sl_d; tp1 = price - tp1_d; tp2 = price - tp2_d
        emoji = "🔴"

    # Ajiye signal don tracker
    history.append({
        "pair": pair, "signal": signal, "entry": price, "sl": sl,
        "tp1": tp1, "tp2": tp2, "status": "OPEN",
        "time": str(datetime.datetime.now())
    })
    save_history(history)

    send(f"""📊 UA FOREX - PRO

Pair: {pair}
Session: {get_session()}
Signal: {signal} {emoji}
Entry: {price:.{dec}f}
Stop Loss: {sl:.{dec}f}
Take Profit 1: {tp1:.{dec}f} (Take 50% profit)
Take Profit 2: {tp2:.{dec}f} (Let it run)

📈 RSI: {r:.1f}
🧠 Reason: {reason}
🏆 Win Rate ({pair}): {winrate}
⏰ M15 - Manage Risk""")

print("Done Pro")
# --- DAILY SUMMARY - Karfe 7 na safe (6 UTC) ---
import datetime as dt
now_utc = dt.datetime.utcnow()
# 6 UTC = 7am Lagos
if now_utc.hour == 6:
    closed = [x for x in history if x.get("status") == "CLOSED"]
    open_trades = [x for x in history if x.get("status") == "OPEN"]
    
    total = len(closed)
    wins = len([x for x in closed if "WIN" in x.get("result","")])
    losses = len([x for x in closed if "LOSS" in x.get("result","")])
    win_rate = (wins / total * 100) if total > 0 else 0
    
    # Mafi kyawun pair
    best = ""
    for pair_name in PAIRS:
        c = [x for x in closed if x["pair"] == pair_name]
        if c:
            w = len([x for x in c if "WIN" in x.get("result","")])
            best += f"\n{pair_name}: {w}/{len(c)} Wins"
    if not best:
        best = "\nNo closed trades yet - Today is first day"
    
    summary = f"""☀️ UA FOREX - DAILY SUMMARY

📅 Date: {now_utc.strftime('%Y-%m-%d')}

📊 TOTAL RESULTS:
Total Closed: {total}
Wins: {wins} ✅
Losses: {losses} ❌
Win Rate: {win_rate:.0f}%

🏆 BY PAIR:{best}

🔓 OPEN TRADES NOW: {len(open_trades)}
"""
    for t in open_trades:
        summary += f"\n- {t['pair']} {t['signal']} @ {t['entry']}"
    
    summary += "\n\n💪 Good morning! New signals coming every hour."
    send(summary)

print("Done Pro")
