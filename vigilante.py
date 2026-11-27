import os
import json
import requests
import yfinance as yf
import pandas as pd
import numpy as np

TOKEN = os.environ.get("TELEGRAM_TOKEN", "")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")
ES_PRUEBA_MANUAL = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"

def enviar_telegram(mensaje):
    if not TOKEN or not CHAT_ID:
        print("Faltan credenciales de Telegram.")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje}, timeout=10)
    print(f"Respuesta Telegram: {resp.status_code}")

def analizar():
    if not os.path.exists("cartera_guardada.json"):
        print("No se encontró cartera_guardada.json")
        if ES_PRUEBA_MANUAL:
            enviar_telegram("⚠️ Prueba GitHub Actions: No se encontró el archivo cartera_guardada.json.")
        return

    with open("cartera_guardada.json", "r", encoding="utf-8") as f:
        datos = json.load(f)

    activos = datos.get("activos", datos) if isinstance(datos, dict) else datos
    alertas_enviadas = 0

    for item in activos:
        ticker = item.get("ticker") if isinstance(item, dict) else item
        nombre = item.get("nombre", ticker) if isinstance(item, dict) else ticker
        if not ticker:
            continue

        df = yf.download(ticker, period="3mo", interval="1d", progress=False)
        if df.empty or len(df) < 25:
            continue

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        close = df["Close"]
        vol = df["Volume"]

        sma20 = close.rolling(20).mean()
        std20 = close.rolling(20).std()
        bb_sup = sma20 + 2 * std20
        bb_inf = sma20 - 2 * std20
        vol_med = vol.rolling(20).mean()

        delta = close.diff()
        gain = delta.clip(lower=0).rolling(14).mean()
        loss = (-delta.clip(upper=0)).rolling(14).mean()
        rs = gain / loss.replace(0, np.nan)
        rsi = 100 - (100 / (1 + rs))

        c_hoy = float(close.iloc[-1])
        rsi_hoy = float(rsi.iloc[-1])
        rsi_ayer = float(rsi.iloc[-2])
        v_hoy = float(vol.iloc[-1])
        vm_hoy = float(vol_med.iloc[-1])
        inf_hoy = float(bb_inf.iloc[-1])
        sup_hoy = float(bb_sup.iloc[-1])
        sma_hoy = float(sma20.iloc[-1])

        if rsi_hoy <= 30 and c_hoy <= inf_hoy and v_hoy > vm_hoy:
            enviar_telegram(f"🟢 COMPRA ({nombre} - {ticker})\nPrecio: {c_hoy:.2f} € | RSI: {rsi_hoy:.1f}")
            alertas_enviadas += 1
        elif c_hoy >= sup_hoy and rsi_hoy > 50 and v_hoy > vm_hoy:
            enviar_telegram(f"🔴 VENTA ({nombre} - {ticker})\nPrecio: {c_hoy:.2f} € | RSI: {rsi_hoy:.1f}")
            alertas_enviadas += 1
        elif rsi_ayer <= 50 and rsi_hoy > 50 and c_hoy > sma_hoy:
            enviar_telegram(f"🟡 MOMENTUM RSI 50 ({nombre} - {ticker})\nPrecio: {c_hoy:.2f} € | RSI: {rsi_hoy:.1f}")
            alertas_enviadas += 1

    if ES_PRUEBA_MANUAL and alertas_enviadas == 0:
        enviar_telegram(f"✅ Prueba manual correcta: se han analizado {len(activos)} activos de tu cartera y no hay señales activas en este momento.")

if __name__ == "__main__":
    analizar()
