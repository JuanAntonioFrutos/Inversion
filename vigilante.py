import os
import json
import requests
import yfinance as yf
import pandas as pd
import numpy as np

TOKEN = os.environ.get("TELEGRAM_TOKEN", "").strip().strip('"').strip("'")
CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "").strip().strip('"').strip("'")
ARCHIVO_MEMORIA = "alertas_enviadas.json"

# Temporalidades y cuántas velas recientes revisar hacia atrás en cada pasada
TEMPORALIDADES = [
    ("5 MIN", "5m", "5d", 6),    # Últimos 30 min (6 velas de 5m)
    ("15 MIN", "15m", "5d", 4),  # Última hora (4 velas de 15m)
    ("1 HORA", "1h", "1mo", 3),  # Últimas 3 horas (3 velas de 1h)
    ("1 DÍA", "1d", "3mo", 1),   # Vela diaria actual
]

def cargar_memoria():
    if os.path.exists(ARCHIVO_MEMORIA):
        try:
            with open(ARCHIVO_MEMORIA, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def guardar_memoria(lista):
    # Conserva las últimas 500 alertas para que el archivo no crezca sin límite
    with open(ARCHIVO_MEMORIA, "w", encoding="utf-8") as f:
        json.dump(lista[-500:], f, indent=2)

def enviar_telegram(mensaje):
    if not TOKEN or not CHAT_ID:
        print("ERROR: Faltan credenciales en GitHub Secrets.")
        return False
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    resp = requests.post(url, json={"chat_id": CHAT_ID, "text": mensaje}, timeout=10)
    print(f"Respuesta Telegram: {resp.status_code}")
    return resp.status_code == 200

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
    hora = str(df.index[idx])[:16]

    if r <= 30 and c <= inf and v > vm:
        return "🟢 COMPRA", c, r, hora
    elif c >= sup and r > 50 and v > vm:
        return "🔴 VENTA", c, r, hora
    elif r_prev <= 50 and r > 50 and c > sma:
        return "🟡 MOMENTUM RSI 50", c, r, hora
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

    memoria = cargar_memoria()
    set_memoria = set(memoria)
    hubo_cambios = False

    for nombre, ticker in pares:
        senales_nuevas = []
        for etiqueta, intervalo, periodo, velas_atras in TEMPORALIDADES:
            try:
                df = yf.download(ticker, period=periodo, interval=intervalo, progress=False)
                if df.empty or len(df) < 25:
                    continue

                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)

                for offset in range(-velas_atras, 0):
                    senal = evaluar_vela(df, offset)
                    if senal:
                        tipo, precio, rsi_val, hora_vela = senal
                        clave_unica = f"{ticker}|{intervalo}|{tipo}|{hora_vela}"
                        if clave_unica not in set_memoria:
                            senales_nuevas.append(
                                f"• [{etiqueta}] {tipo} | Precio: {precio:.2f} € | RSI: {rsi_val:.1f} ({hora_vela})"
                            )
                            set_memoria.add(clave_unica)
                            memoria.append(clave_unica)
                            hubo_cambios = True
            except Exception as e:
                print(f"Error en {ticker} ({intervalo}): {e}")

        if senales_nuevas:
            mensaje = f"📊 ALERTAS EN {nombre}\n" + "\n".join(senales_nuevas)
            enviar_telegram(mensaje)

    if hubo_cambios:
        guardar_memoria(memoria)

if __name__ == "__main__":
    analizar()
