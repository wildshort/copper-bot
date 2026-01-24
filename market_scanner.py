import pandas as pd
import requests
import os
import sys

# --- CONFIGURATION ---
URL = "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Cu_cash"

# Retrieve the secrets from GitHub Environment
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

def send_telegram_alert(message):
    """Sends the analysis report to Telegram."""
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("⚠️ Telegram credentials missing. Skipping alert.")
        return

    send_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        response = requests.post(send_url, json=payload)
        response.raise_for_status()
        print("✅ Telegram alert sent successfully!")
    except Exception as e:
        print(f"❌ Failed to send Telegram alert: {e}")

def run_analysis():
    print("⏳ Connecting to Westmetall to fetch Copper data...")

    # Headers to mimic a real browser so Westmetall doesn't block us
    header = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    try:
        # 1. FETCH DATA
        r = requests.get(URL, headers=header)
        r.raise_for_status()
        
        # Parse the HTML table using Pandas
        tables = pd.read_html(r.text)
        df = tables[0] 
        
        # 2. CLEAN DATA
        # Rename columns to standard names
        df.columns = ['Date', 'Cash', 'ThreeMonth', 'Stock']
        
        # Clean numeric columns (remove commas, convert to float)
        cols = ['Cash', 'ThreeMonth', 'Stock']
        for col in cols:
            df[col] = df[col].astype(str).str.replace(',', '', regex=False)
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        # Convert Date format
        df['Date'] = pd.to_datetime(df['Date'], format='%d. %B %Y', errors='coerce')
        df = df.dropna(subset=['Date'])
        df = df.sort_values(by='Date', ascending=True)
        
        # 3. CALCULATE METRICS
        # Spread: Positive = Backwardation (Bullish), Negative = Contango (Bearish)
        df['Spread'] = df['Cash'] - df['ThreeMonth']
        
        # 5-Day Simple Moving Average (SMA) of the Spread
        df['Spread_SMA_5'] = df['Spread'].rolling(window=5).mean()
        
        # Get Today's Data (the last row)
        today = df.iloc[-1]
        
        # 4. GENERATE SIGNAL
        signal = "NEUTRAL"
        if today['Spread'] > today['Spread_SMA_5']:
            signal = "BULLISH (Tightening Supply) 🟢"
        elif today['Spread'] < today['Spread_SMA_5']:
            signal = "BEARISH (Loosening Supply) 🔴"

        # 5. GENERATE REPORT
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
        print(f"❌ Error during analysis: {e}")
        sys.exit(1)

if __name__ == "__main__":
    run_analysis()
