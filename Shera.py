import streamlit as st
import yfinance as yf
import pandas as pd
import requests
from google import genai

st.set_page_config(page_title="Shera All-In-One AI", page_icon="🦁")
st.title("🦁 Shera All-In-One: Scanner, Heatmap & AI Chat")

# ==========================================
# 1. APNI KEYS YAHAN BHAREN (SIRF GEMINI KEY ZAROORI HAI)
# ==========================================
GEMINI_API_KEY = "YAHAN_APNI_GEMINI_API_KEY_DALEIN"
TELEGRAM_BOT_TOKEN = "YAHAN_APNA_TELEGRAM_TOKEN_DALEIN"
TELEGRAM_CHAT_ID = "YAHAN_APNI_CHAT_ID_DALEIN"

# ==========================================
# 2. SAARE MARKETS (US100, US30, GOLD, BINANCE CRYPTO)
# ==========================================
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

# Live Data + Heatmap Function
@st.cache_data(ttl=60)
def get_market_data(sym):
    df = yf.Ticker(sym).history(period="5d", interval="15m")
    if df.empty:
        return None
    price = round(df['Close'].iloc[-1], 2)
    resistance = round(df['High'].tail(20).max(), 2)
    support = round(df['Low'].tail(20).min(), 2)
    atr = round((df['High'] - df['Low']).tail(14).mean(), 2)
    heatmap = round(df.nlargest(3, 'Volume')['Close'].mean(), 2)
    return {
        "price": price, "resistance": resistance, "support": support,
        "atr": atr, "heatmap": heatmap, "df": df
    }

data = get_market_data(symbol)

if data:
    # Live Price, Heatmap aur ATR
    c1, c2, c3 = st.columns(3)
    c1.metric("Live Price", f"${data['price']}")
    c2.metric("🔥 Heatmap Magnet", f"${data['heatmap']}")
    c3.metric("ATR (Sweep Filter)", f"${data['atr']}")

    # Buy & Sell Limit Orders (Wide SL ke saath)
    buy_entry = round(data['support'] + (data['atr'] * 0.2), 2)
    buy_sl = round(data['support'] - (data['atr'] * 1.5), 2)
    buy_tp = max(round(buy_entry + (data['atr'] * 3.0), 2), data['heatmap'])

    sell_entry = round(data['resistance'] - (data['atr'] * 0.2), 2)
    sell_sl = round(data['resistance'] + (data['atr'] * 1.5), 2)
    sell_tp = min(round(sell_entry - (data['atr'] * 3.0), 2), data['heatmap'])

    col1, col2 = st.columns(2)
    with col1:
        st.success(f"**🟢 BUY LIMIT ORDER**\n\nEntry: `${buy_entry}`\n\nWide SL: `${buy_sl}` | TP: `${buy_tp}`")
    with col2:
        st.error(f"**🔴 SELL LIMIT ORDER**\n\nEntry: `${sell_entry}`\n\nWide SL: `${sell_sl}` | TP: `${sell_tp}`")

    # Telegram Alert Button
    if st.button("📲 Yeh Signal Telegram Par Bhejein"):
        if "YAHAN_" in TELEGRAM_BOT_TOKEN:
            st.warning("Pehle code mein apna Telegram Token aur Chat ID dalein.")
        else:
            msg = (
                f"🚨 *SHERA ALERT: {selected_name}*\n"
                f"💰 Live Price: ${data['price']}\n"
                f"🔥 Heatmap Magnet: ${data['heatmap']}\n"
                f"🟢 Buy Limit: ${buy_entry} (SL: ${buy_sl} | TP: ${buy_tp})\n"
                f"🔴 Sell Limit: ${sell_entry} (SL: ${sell_sl} | TP: ${sell_tp})"
            )
            tg_url = "https://telegram.org" + TELEGRAM_BOT_TOKEN + "/sendMessage"
            requests.post(tg_url, data={"chat_id": TELEGRAM_CHAT_ID, "text": msg, "parse_mode": "Markdown"})
            st.toast("Telegram par signal bhej diya gaya!")

    with st.expander("📈 Live Price Chart Dekhein"):
        st.line_chart(data['df']['Close'])

st.markdown("---")
st.subheader("💬 Shera AI Se Baat Karein")

# Chat History
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Ram Ram bhai! Main Shera hoon. Upar se US100, US30, Gold ya Crypto chuno aur poochho kahan trade lena hai!"}
    ]

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.write(msg["content"])

# Chat Input
user_input = st.chat_input("Shera se kuch bhi poochhein...")

if user_input:
    st.session_state.messages.append({"role": "user", "content": user_input})
    with st.chat_message("user"):
        st.write(user_input)

    with st.chat_message("assistant"):
        with st.spinner("Shera chart dekh raha hai..."):
            try:
                client = genai.Client(api_key=GEMINI_API_KEY)
                market_info = ""
                if data:
                    market_info = (
                        f"Asset: {selected_name}, Live Price: ${data['price']}, "
                        f"Support: ${data['support']}, Resistance: ${data['resistance']}, "
                        f"Heatmap Magnet: ${data['heatmap']}, ATR: ${data['atr']}."
                    )
                
                prompt = f"""
                Tu 'Shera' hai, ek pro trading assistant jo Hinglish mein baat karta hai.
                Live Data: {market_info}
                User ka sawal: {user_input}
                
                Rules:
                - Seedha aur practical jawab de.
                - Agar price support aur resistance ke beech mein hai toh 'WAIT' karne ki salah de.
                - Stop loss hamesha wide (ATR ke hisaab se) rakhne ko bol taaki sweep na ho.
                """
                response = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=prompt
                )
                reply = response.text
                st.write(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                st.error(f"API Key check karein: {e}")
                
