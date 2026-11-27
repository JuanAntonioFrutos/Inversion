import os
import json
import requests
import yfinance as yf
import pandas as pd
import numpy as np

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip().strip('"').strip("'")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip().strip('"').strip("'")
ES_PRUEBA_MANUAL = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"

def enviar_telegram(mensaje):
    if not TOKEN or not CHAT_ID:
        print("❌ ERROR: Faltan TELEGRAM_TOKEN o TELEGRAM_CHAT_ID en GitHub Secrets.")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje}, timeout=10)
    print(f"📲 Respuesta Telegram: {resp.status_code} - {resp.text}")

def analizar():
    if not os.path.exists("cartera_guardada.json"):
        print("❌ No se encontró cartera_guardada.json")
        return

    with open("cartera_guardada.json", "r", encoding="utf-8") as f:
        datos = json.load(f)

    # Extraer diccionario o lista de activos desde TICKERS_PERSONALIZADOS
    if isinstance(datos, dict) and "TICKERS_PERSONALIZADOS" in datos:
        raw = datos["TICKERS_PERSONALIZADOS"]
    elif isinstance(datos, dict):
        raw = datos.get("activos") or datos.get("cartera") or datos
    else:
        raw = datos

    # Normalizar a pares (nombre, ticker)
    pares = []
    if isinstance(raw, dict):
        for k, v in raw.items():
            # Soporta tanto {"Nombre": "TICKER.DE"} como {"TICKER.DE": "Nombre"}
            if "." in str(k) or str(k).isupper() and len(str(k)) <= 10:
                pares.append((str(v), str(k)))
            else:
                pares.append((str(k), str(v)))
    elif isinstance(raw, list):
        for item in raw:
            if isinstance(item, dict):
                t = item.get("ticker") or item.get("simbolo") or item.get("symbol")
                n = item.get("nombre") or item.get("name") or t
                if t:
                    pares.append((n, t))
            else:
                pares.append((str(item), str(item)))

    print(f"📋 Activos detectados: {pares}")
    alertas_enviadas = 0

    for nombre, ticker in pares:
        print(f"🔍 Analizando {nombre} ({ticker})...")
        df = yf.download(ticker, period="3mo", interval="1d", progress=False)
        if df.empty or len(df) < 25:
            print(f"⚠️ Sin datos suficientes para {ticker}")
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
        enviar_telegram(f"✅ Prueba manual correcta: se han analizado {len(pares)} activos de tu cartera y no hay señales activas.")

if __name__ == "__main__":
    analizar()
