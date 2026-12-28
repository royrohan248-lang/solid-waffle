import streamlit as st
import yfinance as yf
import pandas as pd
import requests
from google import genai

st.set_page_config(page_title="Shera All-In-One AI", page_icon="🦁")
st.title("🦁 Shera AI: Intraday, Swing & Chat")

# Secrets se safe tareeke se API key lena
GEMINI_API_KEY = st.secrets.get("GEMINI_API_KEY", "")
TELEGRAM_BOT_TOKEN = st.secrets.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = st.secrets.get("TELEGRAM_CHAT_ID", "")

# Market Chunein
assets = {
    "US100 (NASDAQ)": "NQ=F",
    "US30 (Dow Jones)": "YM=F",
    "Gold (XAUUSD)": "GC=F",
    "Bitcoin (BTC/USDT)": "BTC-USD",
    "Ethereum (ETH/USDT)": "ETH-USD",
    "Solana (SOL/USDT)": "SOL-USD",
    "Nvidia (NVDA)": "NVDA"
}

selected_name = st.selectbox("Market / Asset Chunein:", list(assets.keys()))
symbol = assets[selected_name]

# Data nikalne ka function
@st.cache_data(ttl=60)
def get_trade_levels(sym, period, interval, lookback):
    df = yf.Ticker(sym).history(period=period, interval=interval)
    if df.empty:
        return None
    price = round(df['Close'].iloc[-1], 2)
    resistance = round(df['High'].tail(lookback).max(), 2)
    support = round(df['Low'].tail(lookback).min(), 2)
    atr = round((df['High'] - df['Low']).tail(14).mean(), 2)
    heatmap = round(df.nlargest(3, 'Volume')['Close'].mean(), 2)

    buy_entry = round(support + (atr * 0.2), 2)
    buy_sl = round(support - (atr * 1.5), 2)
    buy_tp = max(round(buy_entry + (atr * 3.0), 2), heatmap)

    sell_entry = round(resistance - (atr * 0.2), 2)
    sell_sl = round(resistance + (atr * 1.5), 2)
    sell_tp = min(round(sell_entry - (atr * 3.0), 2), heatmap)

    return {
        "price": price, "support": support, "resistance": resistance,
        "atr": atr, "heatmap": heatmap,
        "buy_entry": buy_entry, "buy_sl": buy_sl, "buy_tp": buy_tp,
        "sell_entry": sell_entry, "sell_sl": sell_sl, "sell_tp": sell_tp,
        "df": df
    }

# Intraday aur Swing ke 2 Alag-Alag Tabs
tab1, tab2 = st.tabs(["⚡ Intraday Trade (15m)", "🌊 Swing Trade (1D)"])

with tab1:
    intra = get_trade_levels(symbol, "5d", "15m", 20)
    if intra:
        c1, c2, c3 = st.columns(3)
        c1.metric("Live Price", f"${intra['price']}")
        c2.metric("🔥 Intraday Heatmap", f"${intra['heatmap']}")
        c3.metric("ATR (15m)", f"${intra['atr']}")

        col1, col2 = st.columns(2)
        with col1:
            st.success(f"**🟢 INTRADAY BUY LIMIT**\n\nEntry: `${intra['buy_entry']}`\n\nWide SL: `${intra['buy_sl']}` | TP: `${intra['buy_tp']}`")
        with col2:
            st.error(f"**🔴 INTRADAY SELL LIMIT**\n\nEntry: `${intra['sell_entry']}`\n\nWide SL: `${intra['sell_sl']}` | TP: `${intra['sell_tp']}`")

with tab2:
    swing = get_trade_levels(symbol, "3mo", "1d", 20)
    if swing:
        c1, c2, c3 = st.columns(3)
        c1.metric("Live Price", f"${swing['price']}")
        c2.metric("🔥 Swing Heatmap", f"${swing['heatmap']}")
        c3.metric("Daily ATR", f"${swing['atr']}")

        col1, col2 = st.columns(2)
        with col1:
            st.success(f"**🟢 SWING BUY LIMIT (2-7 Days)**\n\nEntry: `${swing['buy_entry']}`\n\nWide SL: `${swing['buy_sl']}` | TP: `${swing['buy_tp']}`")
        with col2:
            st.error(f"**🔴 SWING SELL LIMIT (2-7 Days)**\n\nEntry: `${swing['sell_entry']}`\n\nWide SL: `${swing['sell_sl']}` | TP: `${swing['sell_tp']}`")

st.markdown("---")
st.subheader("💬 Shera AI Se Baat Karein")

if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Ram Ram bhai! Main Shera hoon. Upar Intraday aur Swing dono levels aa gaye hain—poochho kya plan hai?"}
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

user_input = st.chat_input("Shera se kuch bhi poochhein...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        if not GEMINI_API_KEY:
            st.warning("⚠️ Pehle Streamlit Settings -> Secrets mein apni GEMINI_API_KEY save karein!")
        else:
            with st.spinner("Shera Intraday aur Swing charts dekh raha hai..."):
                try:
                    client = genai.Client(api_key=GEMINI_API_KEY)
                    context = ""
                    if intra and swing:
                        context = (
                            f"Asset: {selected_name}, Price: ${intra['price']}. "
                            f"Intraday(15m): Support ${intra['support']}, Resistance ${intra['resistance']}, Heatmap ${intra['heatmap']}. "
                            f"Swing(1D): Support ${swing['support']}, Resistance ${swing['resistance']}, Heatmap ${swing['heatmap']}."
                        )
                    prompt = f"Tu 'Shera' pro trader hai (Hinglish mein baat kar). Live Data: {context}. Sawal: {user_input}"
                    response = client.models.generate_content(model="gemini-2.5-flash", contents=prompt)
                    reply = response.text
                    st.write(reply)
                    st.session_state.messages.append({"role": "assistant", "content": reply})
                except Exception as e:
                    st.error(f"Error: {e}")
                    
