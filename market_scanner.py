import pandas as pd
import requests
import os

def run_analysis():
    # 1. FETCH DATA
    url = "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Cu_cash"
    print("⏳ Connecting to Westmetall...")
    
    header = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        r = requests.get(url, headers=header)
        tables = pd.read_html(r.text)
        df = tables[0] # Usually the first table
        
        # 2. CLEAN DATA
        # Rename columns to standard names
        df.columns = ['Date', 'Cash', 'ThreeMonth', 'Stock']
        
        # Clean numeric strings (remove commas, convert to float)
        cols = ['Cash', 'ThreeMonth', 'Stock']
        for col in cols:
            df[col] = df[col].astype(str).str.replace(',', '').astype(float)
            
        # Convert Date and Sort (Oldest to Newest for Moving Average)
        df['Date'] = pd.to_datetime(df['Date'], format='%d. %B %Y')
        df = df.sort_values(by='Date', ascending=True)
        
        # 3. CALCULATE METRICS
        # Calculate the Spread (Cash - 3Month)
        df['Spread'] = df['Cash'] - df['ThreeMonth']
        
        # Calculate 5-Day SMA of the Spread
        df['Spread_SMA_5'] = df['Spread'].rolling(window=5).mean()
        
        # Get Today's Data (Last row)
        today = df.iloc[-1]
        
        # 4. GENERATE SIGNALS
        print("\n" + "="*50)
        print(f"📢 COPPER MARKET REPORT: {today['Date'].strftime('%Y-%m-%d')}")
        print("="*50)
        
        print(f"🔹 Cash Price:      ${today['Cash']:,.2f}")
        print(f"🔹 3-Month Price:   ${today['ThreeMonth']:,.2f}")
        print(f"🔹 Stock Level:     {today['Stock']:,.0f} tonnes")
        print("-" * 50)
        
        # Core Strategy Logic
        current_spread = today['Spread']
        avg_spread_5d = today['Spread_SMA_5']
        
        print(f"📊 Current Spread:       ${current_spread:.2f}")
        print(f"📈 5-Day Average Spread: ${avg_spread_5d:.2f}")
        
        print("-" * 50)
        print("SIGNAL ANALYSIS:")
        
        if current_spread > avg_spread_5d:
            print("🟢 STATUS: WIDENING (Above 5-Day Avg)")
            print("👉 ACTION: BUY / HOLD (Squeeze is accelerating)")
        elif current_spread < avg_spread_5d:
            print("🔴 STATUS: SHORTENING (Below 5-Day Avg)")
            print("👉 ACTION: SELL / EXIT (Panic is fading)")
        else:
            print("⚪ STATUS: NEUTRAL")

    except Exception as e:
        print(f"❌ Error: {e}")
        # This ensures GitHub Actions marks the run as failed if script crashes
        exit(1)

if __name__ == "__main__":
    run_analysis()