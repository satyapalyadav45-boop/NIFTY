import time
import pandas as pd
import pyotp
import requests
from SmartApi import SmartConnect

# ==========================================
# 1. ANGEL ONE CREDENTIALS
# ==========================================
API_KEY = "9D7G5bWC"
USERNAME = "S363362"
PASSWORD = "1587"
TOTP_SECRET = "EOIFFRS36RPMYUPK4ENX6AR6EI"

# ==========================================
# 2. TELEGRAM CREDENTIALS
# ==========================================
TELEGRAM_BOT_TOKEN = "8551290166:AAEKyiIVKI5-UE-gzbNpit0CaLFukVx7TDo"  # Example: "123456789:ABCdefGhIJKlmNoPQ..."
TELEGRAM_CHAT_ID = "841665795"    # Example: "@my_alerts" ya Chat ID "-100123456789"

# ==========================================
# TELEGRAM MESSAGE SENDER FUNCTION
# ==========================================
def send_telegram_alert(message):
    """Telegram channel par message bhejne ke liye function"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        response = requests.post(url, json=payload)
        if response.status_code == 200:
            print("✅ Telegram alert successfully sent!")
        else:
            print(f"❌ Telegram Error: {response.text}")
    except Exception as e:
        print(f"❌ Telegram Request Exception: {e}")

# ==========================================
# ANGEL ONE LOGIN
# ==========================================
try:
    totp_client = pyotp.TOTP(TOTP_SECRET)
    live_otp = totp_client.now()
    
    obj = SmartConnect(api_key=API_KEY)
    data = obj.generateSession(USERNAME, PASSWORD, live_otp)

    if data is not None and data.get('status') == True:
        print("✅ Angel One Login Successful!")
        send_telegram_alert("🟢 *Nifty Signal Bot Started Successfully!*")
    else:
        print("❌ Login Failed! Response:", data)
        exit()
except Exception as e:
    print(f"❌ Connection Error: {e}")
    exit()

# Parameters
SYMBOL_TOKEN = "99926000"  # Nifty Index Token
EXCHANGE = "NSE"
TIMEFRAME = "FIVE_MINUTE"

# Signal tracking variable (taaki ek hi candle par bar-bar same message na jaye)
last_signal = None 

def get_historical_data():
    """Angel One se live data fetch karna"""
    try:
        from_date = (pd.Timestamp.now() - pd.Timedelta(days=5)).strftime("%Y-%m-%d %H:%M")
        to_date = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")
        
        params = {
            "exchange": EXCHANGE,
            "symboltoken": SYMBOL_TOKEN,
            "interval": TIMEFRAME,
            "fromdate": from_date,
            "todate": to_date
        }
        
        candles = obj.getCandleData(params)
        if candles and candles.get('status') and candles.get('data'):
            df = pd.DataFrame(candles['data'], columns=['Timestamp', 'Open', 'High', 'Low', 'Close', 'Volume'])
            df['Close'] = df['Close'].astype(float)
            return df
        else:
            print("Data fetch nahi ho pa raha hai.")
            return None
    except Exception as e:
        print(f"Data Fetching Error: {e}")
        return None

def check_signals():
    global last_signal
    print("\n🔄 Checking Nifty Signals...")
    df = get_historical_data()
    
    if df is not None and len(df) > 20:
        # 9 EMA aur 20 EMA calculation
        df['EMA_9'] = df['Close'].ewm(span=9, adjust=False).mean()
        df['EMA_20'] = df['Close'].ewm(span=20, adjust=False).mean()
        
        # Last COMPLETED Candle (index -2) kyunki current candle (-1) live chal rahi hoti hai
        last_completed = df.iloc[-2]
        close_price = last_completed['Close']
        ema_9 = round(last_completed['EMA_9'], 2)
        ema_20 = round(last_completed['EMA_20'], 2)
        candle_time = last_completed['Timestamp']

        print(f"Time: {candle_time} | Close: {close_price} | 9 EMA: {ema_9} | 20 EMA: {ema_20}")

        # ------------------------------------
        # STRATEGY CONDITIONS
        # ------------------------------------
        # BUY Condition: Close 9 EMA aur 20 EMA dono ke UPAR
        if close_price > ema_9 and close_price > ema_20:
            if last_signal != "BUY":
                message = (
                    f"🚀 *NIFTY BUY SIGNAL GENERATED*\n\n"
                    f"⏰ *Time:* `{candle_time}`\n"
                    f"📈 *Close Price:* `{close_price}`\n"
                    f"🔹 *9 EMA:* `{ema_9}`\n"
                    f"🔹 *20 EMA:* `{ema_20}`\n\n"
                    f"✅ *Condition:* Close above 9 EMA & 20 EMA."
                )
                send_telegram_alert(message)
                last_signal = "BUY"
            else:
                print("BUY Signal already sent for previous candle.")

        # SELL Condition: Close 9 EMA aur 20 EMA dono ke NICHE
        elif close_price < ema_9 and close_price < ema_20:
            if last_signal != "SELL":
                message = (
                    f"🔻 *NIFTY SELL SIGNAL GENERATED*\n\n"
                    f"⏰ *Time:* `{candle_time}`\n"
                    f"📉 *Close Price:* `{close_price}`\n"
                    f"🔹 *9 EMA:* `{ema_9}`\n"
                    f"🔹 *20 EMA:* `{ema_20}`\n\n"
                    f"⚠️ *Condition:* Close below 9 EMA & 20 EMA."
                )
                send_telegram_alert(message)
                last_signal = "SELL"
            else:
                print("SELL Signal already sent for previous candle.")
        else:
            print("⏳ No clear signal (Range/No Crossover).")

# ==========================================
# MAIN EXECUTION LOOP
# ==========================================
print("🏁 Live Nifty Signal Alert System Started...")

while True:
    check_signals()
    # Har 5 minute (300 seconds) me check karega
    time.sleep(300)