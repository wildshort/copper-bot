import pandas as pd
import requests
import os
import sys
import time

# --- CONFIGURATION ---
# We loop through these metals. 
# Keys = Westmetall URL codes, Values = Display Names
METALS = {
    "Cu": "Copper",
    "Al": "Aluminium",
    "Zn": "Zinc",
    "Ni": "Nickel",
    "Pb": "Lead",
    "Sn": "Tin"
}

BASE_URL = "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_{}_cash"

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID")

def send_telegram_alert(message):
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        print("⚠️ Telegram credentials missing.")
        return

    send_url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "Markdown"
    }
    try:
        requests.post(send_url, json=payload)
    except Exception as e:
        print(f"❌ Telegram Fail: {e}")

def get_metal_data(symbol, name):
    """Fetches and analyzes data for a single metal."""
    url = BASE_URL.format(symbol)
    print(f"⏳ Fetching {name}...")
    
    header = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }

    try:
        r = requests.get(url, headers=header)
        r.raise_for_status()
        
        # Parse Table
        df = pd.read_html(r.text)[0]
        df.columns = ['Date', 'Cash', 'ThreeMonth', 'Stock']
        
        # Clean Data
        for col in ['Cash', 'ThreeMonth', 'Stock']:
            df[col] = df[col].astype(str).str.replace(',', '', regex=False)
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        df['Date'] = pd.to_datetime(df['Date'], format='%d. %B %Y', errors='coerce')
        df = df.dropna(subset=['Date']).sort_values(by='Date')
        
        # Analysis
        df['Spread'] = df['Cash'] - df['ThreeMonth']
        df['Spread_SMA_5'] = df['Spread'].rolling(window=5).mean()
        today = df.iloc[-1]
        
        # Signal Logic
        trend = "⚪️"
        if today['Spread'] > today['Spread_SMA_5']:
            trend = "🟢 Bullish" # Tightening
        elif today['Spread'] < today['Spread_SMA_5']:
            trend = "🔴 Bearish" # Loosening
            
        return {
            "name": name,
            "price": today['Cash'],
            "spread": today['Spread'],
            "stock": today['Stock'],
            "trend": trend,
            "date": today['Date'].strftime('%d %b')
        }

    except Exception as e:
        print(f"❌ Error fetching {name}: {e}")
        return None

def run_analysis():
    print("🚀 Starting Multi-Metal Scan...")
    results = []
    
    # Loop through all metals
    for symbol, name in METALS.items():
        data = get_metal_data(symbol, name)
        if data:
            results.append(data)
        time.sleep(1) # Polite delay to not overload the server
    
    if not results:
        print("❌ No data fetched.")
        sys.exit(1)

    # Build the Big Report
    date_str = results[0]['date']
    report = f"🌍 **LME MARKET UPDATE ({date_str})**\n"
    report += "━━━━━━━━━━━━━━━━━━\n"
    
    for r in results:
        report += (
            f"**{r['name']}** {r['trend']}\n"
            f"💰 ${r['price']:,.0f} | 📉 Sprd: {r['spread']:.1f}\n"
            f"📦 Stk: {r['stock']:,.0f}\n"
            f"──────────────────\n"
        )
    
    print(report)
    send_telegram_alert(report)

if __name__ == "__main__":
    run_analysis()
