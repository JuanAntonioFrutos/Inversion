import os
import json
import requests
import yfinance as yf
import pandas as pd
import numpy as np

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip().strip('"').strip("'")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip().strip('"').strip("'")
ES_PRUEBA_MANUAL = os.environ.get("GITHUB_EVENT_NAME") == "workflow_dispatch"

# Temporalidad intradía igual que en la web ("15m" o "1h")
INTERVALO = "15m"
PERIODO = "5d"

def enviar_telegram(mensaje):
    if not TOKEN or not CHAT_ID:
        print("ERROR: Faltan credenciales en GitHub Secrets.")
        return
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje}, timeout=10)
    print(f"Respuesta Telegram: {resp.status_code} - {resp.text}")

def evaluar_vela(df, idx):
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

    c = float(close.iloc[idx])
    r = float(rsi.iloc[idx])
    r_prev = float(rsi.iloc[idx - 1])
    v = float(vol.iloc[idx])
    vm = float(vol_med.iloc[idx])
    inf = float(bb_inf.iloc[idx])
    sup = float(bb_sup.iloc[idx])
    sma = float(sma20.iloc[idx])
    hora = str(df.index[idx])

    if r <= 30 and c <= inf and v > vm:
        return f"🟢 COMPRA", c, r, hora
    elif c >= sup and r > 50 and v > vm:
        return f"🔴 VENTA", c, r, hora
    elif r_prev <= 50 and r > 50 and c > sma:
        return f"🟡 MOMENTUM RSI 50", c, r, hora
    return None

def analizar():
    if not os.path.exists("cartera_guardada.json"):
        print("ERROR: No existe cartera_guardada.json")
        return

    with open("cartera_guardada.json", "r", encoding="utf-8") as f:
        datos = json.load(f)

    lista_cruda = []
    if isinstance(datos, dict):
        lista_cruda.extend(datos.get("seleccion_activa", []))
        pers = datos.get("tickers_personalizados", {})
        if isinstance(pers, dict):
            lista_cruda.extend(pers.keys())
        elif isinstance(pers, list):
            lista_cruda.extend(pers)

    pares = []
    vistos = set()
    for item in lista_cruda:
        texto = str(item).strip()
        if not texto:
            continue
        ticker = texto.split(" ")[0].strip()
        if ticker not in vistos:
            vistos.add(ticker)
            pares.append((texto, ticker))

    print(f"Analizando {len(pares)} activos en temporalidad {INTERVALO}...")
    alertas = 0

    for nombre, ticker in pares:
        try:
            df = yf.download(ticker, period=PERIODO, interval=INTERVALO, progress=False)
            if df.empty or len(df) < 25:
                print(f"Sin datos suficientes: {ticker}")
                continue

            if isinstance(df.columns, pd.MultiIndex):
                df.columns = df.columns.get_level_values(0)

            # Revisar tanto la última vela cerrada (-2) como la vela en curso (-1)
            senal = evaluar_vela(df, -1) or evaluar_vela(df, -2)
            if senal:
                tipo, precio, rsi_val, hora_vela = senal
                enviar_telegram(
                    f"{tipo}: {nombre}\n"
                    f"Precio: {precio:.2f} € | RSI: {rsi_val:.1f}\n"
                    f"Vela ({INTERVALO}): {hora_vela}"
                )
                alertas += 1
            else:
                c_actual = float(df["Close"].squeeze().iloc[-1])
                print(f"{ticker}: sin señal (Precio: {c_actual:.2f} €)")
        except Exception as e:
            print(f"Error analizando {ticker}: {e}")

    if ES_PRUEBA_MANUAL and alertas == 0:
        enviar_telegram(
            f"✅ Prueba manual ({INTERVALO}) OK: analizados {len(pares)} activos "
            f"({', '.join([t for _, t in pares])}) sin señales activas."
        )

if __name__ == "__main__":
    analizar()
