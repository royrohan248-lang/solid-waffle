import streamlit as st
import yfinance as yf
import pandas as pd

st.set_page_config(page_title="Shera Pro Scanner", page_icon="🦁")
st.title("🦁 Shera Pro: US100, US30, Gold & Crypto")

# 1. Saare Assets Ek Hi Dropdown Mein (Clear Naam Ke Saath)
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

# 2. Scan Button
if st.button("🔍 Live Scan & Order Levels Dekhein"):
    with st.spinner(f"{selected_name} ka live data aur order zone nikal raha hai..."):
        try:
            df = yf.Ticker(symbol).history(period="5d", interval="15m")
            
            if df.empty:
                st.warning("Market abhi band hai ya data load nahi hua. Thodi der baad try karein.")
            else:
                price = round(df['Close'].iloc[-1], 2)
                resistance = round(df['High'].tail(20).max(), 2)
                support = round(df['Low'].tail(20).min(), 2)
                atr = round((df['High'] - df['Low']).tail(14).mean(), 2)
                
                # Heatmap Magnet (Jahan sabse zyada volume/orders jama hain)
                top_vol = df.nlargest(3, 'Volume')
                heatmap_magnet = round(top_vol['Close'].mean(), 2)

                # Pending Buy & Sell Order Levels (Sweep Protection ke saath)
                buy_entry = round(support + (atr * 0.2), 2)
                buy_sl = round(support - (atr * 1.5), 2)
                buy_tp = max(round(buy_entry + (atr * 3.0), 2), heatmap_magnet)

                sell_entry = round(resistance - (atr * 0.2), 2)
                sell_sl = round(resistance + (atr * 1.5), 2)
                sell_tp = min(round(sell_entry - (atr * 3.0), 2), heatmap_magnet)

                # Live Status
                if price <= support + (atr * 0.6):
                    signal = "🟢 ACTIVE BUY ZONE (Support Bounce)"
                elif price >= resistance - (atr * 0.6):
                    signal = "🔴 ACTIVE SELL ZONE (Resistance Sweep)"
                else:
                    signal = "🟡 WAIT (Niche diye gaye Buy/Sell Order Levels ka intezar karein)"

                # Screen par Result Dikhayein
                st.subheader(f"📊 {selected_name}")
                st.info(f"**Status:** {signal}")
                
                c1, c2, c3 = st.columns(3)
                c1.metric("Live Price", f"${price}")
                c2.metric("🔥 Heatmap Magnet", f"${heatmap_magnet}")
                c3.metric("ATR (Volatility)", f"${atr}")

                st.markdown("---")
                st.subheader("🎯 Pending Order Zones (No Sweep Setup)")
                
                col_buy, col_sell = st.columns(2)
                with col_buy:
                    st.success(f"**🟢 BUY LIMIT ORDER**\n\n"
                               f"* **Entry:** ${buy_entry}\n"
                               f"* **Wide SL:** ${buy_sl}\n"
                               f"* **Target:** ${buy_tp}")
                with col_sell:
                    st.error(f"**🔴 SELL LIMIT ORDER**\n\n"
                             f"* **Entry:** ${sell_entry}\n"
                             f"* **Wide SL:** ${sell_sl}\n"
                             f"* **Target:** ${sell_tp}")

                st.line_chart(df['Close'])

        except Exception as e:
            st.error(f"Error aaya: {e}")
            
