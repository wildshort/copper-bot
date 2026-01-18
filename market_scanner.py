import pandas as pd
import requests
import sys

def run_analysis():
    # 1. SETUP: Define the URL
    url = "https://www.westmetall.com/en/markdaten.php?action=table&field=LME_Cu_cash"
    print("⏳ Connecting to Westmetall to fetch Copper data...")
    
    # User-Agent to make the script look like a real browser
    header = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
    }
    
    try:
        # 2. FETCH DATA
        r = requests.get(url, headers=header)
        r.raise_for_status() # Check for connection errors
        
        # Parse the HTML table
        tables = pd.read_html(r.text)
        df = tables[0] # The main data is usually in the first table
        
        # 3. CLEAN DATA
        # Rename columns to standard names
        # Expected Westmetall columns: [Date, LME Copper Cash-Settlement, LME Copper 3-month, LME Copper stock]
        df.columns = ['Date', 'Cash', 'ThreeMonth', 'Stock']
        
        # Clean numeric columns (remove ',' and convert to float)
        cols = ['Cash', 'ThreeMonth', 'Stock']
        for col in cols:
            # Force to string -> remove comma -> convert to float
            df[col] = df[col].astype(str).str.replace(',', '', regex=False)
            df[col] = pd.to_numeric(df[col], errors='coerce')
            
        # Convert Date to datetime object for sorting
        # Westmetall date format is usually "DD. Month YYYY" (e.g., "16. January 2026")
        df['Date'] = pd.to_datetime(df['Date'], format='%d. %B %Y', errors='coerce')
        
        # Drop rows where date parsing failed
        df = df.dropna(subset=['Date'])
        
        # Sort Oldest -> Newest to calculate Moving Average correctly
        df = df.sort_values(by='Date', ascending=True)
        
        # 4. CALCULATE METRICS
        # Calculate the Spread (Panic Fee)
        # Positive Spread = Backwardation (Cash > 3M) = Bullish/Shortage
        df['Spread'] = df['Cash'] - df['ThreeMonth']
        
        # Calculate 5-Day Simple Moving Average (SMA) of the Spread
        df['Spread_SMA_5'] = df['Spread'].rolling(window=5).mean()
        
        # Get Today's Data (The last row in the sorted dataframe)
        today = df.iloc[-1]
        
        # 5. GENERATE SIMPLE REPORT
        print("\n" + "="*40)
        print(f"📢 COPPER MARKET UPDATE: {today['Date'].strftime('%d %b %Y')}")
        print("="*40)
        
        # Logic Variables
        current_spread = today['Spread']
        avg_spread_5d = today['Spread_SMA_5']
        
        # Rename for clarity
        panic_fee = current_spread 
        
        # --- DECISION ENGINE ---
        status_emoji = ""
        headline = ""
        explanation = ""
        action = ""

        # Check if data is missing for MA
        if pd.isna(avg_spread_5d):
             status_emoji = "⚠️"
             headline = "INSUFFICIENT DATA"
             explanation = "Not enough data points yet to calculate the 5-day average."
             action = "ACTION: WAIT FOR MORE DATA"
        
        # SCENARIO 1: The Panic is Growing (BUY)
        # We check if Spread is positive AND growing above the average
        elif panic_fee > avg_spread_5d and panic_fee > 0:
            status_emoji = "🚀"
            headline = "HIGH DEMAND (Shortage)"
            explanation = "Buyers are desperate. They are paying MORE today for immediate Copper compared to the 5-day average."
            action = "ACTION: BUY / HOLD"

        # SCENARIO 2: The Panic is Fading (SELL)
        # We check if Spread is positive BUT dropping below average
        elif panic_fee < avg_spread_5d and panic_fee > 0:
            status_emoji = "❄️"
            headline = "COOLING DOWN"
            explanation = "The panic is settling. Buyers are paying LESS of a premium today than earlier this week."
            action = "ACTION: SELL / TAKE PROFIT"

        # SCENARIO 3: Normal Market (Contango)
        # Spread is negative (Cash < 3M)
        else:
            status_emoji = "😴"
            headline = "NORMAL / PLENTY OF SUPPLY"
            explanation = "There is no shortage. Future prices are higher than today's prices (Normal)."
            action = "ACTION: DO NOTHING / WAIT"

        # --- OUTPUT ---
        print(f"{status_emoji} MARKET MOOD: {headline}")
        print("-" * 40)
        print(f"💡 WHY? {explanation}")
        print("-" * 40)
        print(f"💰 {action}")
        print("-" * 40)
        
        # Data Table
        print("📊 THE NUMBERS:")
        print(f"   • Immediate Price: ${today['Cash']:,.0f}")
        print(f"   • Extra Fee Paid:  ${panic_fee:,.0f} (Panic Score)")
        if not pd.isna(avg_spread_5d):
            print(f"   • 5-Day Average:   ${avg_spread_5d:,.0f}")
        else:
            print(f"   • 5-Day Average:   (Calculating...)")
            
        print(f"   • Stock Level:     {today['Stock']:,.0f} tonnes")

    except Exception as e:
        print(f"❌ Error: {e}")
        # Exit with error code so GitHub Actions knows it failed
        sys.exit(1)

if __name__ == "__main__":
    run_analysis()
