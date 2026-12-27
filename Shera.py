import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import requests
from datetime import datetime

st.set_page_config(page_title="Shera AI Trading Bot", page_icon="🦁", layout="wide")

st.title("🦁 Shera AI Trading Bot")
st.caption("Binance Live Crypto + Gold • Liquidity Heatmap + Shera AI Chat")

# Sidebar Settings
st.sidebar.header("⚙️ Bot Settings")
asset_map = {
    "Bitcoin (Binance BTCUSDT)": ("BINANCE", "BTCUSDT", "BTC-USD"),
    "Ethereum (Binance ETHUSDT)": ("BINANCE", "ETHUSDT", "ETH-USD"),
    "Solana (Binance SOLUSDT)": ("BINANCE", "SOLUSDT", "SOL-USD"),
    "Gold (XAUUSD / GC=F)": ("YF", "GC=F", "GC=F")
}
selected_label = st.sidebar.selectbox("Asset चुनें", list(asset_map.keys()))
source, b_sym, yf_sym = asset_map[selected_label]

timeframe = st.sidebar.selectbox("Timeframe चुनें", ["15m", "1h", "4h"], index=0)
atr_mult = st.sidebar.slider("ATR Stop-Loss Multiplier", 1.5, 4.0, 2.5, 0.1)

st.sidebar.divider()
st.sidebar.subheader("📲 Telegram Connection")
tg_token = st.sidebar.text_input("1. Bot Token डालें", type="password")
tg_chat_id = st.sidebar.text_input("2. Chat ID डालें")
auto_tg = st.sidebar.checkbox("BUY/SELL सिग्नल आते ही अपने आप Telegram भेजें", value=False)

def send_telegram(msg):
    if tg_token and tg_chat_id:
        url = f"https://telegram.org{tg_token.strip()}/sendMessage"
        try:
            r = requests.post(url, json={"chat_id": tg_chat_id.strip(), "text": msg, "parse_mode": "Markdown"}, timeout=8)
            return r.status_code == 200
        except Exception:
            return False
    return False

if st.sidebar.button("🔔 Test Telegram Connection"):
    if send_telegram("🦁 *Shera AI Bot Connected!* अब आपको लाइव सिग्नल यहीं मिलेंगे।"):
        st.sidebar.success("✅ Telegram जुड़ गया! अपना मैसेज चेक करें।")
    else:
        st.sidebar.error("❌ गलत Token या Chat ID है, या आपने Bot को /start नहीं भेजा।")

@st.cache_data(ttl=30)
def get_binance_data(sym, interval):
    endpoints = [
        f"https://binance.vision{sym}&interval={interval}&limit=100",
        f"https://binance.com{sym}&interval={interval}&limit=100",
        f"https://binance.us{sym}&interval={interval}&limit=100"
    ]
    for url in endpoints:
        try:
            res = requests.get(url, timeout=8)
            if res.status_code == 200:
                data = res.json()
                if isinstance(data, list) and len(data) > 0:
                    df = pd.DataFrame(data, columns=[
                        "Open_time", "Open", "High", "Low", "Close", "Volume",
                        "Close_time", "Quote_av", "Trades", "Tb_base_av", "Tb_quote_av", "Ignore"
                    ])
                    df["Time"] = pd.to_datetime(df["Open_time"], unit="ms")
                    df.set_index("Time", inplace=True)
                    for col in ["Open", "High", "Low", "Close", "Volume"]:
                        df[col] = df[col].astype(float)
                    return df[["Open", "High", "Low", "Close", "Volume"]], "Binance Live ✅"
        except Exception:
            continue
    return pd.DataFrame(), ""

@st.cache_data(ttl=60)
def get_yf_data(sym, interval):
    period = "5d" if interval == "15m" else "1mo"
    try:
        df = yf.download(sym, period=period, interval=interval, progress=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        return df, "Live Market Feed ✅"
    except Exception:
        return pd.DataFrame(), ""

# Fetch Data with Automatic Fallback
feed_status = ""
if source == "BINANCE":
    df, feed_status = get_binance_data(b_sym, timeframe)
    if df.empty:
        df, feed_status = get_yf_data(yf_sym, timeframe)
        feed_status = "Backup Feed (YF) ✅"
else:
    df, feed_status = get_yf_data(yf_sym, timeframe)

if df.empty or len(df) < 30:
    st.error("सर्वर से डेटा नहीं मिल रहा है। ऊपर दाईं तरफ 3 डॉट्स पर क्लिक करके Rerun दबाएं।")
    st.stop()

st.caption(f"Data Source: **{feed_status}**")

# Indicators Calculation
df["EMA20"] = df["Close"].ewm(span=20, adjust=False).mean()
df["EMA50"] = df["Close"].ewm(span=50, adjust=False).mean()

high_low = df["High"] - df["Low"]
high_close = np.abs(df["High"] - df["Close"].shift())
low_close = np.abs(df["Low"] - df["Close"].shift())
tr = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
df["ATR"] = tr.rolling(14).mean()

resistance = float(df["High"].iloc[-21:-1].max())
support = float(df["Low"].iloc[-21:-1].min())

last = df.iloc[-1]
price = float(last["Close"])
atr = float(last["ATR"])
ema50 = float(last["EMA50"])

# Smart Signal Logic
near_support = abs(price - support) <= (atr * 0.8)
near_resistance = abs(price - resistance) <= (atr * 0.8)

signal = "WAIT (No Clear Level)"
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
    st.warning("⏳ मार्केट अभी बीच रेंज में है। Shera Bot सिर्फ मजबूत Support या Resistance पर ही सिग्नल देगा।")

# Liquidity Heatmap Section
st.subheader("🔥 Shera Liquidity Heatmap (High-Volume Zones)")
recent_df = df.tail(60).copy()
bins = np.linspace(recent_df["Low"].min(), recent_df["High"].max(), 12)
recent_df["Price_Zone"] = pd.cut(recent_df["Close"], bins=bins)
heatmap_data = recent_df.groupby("Price_Zone", observed=False)["Volume"].sum().reset_index()
heatmap_data["Zone_Label"] = heatmap_data["Price_Zone"].apply(lambda x: f"${x.left:,.1f} - ${x.right:,.1f}")
heatmap_data = heatmap_data.iloc[::-1]

max_vol = heatmap_data["Volume"].max() if heatmap_data["Volume"].max() > 0 else 1
for _, row in heatmap_data.iterrows():
    intensity = int((row["Volume"] / max_vol) * 100)
    heat_icon = "🟥 HIGH LIQUIDITY" if intensity >= 70 else ("🟧 MEDIUM" if intensity >= 35 else "🟨 LOW")
    st.write(f"**{row['Zone_Label']}** — {heat_icon} ({intensity}%)")
    st.progress(intensity)

st.divider()

# Price Chart
st.subheader(f"📊 {selected_label} ({timeframe}) Live Chart")
st.line_chart(df[["Close", "EMA20", "EMA50"]].tail(60))

st.divider()

# Ask Shera AI Chat Assistant
st.subheader("💬 Ask Shera AI (शेर से पूछें)")
top_zone = heatmap_data.sort_values(by="Volume", ascending=False).iloc[0]["Zone_Label"]
trend_status = "Bullish (ऊपर की तरफ)" if price > ema50 else "Bearish (नीचे की तरफ)"

user_q = st.text_input("Shera से मार्केट, एंट्री या स्टॉप-लॉस के बारे में पूछें (जैसे: 'क्या अभी buy करूँ?', 'trend कैसा है?', 'SL कहाँ लगाऊँ?'):")
if user_q:
    q = user_q.lower()
    if any(w in q for w in ["buy", "sell", "trade", "करूँ", "ले लूँ", "entry", "एंट्री"]):
        if "BUY" in signal:
            ans = f"🦁 **Shera की राय:** अभी **{selected_label}** मजबूत Support (${support:,.2f}) के पास है और ट्रेंड भी ऊपर का है। **BUY** का मौका बन रहा है—Entry `${price:,.2f}` के आसपास, SL `${sl:,.2f}` और Target `${tp:,.2f}` रख सकते हैं।"
        elif "SELL" in signal:
            ans = f"🦁 **Shera की राय:** अभी कीमत Resistance (${resistance:,.2f}) पर टकरा रही है और ट्रेंड कमजोर है। **SELL** का सेटअप है—Entry `${price:,.2f}`, SL `${sl:,.2f}` और Target `${tp:,.2f}` रखें।"
        else:
            ans = f"🦁 **Shera की सलाह:** अभी जल्दबाज़ी न करें (`WAIT`)। कीमत अभी Support (`${support:,.2f}`) और Resistance (`${resistance:,.2f}`) के बीच में झूल रही है।"
    elif any(w in q for w in ["trend", "ट्रेंड", "किधर", "कहाँ", "direction"]):
        ans = f"🦁 **Shera Trend Report:** {timeframe} चार्ट पर अभी मार्केट **{trend_status}** है क्योंकि लाइव प्राइस (`${price:,.2f}`) 50-EMA (`${ema50:,.2f}`) के {'ऊपर' if price > ema50 else 'नीचे'} चल रहा है।"
    elif any(w in q for w in ["sl", "stop", "लॉस", "target", "टारगेट", "level", "लेवल"]):
        ans = f"🦁 **Shera Levels:** अभी मुख्य Support **`${support:,.2f}`** पर है और Resistance **`${resistance:,.2f}`** पर है। सुरक्षित स्टॉप-लॉस कम से कम **`${atr * atr_mult:,.2f}`** की दूरी पर रखें।"
    elif any(w in q for w in ["heat", "liquidity", "लिक्विडिटी", "volume", "वॉल्यूम"]):
        ans = f"🦁 **Shera Heatmap:** सबसे ज़्यादा वॉल्यूम और लिक्विडिटी **`{top_zone}`** ज़ोन में जमा है।"
    else:
        ans = f"🦁 **Shera Summary ({selected_label}):** Live Price: **`${price:,.2f}`** | Trend: **{trend_status}** | Signal: **{signal}** | Hot Liquidity Zone: **`{top_zone}`**।"
    st.info(ans)

# Build Telegram Card
card = (
    f"🦁 *SHERA AI TRADE CARD*\n"
    f"• *Asset:* {selected_label} ({timeframe})\n"
    f"• *Signal:* {signal}\n"
    f"• *Price:* ${price:,.2f}\n"
    f"• *Hot Liquidity Zone:* {top_zone}\n"
    f"• *Support:* ${support:,.2f} | *Resistance:* ${resistance:,.2f}\n"
    f"• *ATR SL:* ${sl:,.2f} | *TP:* ${tp:,.2f}\n"
    f"• *Time:* {datetime.now().strftime('%H:%M:%S')}"
)

if auto_tg and ("BUY" in signal or "SELL" in signal):
    alert_key = f"{b_sym}_{timeframe}_{signal}_{round(price, 1)}"
    if st.session_state.get("last_alert") != alert_key:
        if send_telegram(card):
            st.session_state["last_alert"] = alert_key
            st.toast("Telegram पर ऑटो-सिग्नल भेज दिया गया!", icon="📲")

if st.button("📲 Send Signal & Heatmap Card to Telegram"):
    if send_telegram(card):
        st.toast("Telegram पर सिग्नल और हीटमैप भेज दिया गया!", icon="✅")
    else:
    
