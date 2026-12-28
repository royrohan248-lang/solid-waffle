import streamlit as st
import yfinance as yf
import requests
import pandas as pd

st.set_page_config(page_title="Shera Pro Scanner", page_icon="🦁")
st.title("🦁 Shera Pro: Binance + US Market + Heatmap")

# 1. Market Chunein
market_type = st.radio("Market Chunein:", ["Binance Crypto", "US Market & Gold"])

if market_type == "Binance Crypto":
    symbol = st.selectbox("Coin Chunein:", ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"])
else:
    symbol = st.selectbox("Asset Chunein:", ["^IXIC", "^GSPC", "NVDA", "AAPL", "GC=F"])

# 2. Scan Button
if st.button("🔍 Live Scan & Heatmap Dekhein"):
    with st.spinner(f"{symbol} ka live data aur liquidity heatmap nikal raha hai..."):
        try:
            if market_type == "Binance Crypto":
                # Direct Binance API (No API Key Needed)
                api_url = "https://binance.com" + symbol + "&interval=15m&limit=50"
                res = requests.get(api_url).json()
                df = pd.DataFrame(res, columns=[
                    'time', 'Open', 'High', 'Low', 'Close', 'Volume',
                    'ct', 'qav', 'trades', 'tbbav', 'tbqav', 'ig'
                ])
                for col in ['Open', 'High', 'Low', 'Close', 'Volume']:
                    df[col] = df[col].astype(float)
            else:
                # US Market & Gold (Yahoo Finance)
                df = yf.Ticker(symbol).history(period="5d", interval="15m")

            # Calculations
            price = round(df['Close'].iloc[-1], 2)
            resistance = round(df['High'].tail(20).max(), 2)
            support = round(df['Low'].tail(20).min(), 2)
            atr = round((df['High'] - df['Low']).tail(14).mean(), 2)
            
            # Heatmap Magnet (Sabse zyada volume wala price zone)
            top_vol = df.nlargest(3, 'Volume')
            heatmap_magnet = round(top_vol['Close'].mean(), 2)

            # Signal Logic
            if price <= support + (atr * 0.6):
                signal = "🟢 BUY (Near Support + Liquidity Bounce)"
                sl = round(support - (atr * 1.5), 2)
                target = max(round(price + (atr * 3.0), 2), heatmap_magnet)
            elif price >= resistance - (atr * 0.6):
                signal = "🔴 SELL (Near Resistance + Liquidity Sweep)"
                sl = round(resistance + (atr * 1.5), 2)
                target = min(round(price - (atr * 3.0), 2), heatmap_magnet)
            else:
                signal = "🟡 WAIT (Price Beech Mein Range Kar Raha Hai)"
                sl = "N/A"
                target = heatmap_magnet

            # Screen par Result Dikhayein
            st.subheader(f"📊 Result: {symbol}")
            st.info(f"**Signal:** {signal}")
            
            c1, c2, c3 = st.columns(3)
            c1.metric("Current Price", f"${price}")
            c2.metric("🔥 Heatmap Magnet", f"${heatmap_magnet}")
            c3.metric("ATR (Sweep Filter)", f"${atr}")

            c4, c5, c6 = st.columns(3)
            c4.metric("Support", f"${support}")
            c5.metric("Resistance", f"${resistance}")
            c6.metric("Wide Stop Loss", f"${sl}" if sl != "N/A" else "WAIT")

            st.line_chart(df['Close'])

        except Exception as e:
            st.error(f"Error aaya: {e}")
            
