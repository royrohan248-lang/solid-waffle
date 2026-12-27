import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from datetime import datetime

st.set_page_config(page_title="Shera AI Trading Bot", page_icon="🦁", layout="wide")

st.title("🦁 Shera AI Trading Bot")
st.caption("Gold (XAUUSD) & Crypto Smart Signal Scanner • ATR & Key Levels")

# Sidebar Settings
st.sidebar.header("⚙️ Bot Settings")
asset_map = {
    "Gold (GC=F / XAUUSD)": "GC=F",
    "Bitcoin (BTC-USD)": "BTC-USD",
    "Ethereum (ETH-USD)": "ETH-USD",
    "Solana (SOL-USD)": "SOL-USD"
}
selected_label = st.sidebar.selectbox("Asset चुनें", list(asset_map.keys()))
ticker = asset_map[selected_label]

timeframe = st.sidebar.selectbox("Timeframe चुनें", ["15m", "1h", "4h"], index=0)
atr_mult = st.sidebar.slider("ATR Stop-Loss Multiplier (Trap से बचने के लिए)", 1.5, 4.0, 2.5, 0.1)

st.sidebar.divider()
st.sidebar.subheader("📲 Telegram Alerts (Optional)")
tg_token = st.sidebar.text_input("Bot Token", type="password")
tg_chat_id = st.sidebar.text_input("Chat ID")

def send_telegram(msg):
    if tg_token and tg_chat_id:
        url = f"https://telegram.org{tg_token}/sendMessage"
        try:
            requests.post(url, json={"chat_id": tg_chat_id, "text": msg, "parse_mode": "Markdown"}, timeout=5)
            return True
        except Exception:
            return False
    return False

@st.cache_data(ttl=60)
def get_market_data(symbol, interval):
    period = "5d" if interval == "15m" else "1mo"
    df = yf.download(symbol, period=period, interval=interval, progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)
    return df

df = get_market_data(ticker, timeframe)

if df.empty or len(df) < 30:
    st.error("डेटा लोड नहीं हो पाया। थोड़ी देर बाद रिफ्रेश करें।")
    st.stop()

# Indicators Calculation (EMA, ATR, Support/Resistance)
df["EMA20"] = df["Close"].ewm(span=20, adjust=False).mean()
df["EMA50"] = df["Close"].ewm(span=50, adjust=False).mean()

high_low = df["High"] - df["Low"]
high_close = np.abs(df["High"] - df["Close"].shift())
low_close = np.abs(df["Low"] - df["Close"].shift())
tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
df["ATR"] = tr.rolling(14).mean()

# Key Support & Resistance (Last 20 candles)
resistance = df["High"].iloc[-21:-1].max()
support = df["Low"].iloc[-21:-1].min()

last = df.iloc[-1]
price = float(last["Close"])
atr = float(last["ATR"])
ema20 = float(last["EMA20"])
ema50 = float(last["EMA50"])

# Smart Signal Logic (Avoids Ranging Market)
near_support = abs(price - support) <= (atr * 0.8)
near_resistance = abs(price - resistance) <= (atr * 0.8)

signal = "WAIT (No Clear Level)"
signal_color = "off"
sl = 0.0
tp = 0.0

if price > ema50 and near_support:
    signal = "BUY / LONG 🟢"
    sl = price - (atr * atr_mult)
    tp = price + (atr * atr_mult * 2)
elif price < ema50 and near_resistance:
    signal = "SELL / SHORT 🔴"
    sl = price + (atr * atr_mult)
    tp = price - (atr * atr_mult * 2)

# Dashboard Metrics
col1, col2, col3, col4 = st.columns(4)
col1.metric("Live Price", f"${price:,.2f}")
col2.metric("Shera Signal", signal)
col3.metric("Support Level", f"${support:,.2f}")
col4.metric("Resistance Level", f"${resistance:,.2f}")

st.divider()

if "BUY" in signal or "SELL" in signal:
    st.success(f"🎯 **Active Trade Setup ({selected_label})**")
    c1, c2, c3 = st.columns(3)
    c1.info(f"**Entry:** ${price:,.2f}")
    c2.error(f"**Wide ATR Stop-Loss:** ${sl:,.2f}")
    c3.success(f"**Target (1:2 RR):** ${tp:,.2f}")
else:
    st.warning("⏳ मार्केट अभी बीच रेंज में है। Shera Bot सिर्फ मजबूत Support या Resistance पर ही सिग्नल देगा ताकि Stop-Loss हंट न हो।")

# Price Chart
st.subheader(f"📊 {selected_label} ({timeframe}) Live Chart")
st.line_chart(df[["Close", "EMA20", "EMA50"]].tail(60))

# Manual Telegram Alert Button
if st.button("📲 Send Signal Card to Telegram"):
    card = (
        f"🦁 *SHERA AI TRADE CARD*\n"
        f"• *Asset:* {selected_label} ({timeframe})\n"
        f"• *Signal:* {signal}\n"
        f"• *Price:* ${price:,.2f}\n"
        f"• *Support:* ${support:,.2f} | *Resistance:* ${resistance:,.2f}\n"
        f"• *ATR SL:* ${sl:,.2f} | *TP:* ${tp:,.2f}\n"
        f"• *Time:* {datetime.now().strftime('%H:%M:%S')}"
    )
    if send_telegram(card):
        st.toast("Telegram पर सिग्नल भेज दिया गया!", icon="✅")
    else:
        st.error("पहले बाईं तरफ (Sidebar) में Telegram Bot Token और Chat ID डालें।")
        
