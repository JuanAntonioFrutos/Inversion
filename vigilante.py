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
        print("ERROR: Faltan credenciales en GitHub Secrets.")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje}, timeout=10)
    print(f"Respuesta Telegram: {resp.status_code} - {resp.text}")

def analizar():
    if not os.path.exists("cartera_guardada.json"):
        print("ERROR: No existe cartera_guardada.json")
        return

    with open("cartera_guardada.json", "r", encoding="utf-8") as f:
        datos = json.load(f)

    # Extraer activos de seleccion_activa y tickers_personalizados
    lista_cruda = []
    if isinstance(datos, dict):
        lista_cruda.extend(datos.get("seleccion_activa", []))
        pers = datos.get("tickers_personalizados", {})
        if isinstance(pers, dict):
            lista_cruda.extend(pers.keys())
        elif isinstance(pers, list):
            lista_cruda.extend(pers)

    # Limpiar pares (nombre, ticker) evitando duplicados
    pares = []
    vistos = set()
    for item in lista_cruda:
        texto = str(item).strip()
        if not texto:
            continue
        # De 'EUNL.DE (iShares Core MSCI World EUR)' extrae ticker='EUNL.DE'
        ticker = texto.split(" ")[0].strip()
        if ticker not in vistos:
            vistos.add(ticker)
            pares.append((texto, ticker))

    print(f"Activos limpios a analizar ({len(pares)}): {[t for _, t in pares]}")
    alertas = 0

    for nombre, ticker in pares:
        try:
            print(f"Analizando {nombre}...")
            df = yf.download(ticker, period="3mo", interval="1d", progress=False)
            if df.empty or len(df) < 25:
                print(f"Sin datos suficientes: {ticker}")
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            close = df["Close"].squeeze()
            vol = df["Volume"].squeeze()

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
                enviar_telegram(f"🟢 COMPRA: {nombre}\nPrecio: {c_hoy:.2f} € | RSI: {rsi_hoy:.1f}")
                alertas += 1
            elif c_hoy >= sup_hoy and rsi_hoy > 50 and v_hoy > vm_hoy:
                enviar_telegram(f"🔴 VENTA: {nombre}\nPrecio: {c_hoy:.2f} € | RSI: {rsi_hoy:.1f}")
                alertas += 1
            elif rsi_ayer <= 50 and rsi_hoy > 50 and c_hoy > sma_hoy:
                enviar_telegram(f"🟡 MOMENTUM RSI 50: {nombre}\nPrecio: {c_hoy:.2f} € | RSI: {rsi_hoy:.1f}")
                alertas += 1
        except Exception as e:
            print(f"Error analizando {ticker}: {e}")

    if ES_PRUEBA_MANUAL and alertas == 0:
        enviar_telegram(f"✅ Prueba manual OK: analizados {len(pares)} activos ({', '.join([t for _, t in pares])}) sin señales activas.")

if __name__ == "__main__":
    analizar()
