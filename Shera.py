import yfinance as yf
from openai import OpenAI

# 1. DeepSeek AI Setup
client = OpenAI(
    api_key="YAHAN_APNI_DEEPSEEK_API_KEY_DALEIN", 
    base_url="https://deepseek.com"
)

# 2. US Market Data Fetch Karne Ka Function
def get_us_market_data(symbol="NVDA"):
    ticker = yf.Ticker(symbol)
    # 15-minute ke timeframe par pichle 5 din ka data
    df = ticker.history(period="5d", interval="15m")
    
    latest_close = round(df['Close'].iloc[-1], 2)
    high_level = round(df['High'].tail(20).max(), 2)
    low_level = round(df['Low'].tail(20).min(), 2)
    
    return f"Symbol: {symbol} | Current Price: ${latest_close} | Recent Resistance: ${high_level} | Recent Support: ${low_level}"

# 3. DeepSeek Se Deep Trading Analysis Karwana
def ask_shera_deepseek(market_info):
    prompt = f"""
    Tu 'Shera' ek expert US Market AI trader hai. Niche diye gaye data ka deep analysis kar:
    {market_info}
    
    Sirf tabhi BUY ya SELL bata jab price Support ya Resistance ke paas ho. 
    Chhota aur clear jawab de:
    1. Signal (BUY / SELL / WAIT)
    2. Entry Price
    3. Stop Loss (thoda wide rakhein taaki sweep na ho)
    4. Target
    5. Short Logic (Hinglish mein)
    """
    
    response = client.chat.completions.create(
        model="deepseek-chat", # Deep reasoning ke liye 'deepseek-reasoner' bhi use kar sakte hain
        messages=[
            {"role": "system", "content": "You are Shera, a professional quantitative trading AI."},
            {"role": "user", "content": prompt}
        ]
    )
    return response.choices[0].message.content

# --- Test Run ---
us_data = get_us_market_data("^IXIC") # NASDAQ check karne ke liye
print("Market Data:", us_data)

shera_signal = ask_shera_deepseek(us_data)
print("\nShera AI Analysis:\n", shera_signal)
