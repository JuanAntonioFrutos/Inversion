import os
import json
import html
import base64
import requests
import yfinance as yf
import pandas as pd
import numpy as np
from datetime import datetime

try:
    import streamlit as st
    _SECRETS = dict(st.secrets)
except Exception:
    _SECRETS = {}

def _leer_secreto(clave: str) -> str:
    val = os.environ.get(clave) or _SECRETS.get(clave, "")
    return str(val).strip().strip('"').strip("'")

TOKEN = _leer_secreto("TELEGRAM_TOKEN")
CHAT_ID = _leer_secreto("TELEGRAM_CHAT_ID")
GITHUB_TOKEN = _leer_secreto("GITHUB_TOKEN")

DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_CARTERA = os.path.join(DIRECTORIO_BASE, "cartera_guardada.json")
ARCHIVO_MEMORIA = os.path.join(DIRECTORIO_BASE, "alertas_enviadas.json")
ARCHIVO_HISTORIAL = os.path.join(DIRECTORIO_BASE, "historial_alertas.json")

PARAMS_DEFECTO = {
    "rsi_compra": 32,
    "rsi_venta": 68,
    "rsi_momentum": 50,
    "vol_extra_pct": 15,
    "ema_periodo": 50,
    "margen_ema_pct": 0.5,
    "ratio_objetivo": 2.2,
    "exigir_ema50": True,
    "incluir_momentum": True,
    "incluir_compra": True,
    "solo_primera_alerta": True,
    "usar_sl_tp": True,
    "capital_compra": 1000.0,
    "stop_loss_pct": 2.5,
    "take_profit_pct": 5.5,
    "intervalo": "1d",
}

TEMPORALIDADES = [
    ("15 MIN", "15m", "15d", 3),
    ("1 HORA", "1h", "2mo", 2),
    ("1 DÍA", "1d", "6mo", 1),
]

ICONOS_ACTIVOS = {
    "EUNL.DE": "🌍", "SXR8.DE": "🇺🇸", "SXRV.DE": "💻", "IS3N.DE": "🌏",
    "VWCE.DE": "🌐", "EXSA.DE": "🇪🇺", "APC.DE": "🍏", "MSF.DE": "🪟",
    "NVD.DE": "🤖", "TL0.DE": "⚡", "AMZ.DE": "📦", "ABEA.DE": "🔎",
    "FB2A.DE": "♾️", "NFC.DE": "🎬", "AMD.DE": "🔺", "CCC3.DE": "🥤",
    "SAP.DE": "🏢", "SIE.DE": "⚙️", "ALV.DE": "🛡️", "DTE.DE": "📡",
    "ASML.AS": "🔬", "MC.PA": "👜", "SAN.MC": "🏦", "BBVA.MC": "🏦",
    "ITX.MC": "👕", "IBE.MC": "💡", "BTC-EUR": "₿", "ETH-EUR": "Ξ",
    "SOL-EUR": "◎", "XRP-EUR": "💧", "ADA-EUR": "🔵", "DOT-EUR": "🟣",
}


def sincronizar_archivo_github(ruta_archivo: str, mensaje_commit: str):
    if not GITHUB_TOKEN or not os.path.exists(ruta_archivo):
        return
    nombre_archivo = os.path.basename(ruta_archivo)
    url = f"https://api.github.com/repos/JuanAntonioFrutos/Inversion/contents/{nombre_archivo}"
    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json"
    }
    try:
        resp_get = requests.get(url, headers=headers, timeout=10)
        sha = resp_get.json().get("sha") if resp_get.status_code == 200 else None
        with open(ruta_archivo, "rb") as f:
            contenido_b64 = base64.b64encode(f.read()).decode("utf-8")
        payload = {"message": mensaje_commit, "content": contenido_b64, "branch": "main"}
        if sha:
            payload["sha"] = sha
        requests.put(url, headers=headers, json=payload, timeout=10)
    except Exception as e:
        print(f"Error sincronizando {nombre_archivo} con GitHub: {e}")


def obtener_icono_activo(ticker: str) -> str:
    if ticker in ICONOS_ACTIVOS:
        return ICONOS_ACTIVOS[ticker]
    if "-EUR" in ticker or "-USD" in ticker:
        return "🪙"
    if ticker.endswith(".MC"):
        return "🇪🇸"
    if ticker.endswith(".DE") or ticker.endswith(".F"):
        return "🇩🇪"
    if ticker.endswith(".AS"):
        return "🇳🇱"
    if ticker.endswith(".PA"):
        return "🇫🇷"
    return "📌"


def cargar_memoria():
    if os.path.exists(ARCHIVO_MEMORIA):
        try:
            with open(ARCHIVO_MEMORIA, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []
    return []


def guardar_memoria(lista):
    with open(ARCHIVO_MEMORIA, "w", encoding="utf-8") as f:
        json.dump(lista[-500:], f, indent=2)
    sincronizar_archivo_github(ARCHIVO_MEMORIA, "Actualizar memoria de alertas desde Streamlit")


def registrar_alerta_web(registro: dict):
    historial = []
    if os.path.exists(ARCHIVO_HISTORIAL):
        try:
            with open(ARCHIVO_HISTORIAL, "r", encoding="utf-8") as f:
                historial = json.load(f)
        except Exception:
            historial = []

    historial.insert(0, registro)
    historial = historial[:50]

    with open(ARCHIVO_HISTORIAL, "w", encoding="utf-8") as f:
        json.dump(historial, f, indent=2, ensure_ascii=False)
    sincronizar_archivo_github(ARCHIVO_HISTORIAL, "Actualizar historial de alertas desde Streamlit")


def enviar_telegram(mensaje: str) -> bool:
    if not TOKEN or not CHAT_ID:
        print("ERROR: Faltan credenciales TELEGRAM_TOKEN o TELEGRAM_CHAT_ID.")
        return False
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    lista_chats = [cid.strip() for cid in str(CHAT_ID).split(",") if cid.strip()]
    alguno_ok = False
    for cid in lista_chats:
        payload = {"chat_id": cid, "text": mensaje, "parse_mode": "HTML"}
        try:
            resp = requests.post(url, json=payload, timeout=10)
            if resp.status_code == 200:
                alguno_ok = True
        except Exception as e:
            print(f"Error enviando a Telegram ({cid}): {e}")
    return alguno_ok


def calcular_niveles_operativos(df: pd.DataFrame, idx: int, tipo: str, precio: float, ratio_obj: float, params: dict = None) -> dict:
    inicio = max(0, idx + len(df) - 19) if idx < 0 else max(0, idx - 19)
    fin = (idx + len(df) + 1) if idx < 0 else (idx + 1)
    ventana = df.iloc[inicio:fin]

    soporte = float(ventana["Low"].min())
    techo = float(ventana["High"].max())

    params = params or PARAMS_DEFECTO
    sl_pct = float(params.get("stop_loss_pct", 2.5))
    tp_pct = float(params.get("take_profit_pct", 5.5))

    if tipo in ("COMPRA", "MOMENTUM"):
        stop_loss = precio * (1.0 - sl_pct / 100.0)
        objetivo = precio * (1.0 + tp_pct / 100.0)
        riesgo = max(precio - stop_loss, precio * 0.001)
        beneficio = objetivo - precio
        pct_sl = -sl_pct
        pct_tp = tp_pct
    else:
        stop_loss = precio * (1.0 + sl_pct / 100.0)
        objetivo = precio * (1.0 - tp_pct / 100.0)
        riesgo = max(stop_loss - precio, precio * 0.001)
        beneficio = precio - objetivo
        pct_sl = sl_pct
        pct_tp = -tp_pct

    ratio = beneficio / riesgo if riesgo > 0 else 0.0
    return {
        "soporte": soporte, "techo": techo,
        "stop_loss": stop_loss, "objetivo": objetivo,
        "pct_sl": pct_sl, "pct_tp": pct_tp, "ratio": ratio
    }


def evaluar_vela(df: pd.DataFrame, idx: int, params: dict):
    close = df["Close"].squeeze()
    vol = df["Volume"].squeeze()

    ema_per = int(params["ema_periodo"])
    rsi_c = float(params["rsi_compra"])
    rsi_v = float(params["rsi_venta"])
    rsi_m = float(params["rsi_momentum"])
    mult_vol = 1.0 + (float(params["vol_extra_pct"]) / 100.0)
    margen_ema = 1.0 - (float(params["margen_ema_pct"]) / 100.0)
    exigir_ema = bool(params["exigir_ema50"])
    ver_mom = bool(params["incluir_momentum"])

    sma20 = close.rolling(20).mean()
    ema_t = close.ewm(span=ema_per, adjust=False).mean()
    std20 = close.rolling(20).std()
    bb_sup = sma20 + 2 * std20
    bb_inf = sma20 - 2 * std20
    vol_med = vol.rolling(20).mean()

    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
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
    et = float(ema_t.iloc[idx])
    hora = str(df.index[idx])[:16]

    if pd.isna(r) or pd.isna(inf) or pd.isna(vm) or pd.isna(et):
        return None

    volumen_fuerte = v > (vm * mult_vol)
    tendencia_alcista = (c >= et * margen_ema) if exigir_ema else True

    o = float(df["Open"].iloc[idx])
    vela_verde = c >= o
    rsi_subiendo = r > r_prev

    ver_compra = bool(params.get("incluir_compra", True))
    if ver_compra and r <= rsi_c and c <= inf and volumen_fuerte and tendencia_alcista and rsi_subiendo and vela_verde:
        motivo = f"Sobreventa BB Inf ({inf:.2f} €) + RSI {r:.1f} + EMA{ema_per} ({et:.2f} €) + Vol {params['vol_extra_pct']:+d}%"
        return "COMPRA", c, r, hora, motivo

    if ver_mom:
        cruce_rsi = (r_prev < rsi_m <= r)
        cond_extra = (c > sma and c > et and volumen_fuerte) if exigir_ema else (c > sma and volumen_fuerte)
        if cruce_rsi and cond_extra:
            motivo = f"Ruptura RSI {rsi_m:.0f} ({r_prev:.1f}→{r:.1f}) > SMA20 & EMA{ema_per} ({et:.2f} €) + Vol"
            return "MOMENTUM", c, r, hora, motivo

    if c >= sup and r >= rsi_v and volumen_fuerte:
        motivo = f"Sobrecompra Techo BB Sup ({sup:.2f} €) + RSI {r:.1f} + Vol {params['vol_extra_pct']:+d}%"
        return "VENTA", c, r, hora, motivo

    return None


def formatear_mensaje_telegram(nombre: str, ticker: str, etiqueta: str, tipo: str, precio: float, hora_vela: str, motivo: str, niveles: dict) -> str:
    icono = obtener_icono_activo(ticker)
    nombre_seguro = html.escape(nombre.upper())
    ticker_seguro = html.escape(ticker)
    motivo_seguro = html.escape(motivo)

    if tipo == "COMPRA":
        cabecera = f"🟢🟢🟢 <b>COMPRA [{etiqueta}]</b> 🟢🟢🟢"
    elif tipo == "VENTA":
        cabecera = f"🔴🔴🔴 <b>VENTA / CIERRE [{etiqueta}]</b> 🔴🔴🔴"
    else:
        cabecera = f"🟡🟡🟡 <b>MOMENTUM [{etiqueta}]</b> 🟡🟡🟡"

    accion_tr = "COMPRAR" if tipo in ("COMPRA", "MOMENTUM") else "VENDER"
    marca_ratio = "✅" if niveles["ratio"] >= 1.8 else "⚠️"

    return (
        f"{cabecera}\n"
        f"{icono} <b>{nombre_seguro}</b>\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 <b>Precio:</b>    <code>{precio:,.2f} €</code>\n"
        f"🛡️ <b>Stop Loss:</b> <code>{niveles['stop_loss']:,.2f} €</code> ({niveles['pct_sl']:+.2f}%)\n"
        f"🧱 <b>Suelo / Techo:</b> <code>{niveles['soporte']:,.2f} €</code> / <code>{niveles['techo']:,.2f} €</code>\n"
        f"🎯 <b>Objetivo:</b>  <code>{niveles['objetivo']:,.2f} €</code> ({niveles['pct_tp']:+.2f}%)\n"
        f"⚖️ <b>Ratio R/B:</b> <code>1 : {niveles['ratio']:.1f}</code> {marca_ratio}\n"
        f"━━━━━━━━━━━━━━━━━━━━\n"
        f"📊 <i>{motivo_seguro}</i>\n"
        f"⏱️ <i>Operar y cerrar en temporalidad: <b>{etiqueta}</b></i>\n"
        f"🕒 Vela: <code>{hora_vela}</code>\n"
        f"<blockquote expandable>"
        f"⚡ <b>Datos para Orden Límite en Trade Republic:</b>\n"
        f"• <b>Operación:</b> {accion_tr} <code>{ticker_seguro}</code>\n"
        f"• <b>Precio Límite:</b> <code>{precio:,.2f} €</code>\n"
        f"• <b>Stop Loss:</b> <code>{niveles['stop_loss']:,.2f} €</code>\n"
        f"• <b>Objetivo (Take Profit):</b> <code>{niveles['objetivo']:,.2f} €</code>"
        f"</blockquote>"
    )


def analizar():
    if not os.path.exists(ARCHIVO_CARTERA):
        print("ERROR: No existe cartera_guardada.json")
        return 0

    with open(ARCHIVO_CARTERA, "r", encoding="utf-8") as f:
        datos = json.load(f)

    params = dict(PARAMS_DEFECTO)
    
    lista_cruda = []
    if isinstance(datos, dict):
        params.update(datos.get("parametros_estrategia", {}))
        lista_cruda.extend(datos.get("seleccion_activa", []))
       # pers = datos.get("tickers_personalizados", {})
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
    nuevas_alertas = 0
    min_velas = max(55, int(params["ema_periodo"]) + 5)

    intervalo_cfg = str(params.get("intervalo", "1d"))
    temporalidades_activas = [t for t in TEMPORALIDADES if t[1] == intervalo_cfg]
    if not temporalidades_activas:
        temporalidades_activas = [("1 DÍA", "1d", "6mo", 1)]
    
    
    for nombre, ticker in pares:
        for etiqueta, intervalo, periodo, velas_atras in temporalidades_activas:
            try:
                df = yf.download(ticker, period=periodo, interval=intervalo, progress=False)
                if df.empty or len(df) < min_velas:
                    continue

                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = df.columns.get_level_values(0)

                for offset in range(-velas_atras, 0):
                    senal = evaluar_vela(df, offset, params)
                    if senal:
                        tipo, precio, rsi_val, hora_vela, motivo = senal
                        clave_unica = f"{ticker}|{intervalo}|{tipo}|{hora_vela}"
                        if clave_unica not in set_memoria:
                            niveles = calcular_niveles_operativos(df, offset, tipo, precio, float(params["ratio_objetivo"]), params)
                            mensaje = formatear_mensaje_telegram(
                                nombre, ticker, etiqueta, tipo, precio, hora_vela, motivo, niveles
                            )
                            enviar_telegram(mensaje)

                            registrar_alerta_web({
                                "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
                                "hora_vela": hora_vela,
                                "icono": obtener_icono_activo(ticker),
                                "ticker": ticker,
                                "nombre": nombre,
                                "intervalo": etiqueta,
                                "tipo": tipo,
                                "precio": round(precio, 2),
                                "stop_loss": round(niveles["stop_loss"], 2),
                                "soporte": round(niveles["soporte"], 2),
                                "techo": round(niveles["techo"], 2),
                                "objetivo": round(niveles["objetivo"], 2),
                                "pct_sl": round(niveles["pct_sl"], 2),
                                "pct_tp": round(niveles["pct_tp"], 2),
                                "ratio": round(niveles["ratio"], 1),
                                "motivo": motivo
                            })

                            set_memoria.add(clave_unica)
                            memoria.append(clave_unica)
                            nuevas_alertas += 1
            except Exception as e:
                print(f"Error en {ticker} ({intervalo}): {e}")

    if nuevas_alertas > 0:
        guardar_memoria(memoria)

    return nuevas_alertas


if __name__ == "__main__":
    analizar()
