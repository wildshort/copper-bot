import pandas as pd
import requests
import sys

# --- CONFIGURATION ---
URL = "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Cu_cash"

# ⚠️ YOUR CREDENTIALS (FILLED AS REQUESTED)
# DO NOT COMMIT THIS FILE TO GITHUB
TELEGRAM_TOKEN = "8500620905:AAF2XCtTtRCEt8qXIBja8Iv2N4if_bUd3bg"
TELEGRAM_CHAT_ID = "707246649"

def send_telegram_alert(message):
    send_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        requests.post(send_url, json=payload)
        print("✅ Telegram alert sent successfully!")
    except Exception as e:
        print(f"❌ Failed to send Telegram alert: {e}")

def run_analysis():
    print("⏳ Connecting to Westmetall...")
    header = {"User-Agent": "Mozilla/5.0"}

    try:
        r = requests.get(URL, headers=header)
        df = pd.read_html(r.text)[0]
        
        # Clean Data
        df.columns = ['Date', 'Cash', 'ThreeMonth', 'Stock']
        for col in ['Cash', 'ThreeMonth', 'Stock']:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce')
            
        df['Date'] = pd.to_datetime(df['Date'], format='%d. %B %Y', errors='coerce')
        df = df.dropna(subset=['Date']).sort_values(by='Date')
        
        # Analysis
        df['Spread'] = df['Cash'] - df['ThreeMonth']
        df['Spread_SMA_5'] = df['Spread'].rolling(window=5).mean()
        today = df.iloc[-1]
        
        # Signal
        signal = "NEUTRAL"
        if today['Spread'] > today['Spread_SMA_5']:
            signal = "BULLISH (Tightening Supply) 🟢"
        elif today['Spread'] < today['Spread_SMA_5']:
            signal = "BEARISH (Loosening Supply) 🔴"

        # Report
        report = (
            f"📢 **COPPER MARKET UPDATE**\n"
            f"🗓 Date: {today['Date'].strftime('%d %b %Y')}\n\n"
            f"💰 **Prices:**\n"
            f"• Cash: ${today['Cash']:,.2f}\n"
            f"• 3-Month: ${today['ThreeMonth']:,.2f}\n\n"
            f"📊 **Market Structure:**\n"
            f"• Spread: {today['Spread']:.2f} (Cash - 3M)\n"
            f"• 5-Day Avg Spread: {today['Spread_SMA_5']:.2f}\n"
            f"• Stock: {today['Stock']:,.0f} tons\n\n"
            f"🚀 **Signal:** {signal}"
        )
        
        print(report)
        send_telegram_alert(report)

    except Exception as e:
        print(f"❌ Error: {e}")

if __name__ == "__main__":
    run_analysis()
