import os
import json
import time
import html
import base64
import requests
import numpy as np
import pandas as pd
import yfinance as yf
import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime


# ==================
# ACTUALIZAR GITHUB
# ==================
def subir_a_github(ruta_o_nombre_archivo, mensaje_commit="Actualización automática desde Streamlit"):
    token = st.secrets.get("GITHUB_TOKEN", "").strip()
    if not token:
        st.warning("⚠️ Falta GITHUB_TOKEN en Secrets; guardado solo en local.")
        return False

    nombre_archivo = os.path.basename(ruta_o_nombre_archivo)
    repo = "JuanAntonioFrutos/Inversion"
    url = f"https://api.github.com/repos/{repo}/contents/{nombre_archivo}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    try:
        resp_get = requests.get(url, headers=headers, timeout=10)
        sha = resp_get.json().get("sha") if resp_get.status_code == 200 else None

        with open(ruta_o_nombre_archivo, "rb") as f:
            contenido_b64 = base64.b64encode(f.read()).decode("utf-8")

        datos = {
            "message": mensaje_commit,
            "content": contenido_b64,
            "branch": "main"
        }
        if sha:
            datos["sha"] = sha

        resp_put = requests.put(url, headers=headers, json=datos, timeout=10)
        if resp_put.status_code in (200, 201):
            st.toast(f"☁️ {nombre_archivo} sincronizado con GitHub")
            return True
        else:
            st.error(f"Error al subir a GitHub ({resp_put.status_code}): {resp_put.text}")
            return False
    except Exception as e:
        st.error(f"Error de conexión con GitHub: {e}")
        return False


# ==========================================
# CONFIGURACIÓN DE LA PÁGINA Y MODO MÓVIL
# ==========================================
st.set_page_config(
    page_title="Monitor Trade Republic - Alertas Técnicas",
    page_icon="https://raw.githubusercontent.com/JuanAntonioFrutos/Inversion/main/icono.png",
    layout="wide",
    initial_sidebar_state="auto"
)

# ==========================================
# DISPARADOR REMOTO PARA CRON-JOB.ORG (0 MIN GITHUB)
# ==========================================
if st.query_params.get("ejecutar_bot") == "1":
    import vigilante
    nuevas = vigilante.analizar()
    st.success(f"Bot ejecutado correctamente ({datetime.now().strftime('%H:%M:%S')}). Nuevas alertas: {nuevas}")
    st.stop()
    
URL_ICONO = "https://raw.githubusercontent.com/JuanAntonioFrutos/Inversion/main/icono.png"

st.markdown(
    f"""
    <link rel="apple-touch-icon" sizes="180x180" href="{URL_ICONO}">
    <link rel="icon" type="image/png" sizes="512x512" href="{URL_ICONO}">
    """,
    unsafe_allow_html=True
)

col_titulo, col_movil = st.columns([3.5, 1])
with col_titulo:
    st.title("📈 Monitor Trade Republic (EUR)")
with col_movil:
    st.write("")
    modo_movil = st.toggle("📱 Vista móvil", value=False, help="Optimiza márgenes, gráficos y métricas para pantalla vertical de teléfono.")

if modo_movil:
    st.markdown("""
        <style>
            .block-container {
                padding-top: 0.8rem !important;
                padding-left: 0.5rem !important;
                padding-right: 0.5rem !important;
                padding-bottom: 2rem !important;
            }
            h1 {
                font-size: 1.45rem !important;
            }
            h2, h3 {
                font-size: 1.15rem !important;
            }
            .stButton > button {
                min-height: 2.8rem;
                font-size: 0.95rem;
            }
            [data-testid="stMetricValue"] {
                font-size: 1.25rem !important;
            }
        </style>
    """, unsafe_allow_html=True)

DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_CARTERA = os.path.join(DIRECTORIO_BASE, "cartera_guardada.json")
ARCHIVO_HISTORIAL_TG = os.path.join(DIRECTORIO_BASE, "historial_alertas.json")
ARCHIVO_OPS = os.path.join(DIRECTORIO_BASE, "operaciones_usuarios.json")

# Valores por defecto de la estrategia
PARAMS_ESTRATEGIA_DEFECTO = {
    "rsi_compra": 32,
    "rsi_venta": 68,
    "rsi_momentum": 50,
    "vol_extra_pct": 15,
    "ema_periodo": 50,
    "margen_ema_pct": 0.5,
    "ratio_objetivo": 2.2,
    "exigir_ema50": True,
    "incluir_compra": True,
    "incluir_momentum": True,
    # --- NUEVOS PARÁMETROS ---
    "solo_primera_alerta": True,
    "usar_sl_tp": True,
    "capital_compra": 1000.0,
    "stop_loss_pct": 2.5,
    "take_profit_pct": 5.5,
    "intervalo": "1d",
}

# Catálogo base de activos populares en Trade Republic (EUR)
CATALOGO_TRADE_REPUBLIC = {
    "MSCI World EUR-EUNL.DE (iShares Core MSCI World EUR)": "EUNL.DE",
    "S&P 500 EUR-SXR8.DE (iShares Core S&P 500 EUR)": "SXR8.DE",
    "Nasdaq 100 EUR-SXRV.DE (iShares Nasdaq 100 EUR)": "SXRV.DE",
    "MSCI EM IMI-IS3N.DE (iShares Core MSCI EM IMI)": "IS3N.DE",
    "FTSE All-World EUR-VWCE.DE (Vanguard FTSE All-World EUR)": "VWCE.DE",
    "STOXX Europe 600-EXSA.DE (iShares STOXX Europe 600)": "EXSA.DE",
    "Apple-APC.DE (Apple Inc. - EUR)": "APC.DE",
    "Microsoft-MSF.DE (Microsoft Corp. - EUR)": "MSF.DE",
    "Nvidia-NVD.DE (Nvidia Corp. - EUR)": "NVD.DE",
    "Tesla-TL0.DE (Tesla Inc. - EUR)": "TL0.DE",
    "Amazon.com-AMZ.DE (Amazon.com - EUR)": "AMZ.DE",
    "Google-ABEA.DE (Alphabet / Google - EUR)": "ABEA.DE",
    "Meta-FB2A.DE (Meta Platforms - EUR)": "FB2A.DE",
    "Netflix-NFC.DE (Netflix Inc. - EUR)": "NFC.DE",
    "AMD-AMD.DE (AMD - EUR)": "AMD.DE",
    "Coca-Cola-CCC3.DE (Coca-Cola - EUR)": "CCC3.DE",
    "SAP.DE (SAP SE)": "SAP.DE",
    "Siemens-SIE.DE (Siemens AG)": "SIE.DE",
    "Allianz-ALV.DE (Allianz SE)": "ALV.DE",
    "Telekom-DTE.DE (Deutsche Telekom)": "DTE.DE",
    "ASML.AS (ASML Holding)": "ASML.AS",
    "MC.PA (LVMH)": "MC.PA",
    "Banco Santander-SAN.MC (Banco Santander)": "SAN.MC",
    "BBVA.MC (BBVA)": "BBVA.MC",
    "Inditex-ITX.MC (Inditex)": "ITX.MC",
    "Iberdrola-IBE.MC (Iberdrola)": "IBE.MC",
    "Bitcoin-BTC-EUR (Bitcoin EUR)": "BTC-EUR",
    "Ethereum-ETH-EUR (Ethereum EUR)": "ETH-EUR",
    "Solana-SOL-EUR (Solana EUR)": "SOL-EUR",
    "Ripple-XRP-EUR (Ripple EUR)": "XRP-EUR",
    "Cardano-ADA-EUR (Cardano EUR)": "ADA-EUR",
    "Polkadot-DOT-EUR (Polkadot EUR)": "DOT-EUR",
}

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


def obtener_icono_activo(ticker: str) -> str:
    if ticker in ICONOS_ACTIVOS:
        return ICONOS_ACTIVOS[ticker]
    if "-EUR" in ticker or "-USD" in ticker:
        return "🪙"
    if ticker.endswith(".MC"):
        return "🇪🇸"
    if ticker.endswith(".DE") or ticker.endswith(".F"):
        return "🇩🇪"
    return "📌"


OPCIONES_BLOQUES = [
    "🔔 Alertas Detectadas",
    "📉 Gráfica y Plan Operativo",
    "📊 Resumen Técnico"
]

SELECCION_POR_DEFECTO = [
    "EUNL.DE (iShares Core MSCI World EUR)",
    "APC.DE (Apple Inc. - EUR)",
    "NVD.DE (Nvidia Corp. - EUR)",
    "TL0.DE (Tesla Inc. - EUR)",
    "BTC-EUR (Bitcoin EUR)"
]


def obtener_parametros_actuales() -> dict:
    return {
        "rsi_compra": int(st.session_state.get("param_rsi_compra", PARAMS_ESTRATEGIA_DEFECTO["rsi_compra"])),
        "rsi_venta": int(st.session_state.get("param_rsi_venta", PARAMS_ESTRATEGIA_DEFECTO["rsi_venta"])),
        "rsi_momentum": int(st.session_state.get("param_rsi_momentum", PARAMS_ESTRATEGIA_DEFECTO["rsi_momentum"])),
        "vol_extra_pct": int(st.session_state.get("param_vol_extra_pct", PARAMS_ESTRATEGIA_DEFECTO["vol_extra_pct"])),
        "ema_periodo": int(st.session_state.get("param_ema_periodo", PARAMS_ESTRATEGIA_DEFECTO["ema_periodo"])),
        "margen_ema_pct": float(st.session_state.get("param_margen_ema_pct", PARAMS_ESTRATEGIA_DEFECTO["margen_ema_pct"])),
        "ratio_objetivo": float(st.session_state.get("param_ratio_objetivo", PARAMS_ESTRATEGIA_DEFECTO["ratio_objetivo"])),
        "exigir_ema50": bool(st.session_state.get("param_exigir_ema50", PARAMS_ESTRATEGIA_DEFECTO["exigir_ema50"])),
        "incluir_momentum": bool(st.session_state.get("param_incluir_momentum", PARAMS_ESTRATEGIA_DEFECTO["incluir_momentum"])),
        "incluir_compra": bool(st.session_state.get("param_incluir_compra", PARAMS_ESTRATEGIA_DEFECTO["incluir_compra"])),
        "solo_primera_alerta": bool(st.session_state.get("param_solo_primera", True)),
        "usar_sl_tp": bool(st.session_state.get("param_usar_sl_tp", True)),
        "capital_compra": float(st.session_state.get("param_capital_compra", 1000.0)),
        "stop_loss_pct": float(st.session_state.get("param_sl_pct", 2.5)),
        "take_profit_pct": float(st.session_state.get("param_tp_pct", 5.5)),
        "intervalo": str(st.session_state.get("param_intervalo", PARAMS_ESTRATEGIA_DEFECTO["intervalo"])),
    }


def generar_json_cartera() -> str:
    datos = {
        "tickers_personalizados": st.session_state.tickers_personalizados,
        "seleccion_activa": st.session_state.seleccion_activa,
        "niveles_manuales": st.session_state.niveles_manuales,
        "parametros_estrategia": obtener_parametros_actuales()
    }
    return json.dumps(datos, ensure_ascii=False, indent=2)


def cargar_cartera_desde_disco() -> tuple[dict, list, dict, dict]:
    if os.path.exists(ARCHIVO_CARTERA):
        try:
            with open(ARCHIVO_CARTERA, "r", encoding="utf-8") as f:
                datos = json.load(f)
                personalizados = datos.get("tickers_personalizados", {})
                seleccionados = datos.get("seleccion_activa", SELECCION_POR_DEFECTO)
                niveles = datos.get("niveles_manuales", {})
                params_guardados = {**PARAMS_ESTRATEGIA_DEFECTO, **datos.get("parametros_estrategia", {})}
                return personalizados, seleccionados, niveles, params_guardados
        except Exception:
            pass
    return {}, list(SELECCION_POR_DEFECTO), {}, dict(PARAMS_ESTRATEGIA_DEFECTO)


def guardar_cartera_en_disco():
    try:
        with open(ARCHIVO_CARTERA, "w", encoding="utf-8") as f:
            f.write(generar_json_cartera())
        subir_a_github(ARCHIVO_CARTERA, "Actualizar cartera y parámetros desde Streamlit")
    except Exception as e:
        st.sidebar.error(f"No se pudo guardar la cartera: {e}")


def restablecer_parametros_defecto():
    st.session_state.param_rsi_compra = PARAMS_ESTRATEGIA_DEFECTO["rsi_compra"]
    st.session_state.param_rsi_venta = PARAMS_ESTRATEGIA_DEFECTO["rsi_venta"]
    st.session_state.param_rsi_momentum = PARAMS_ESTRATEGIA_DEFECTO["rsi_momentum"]
    st.session_state.param_vol_extra_pct = PARAMS_ESTRATEGIA_DEFECTO["vol_extra_pct"]
    st.session_state.param_ema_periodo = PARAMS_ESTRATEGIA_DEFECTO["ema_periodo"]
    st.session_state.param_margen_ema_pct = PARAMS_ESTRATEGIA_DEFECTO["margen_ema_pct"]
    st.session_state.param_ratio_objetivo = PARAMS_ESTRATEGIA_DEFECTO["ratio_objetivo"]
    st.session_state.param_exigir_ema50 = PARAMS_ESTRATEGIA_DEFECTO["exigir_ema50"]
    st.session_state.param_incluir_momentum = PARAMS_ESTRATEGIA_DEFECTO["incluir_momentum"]
    # --- NUEVAS 5 LÍNEAS ---
    st.session_state.param_incluir_compra = PARAMS_ESTRATEGIA_DEFECTO["incluir_compra"]
    st.session_state.param_solo_primera = PARAMS_ESTRATEGIA_DEFECTO["solo_primera_alerta"]
    st.session_state.param_usar_sl_tp = PARAMS_ESTRATEGIA_DEFECTO["usar_sl_tp"]
    st.session_state.param_capital_compra = PARAMS_ESTRATEGIA_DEFECTO["capital_compra"]
    st.session_state.param_sl_pct = PARAMS_ESTRATEGIA_DEFECTO["stop_loss_pct"]
    st.session_state.param_tp_pct = PARAMS_ESTRATEGIA_DEFECTO["take_profit_pct"]
    st.session_state.param_intervalo = PARAMS_ESTRATEGIA_DEFECTO["intervalo"]


# ==========================================
# INICIALIZACIÓN SEGURA DEL ESTADO DE SESIÓN
# ==========================================
if "cartera_cargada" not in st.session_state:
    pers_guardados, sel_guardada, niveles_guardados, params_init = cargar_cartera_desde_disco()
    st.session_state.tickers_personalizados = pers_guardados
    st.session_state.seleccion_activa = sel_guardada
    st.session_state.niveles_manuales = niveles_guardados
    st.session_state.param_rsi_compra = int(params_init["rsi_compra"])
    st.session_state.param_rsi_venta = int(params_init["rsi_venta"])
    st.session_state.param_rsi_momentum = int(params_init["rsi_momentum"])
    st.session_state.param_vol_extra_pct = int(params_init["vol_extra_pct"])
    st.session_state.param_ema_periodo = int(params_init["ema_periodo"])
    st.session_state.param_margen_ema_pct = float(params_init["margen_ema_pct"])
    st.session_state.param_ratio_objetivo = float(params_init["ratio_objetivo"])
    st.session_state.param_exigir_ema50 = bool(params_init["exigir_ema50"])
    st.session_state.param_incluir_momentum = bool(params_init["incluir_momentum"])
    # --- NUEVAS 5 LÍNEAS ---
    st.session_state.param_incluir_compra = bool(params_init["incluir_compra"])
    st.session_state.param_solo_primera = bool(params_init["solo_primera_alerta"])
    st.session_state.param_usar_sl_tp = bool(params_init["usar_sl_tp"])
    st.session_state.param_capital_compra = float(params_init["capital_compra"])
    st.session_state.param_sl_pct = float(params_init["stop_loss_pct"])
    st.session_state.param_tp_pct = float(params_init["take_profit_pct"])
    st.session_state.param_intervalo = str(params_init.get("intervalo", "1d"))
    st.session_state.cartera_cargada = True

if "telegram_enviados_ids" not in st.session_state:
    st.session_state.telegram_enviados_ids = set()

if "ticker_seleccionado_grafico" not in st.session_state:
    st.session_state.ticker_seleccionado_grafico = None
def evaluar_perfil_parametros(params: dict) -> tuple[str, str, str]:
    """Compara los parámetros actuales frente a PARAMS_ESTRATEGIA_DEFECTO."""
    score = 0
    # Positivo = más permisivo (más alertas), Negativo = más restrictivo (menos alertas)
    score += (params["rsi_compra"] - PARAMS_ESTRATEGIA_DEFECTO["rsi_compra"]) * 0.4
    score += (PARAMS_ESTRATEGIA_DEFECTO["rsi_venta"] - params["rsi_venta"]) * 0.4
    score += (PARAMS_ESTRATEGIA_DEFECTO["vol_extra_pct"] - params["vol_extra_pct"]) * 0.12
    score += (params["margen_ema_pct"] - PARAMS_ESTRATEGIA_DEFECTO["margen_ema_pct"]) * 1.5
    if not params["exigir_ema50"] and PARAMS_ESTRATEGIA_DEFECTO["exigir_ema50"]:
        score += 3.5
    elif params["exigir_ema50"] and not PARAMS_ESTRATEGIA_DEFECTO["exigir_ema50"]:
        score -= 3.5
    if params["incluir_momentum"] and not PARAMS_ESTRATEGIA_DEFECTO["incluir_momentum"]:
        score += 2.5
    elif not params["incluir_momentum"] and PARAMS_ESTRATEGIA_DEFECTO["incluir_momentum"]:
        score -= 2.5

    if score >= 2.0:
        return "🟢 Más Permisivo", "Generará más alertas que la configuración recomendada (mayor frecuencia, menor filtro).", "#00e676"
    elif score <= -2.0:
        return "🟠 Más Restrictivo", "Generará menos alertas pero más exigentes (mayor filtro de calidad y recorrido).", "#ff9800"
    else:
        return "🔵 Equilibrado (Estándar)", "Sensibilidad similar a la estrategia recomendada por defecto.", "#38bdf8"


def simular_backtest_estrategia(
    datos_dict: dict,
    params: dict,
    capital_op: float = 1000.0,
    comision_total: float = 2.0,
    plazo_min_dias: int = 0
) -> dict:
    """Simula el resultado económico respetando los botones de 1ª alerta, uso de SL/TP y franja mínima de días."""
    ops = []
    solo_primera = bool(params.get("solo_primera_alerta", True))
    usar_sl_tp = bool(params.get("usar_sl_tp", True))
    sl_pct = float(params.get("stop_loss_pct", 2.5))
    tp_pct = float(params.get("take_profit_pct", 5.5))

    for ticker, df in datos_dict.items():
        if len(df) < 30:
            continue
        i = 1
        while i < len(df) - 1:
            alerta = evaluar_vela(ticker, df, i, params)
            if alerta and alerta["tipo"] in ("COMPRA", "MOMENTUM"):
                entrada = float(alerta["niveles"]["precio"])
                if entrada <= 0:
                    i += 1
                    continue

                fecha_entrada = df.index[i]
                sl = entrada * (1.0 - sl_pct / 100.0)
                tp = entrada * (1.0 + tp_pct / 100.0)
                titulos = capital_op / entrada
                salida = float(df["Close"].iloc[-1])
                motivo_cierre = "Abierta (fin periodo)"
                vela_salida = len(df) - 1

                for j in range(i + 1, len(df)):
                    dias_abierta = (df.index[j] - fecha_entrada).days

                    # 1. Red de seguridad: Stop Loss y Take Profit (si el check está activo)
                    if usar_sl_tp:
                        low_j = float(df["Low"].iloc[j])
                        high_j = float(df["High"].iloc[j])
                        if low_j <= sl:
                            salida = sl
                            motivo_cierre = f"Stop Loss (-{sl_pct:.1f}%) 🛡️"
                            vela_salida = j
                            break
                        if high_j >= tp:
                            salida = tp
                            motivo_cierre = f"Objetivo TP (+{tp_pct:.1f}%) 🎯"
                            vela_salida = j
                            break

                    # 2. Salida híbrida: Alerta de VENTA (siempre activa si ya pasó el plazo mínimo)
                    if dias_abierta >= plazo_min_dias:
                        alerta_salida = evaluar_vela(ticker, df, j, params)
                        if alerta_salida and alerta_salida["tipo"] == "VENTA":
                            salida = float(alerta_salida["niveles"]["precio"])
                            motivo_cierre = f"Alerta VENTA 🔴 ({dias_abierta}d)" if plazo_min_dias > 0 else "Alerta VENTA 🔴"
                            vela_salida = j
                            break

                pnl_neto = ((salida - entrada) * titulos) - comision_total
                ops.append({
                    "Activo": ticker,
                    "Señal": alerta["tipo"],
                    "Fecha Entrada": fecha_entrada.strftime("%d/%m %H:%M"),
                    "Entrada (€)": round(entrada, 2),
                    "Salida (€)": round(salida, 2),
                    "Resultado": motivo_cierre,
                    "P&L Neto (€)": round(pnl_neto, 2),
                    "Rentab. (%)": round((pnl_neto / capital_op) * 100, 2)
                })
                # Si "solo_primera" está activo, salta hasta después de cerrar esa operación
                i = (vela_salida + 1) if solo_primera else (i + 1)
            else:
                i += 1

    ops_cerradas = [o for o in ops if o["Resultado"] != "Abierta (fin periodo)"]
    ops_abiertas = [o for o in ops if o["Resultado"] == "Abierta (fin periodo)"]

    total_ops = len(ops_cerradas)
    ganadoras = sum(1 for o in ops_cerradas if o["P&L Neto (€)"] > 0)
    pnl_total = sum(o["P&L Neto (€)"] for o in ops_cerradas)
    pnl_abierto = sum(o["P&L Neto (€)"] for o in ops_abiertas)
    capital_paralizado = len(ops_abiertas) * capital_op

    win_rate = (ganadoras / total_ops * 100) if total_ops > 0 else 0.0
    beneficio_medio = (pnl_total / total_ops) if total_ops > 0 else 0.0

    return {
        "total_ops": total_ops,
        "abiertas": len(ops_abiertas),
        "capital_paralizado": capital_paralizado,
        "ganadoras": ganadoras,
        "win_rate": win_rate,
        "pnl_total": pnl_total,
        "pnl_abierto": pnl_abierto,
        "beneficio_medio": beneficio_medio,
        "detalle": ops
    }
def obtener_catalogo_actual() -> dict:
    return {**CATALOGO_TRADE_REPUBLIC, **st.session_state.tickers_personalizados}


def agregar_activo_a_cartera(etiqueta: str, simbolo: str):
    st.session_state.tickers_personalizados[etiqueta] = simbolo
    if etiqueta not in st.session_state.seleccion_activa:
        st.session_state.seleccion_activa = st.session_state.seleccion_activa + [etiqueta]
    st.session_state.ticker_seleccionado_grafico = simbolo
    guardar_cartera_en_disco()


# ==========================================
# BUSCADOR DE TICKERS (OPENFIGI ISIN + YFINANCE)
# ==========================================
def consultar_api_yahoo(texto: str, limite: int = 20) -> list:
    try:
        busqueda = yf.Search(texto, max_results=limite)
        return busqueda.quotes if hasattr(busqueda, "quotes") else []
    except Exception:
        return []


def resolver_isin_openfigi(isin: str) -> list:
    url = "https://api.openfigi.com/v3/mapping"
    mapa_bolsas = {
        "GY": ".DE",
        "GF": ".F",
        "NA": ".AS",
        "SM": ".MC",
        "FP": ".PA",
        "IM": ".MI",
    }
    payload = [{"idType": "ID_ISIN", "idValue": isin.upper(), "exchCode": bol} for bol in mapa_bolsas]
    try:
        resp = requests.post(url, json=payload, headers={"Content-Type": "application/json"}, timeout=5)
        if resp.status_code != 200:
            return []
        datos = resp.json()
        encontrados = []
        for idx, bol in enumerate(mapa_bolsas.keys()):
            if idx < len(datos) and "data" in datos[idx]:
                for item in datos[idx]["data"]:
                    ticker_base = item.get("ticker")
                    nombre = item.get("name", ticker_base)
                    if ticker_base:
                        simbolo_yahoo = f"{ticker_base}{mapa_bolsas[bol]}"
                        encontrados.append({
                            "symbol": simbolo_yahoo,
                            "shortname": nombre,
                            "exchDisp": f"EUR ({bol})"
                        })
        return encontrados
    except Exception:
        return []


def buscar_tickers_trade_republic(consulta: str, solo_eur_tr: bool) -> dict:
    consulta = consulta.strip()
    if not consulta:
        return {}

    sufijos_tr = (".DE", ".F", ".MU", ".DU", ".BE", ".HM", ".HA", ".SG", ".MC", ".AS", ".PA", "-EUR")
    es_isin = len(consulta) == 12 and consulta[:2].isalpha() and consulta.isalnum()

    quotes = []
    if es_isin:
        quotes.extend(resolver_isin_openfigi(consulta))

    quotes_yf = consultar_api_yahoo(consulta, limite=20)
    vistos = {q.get("symbol") for q in quotes}
    for q in quotes_yf:
        if q.get("symbol") not in vistos:
            quotes.append(q)

    resultados = {}
    for item in quotes:
        simbolo = item.get("symbol", "")
        nombre = item.get("shortname") or item.get("longname") or simbolo
        bolsa = item.get("exchDisp", "")

        if not simbolo:
            continue

        if solo_eur_tr and not simbolo.endswith(sufijos_tr):
            continue

        etiqueta = f"{simbolo} ({nombre} - {bolsa})" if bolsa else f"{simbolo} ({nombre})"
        resultados[etiqueta] = simbolo

    return resultados


# ==========================================
# PANEL LATERAL (BUSCADOR, CARTERA, PARÁMETROS Y CONTROLES)
# ==========================================
with st.sidebar:
    st.header("🔍 Buscador Trade Republic")
    solo_tr = st.checkbox(
        "Filtrar solo mercados europeos / EUR (.DE, .F, .AS, .MC, -EUR)",
        value=True,
        help="Muestra las cotizaciones en euros compatibles con Trade Republic."
    )
    query_busqueda = st.text_input(
        "Buscar por nombre, ticker o ISIN",
        placeholder="Ej: IE00B4L5Y983, Rheinmetall, Solaria..."
    )

    if query_busqueda:
        encontrados = buscar_tickers_trade_republic(query_busqueda, solo_tr)
        if encontrados:
            seleccion_busqueda = st.selectbox("Resultados encontrados:", list(encontrados.keys()))
            if st.button("➕ Añadir a mi cartera", use_container_width=True):
                agregar_activo_a_cartera(seleccion_busqueda, encontrados[seleccion_busqueda])
                st.rerun()
        else:
            st.caption("No se encontraron variantes en EUR. Prueba desmarcando el filtro superior.")

    with st.expander("⌨️ Añadir símbolo Yahoo manual"):
        simbolo_manual = st.text_input("Símbolo exacto (ej: EUNL.DE, IWDA.AS)").strip().upper()
        if st.button("Añadir símbolo", use_container_width=True) and simbolo_manual:
            etq_manual = f"{simbolo_manual} (Manual)"
            agregar_activo_a_cartera(etq_manual, simbolo_manual)
            st.rerun()

    st.divider()
    st.header("⚙️ Cartera y Temporalidad")

    catalogo_completo = obtener_catalogo_actual()
    st.session_state.seleccion_activa = [
        etq for etq in st.session_state.seleccion_activa if etq in catalogo_completo
    ]

    seleccionados_etiquetas = st.multiselect(
        "Activos vigilados (se guarda automáticamente)",
        options=list(catalogo_completo.keys()),
        key="seleccion_activa",
        on_change=guardar_cartera_en_disco
    )

    # --- NUEVA CAJA: BANCO DE ACTIVOS EN ESPERA (no entran en cálculos ni señales) ---
    activos_en_espera = [
        etq for etq in st.session_state.tickers_personalizados.keys()
        if etq not in st.session_state.seleccion_activa
    ]
    # También incluimos los del catálogo base que hayas apartado de la cartera activa
    for etq_cat in CATALOGO_TRADE_REPUBLIC.keys():
        if etq_cat not in st.session_state.seleccion_activa and etq_cat not in activos_en_espera:
            activos_en_espera.append(etq_cat)

    with st.expander(f"⏸️ Activos en espera / Banco ({len(activos_en_espera)})", expanded=False):
        st.caption("Estos activos NO entran en cálculos, backtest ni alertas. Al quitar uno de la cartera superior, aparece aquí automáticamente.")
        if not activos_en_espera:
            st.info("No hay activos en espera.")
        else:
            sel_espera = st.selectbox(
                "Selecciona un activo guardado:",
                options=activos_en_espera,
                key="sel_activo_espera"
            )
            def mover_a_cartera(etiqueta_mover):
                if etiqueta_mover not in st.session_state.seleccion_activa:
                    st.session_state.seleccion_activa = st.session_state.seleccion_activa + [etiqueta_mover]
                    guardar_cartera_en_disco()

            def mover_a_cartera(etiqueta_mover):
                if etiqueta_mover not in st.session_state.seleccion_activa:
                    st.session_state.seleccion_activa = st.session_state.seleccion_activa + [etiqueta_mover]
                    guardar_cartera_en_disco()

            c_esp1, c_esp2 = st.columns(2)
            with c_esp1:
                st.button(
                    "➕ Mover a Cartera",
                    use_container_width=True,
                    on_click=mover_a_cartera,
                    args=(sel_espera,)
                )
            with c_esp2:
                es_personalizado = sel_espera in st.session_state.tickers_personalizados
                if st.button(
                    "🗑️ Borrar def.",
                    use_container_width=True,
                    disabled=not es_personalizado,
                    help="Solo los activos buscados/añadidos por ti se pueden borrar definitivamente del JSON."
                ):
                    st.session_state.tickers_personalizados.pop(sel_espera, None)
                    guardar_cartera_en_disco()
                    st.rerun()


    with st.expander("💾 Exportar / Importar Cartera (.json)"):
        st.download_button(
            label="⬇️ Descargar cartera (.json)",
            data=generar_json_cartera(),
            file_name="cartera_trade_republic.json",
            mime="application/json",
            use_container_width=True
        )
        if st.button("☁️ Guardar y subir cartera a GitHub", use_container_width=True):
            guardar_cartera_en_disco()
        archivo_subido = st.file_uploader(
            "⬆️ Cargar cartera desde archivo (.json)",
            type=["json"],
            key="uploader_cartera_json"
        )
        if archivo_subido is not None:
            if st.button("Aplicar cartera importada", use_container_width=True):
                try:
                    datos_importados = json.load(archivo_subido)
                    pers_imp = datos_importados.get("tickers_personalizados", {})
                    sel_imp = datos_importados.get("seleccion_activa", [])
                    niv_imp = datos_importados.get("niveles_manuales", {})
                    if isinstance(pers_imp, dict) and isinstance(sel_imp, list):
                        st.session_state.tickers_personalizados = pers_imp
                        st.session_state.seleccion_activa = sel_imp
                        st.session_state.niveles_manuales = niv_imp if isinstance(niv_imp, dict) else {}
                        guardar_cartera_en_disco()
                        st.success("Cartera cargada correctamente.")
                        st.rerun()
                    else:
                        st.error("El archivo JSON no tiene un formato de cartera válido.")
                except Exception as e:
                    st.error(f"Error leyendo el JSON: {e}")

    TICKERS = [catalogo_completo[etq] for etq in seleccionados_etiquetas]

    if TICKERS:
        if st.session_state.ticker_seleccionado_grafico not in TICKERS:
            st.session_state.ticker_seleccionado_grafico = TICKERS[0]

        mapa_ticker_a_etiqueta = {catalogo_completo[etq]: etq for etq in seleccionados_etiquetas}
        etiqueta_actual_graf = mapa_ticker_a_etiqueta[st.session_state.ticker_seleccionado_grafico]

        etiqueta_elegida_sidebar = st.selectbox(
            "📈 Activo a mostrar en la gráfica",
            options=seleccionados_etiquetas,
            index=seleccionados_etiquetas.index(etiqueta_actual_graf)
        )
        st.session_state.ticker_seleccionado_grafico = catalogo_completo[etiqueta_elegida_sidebar]

    INTERVALO_VELA = st.selectbox(
        "Temporalidad de vela (recomendado 1d)",
        ["5m", "15m", "1h", "1d"],
        key="param_intervalo",
        help="Al pulsar 'Guardar al Bot', vigilante.py usará esta misma temporalidad."
    )
    ESPERA_SEGUNDOS = st.number_input("Frecuencia de revisión (segundos)", min_value=30, max_value=3600, value=300, step=30)

    st.divider()
    st.subheader("🎛️ Parámetros de Estrategia (Interactivos)")
    st.caption("Ajusta los umbrales en tiempo real o vuelve a la configuración recomendada.")

    confirmar_tendencia_ema50 = st.checkbox(
        "Exigir Tendencia Alcista (Precio ≥ EMA)",
        key="param_exigir_ema50",
        help="Filtra entradas en contra de tendencia."
    )
    incluir_compra_en_lista = st.checkbox(
        "Incluir alertas COMPRAR (Sobreventa BB + RSI)",
        key="param_incluir_compra"
    )
    incluir_momentum_en_lista = st.checkbox(
        "Incluir alertas MOMENTUM (Cruce RSI)",
        key="param_incluir_momentum"
    )

    col_p1, col_p2 = st.columns(2)
    with col_p1:
        rsi_compra_val = st.number_input(
            "RSI Compra (≤)",
            min_value=15,
            max_value=45,
            step=1,
            key="param_rsi_compra",
            help="🔼 Subir: MÁS señales y MÁS riesgo (compra sin sobreventa extrema). 🔽 Bajar: menos señales, más exigente. Por defecto: 32"
        )
        rsi_mom_val = st.number_input(
            "RSI Momentum",
            min_value=40,
            max_value=60,
            step=1,
            key="param_rsi_momentum",
            help="🔼 Subir: menos señales y entrada más tardía. 🔽 Bajar: MÁS señales y MÁS riesgo de falso rebote. Por defecto: 50"
        )
        ema_periodo_val = st.number_input(
            "EMA Tendencia",
            min_value=20,
            max_value=200,
            step=5,
            key="param_ema_periodo",
            help="🔼 Subir (ej. 50): tendencia más sólida, menos señales y menos ruido. 🔽 Bajar: MÁS señales y MÁS riesgo por giros rápidos. Por defecto: 50 periodos"
        )
    with col_p2:
        rsi_venta_val = st.number_input(
            "RSI Venta (≥)",
            min_value=55,
            max_value=85,
            step=1,
            key="param_rsi_venta",
            help="🔼 Subir: menos señales de venta, deja correr ganancias pero MÁS riesgo de que se gire. 🔽 Bajar: vende antes (menos riesgo, corta beneficios pronto). Por defecto: 68"
        )
        vol_extra_val = st.number_input(
            "Volumen vs Media (%)",
            min_value=-20,
            max_value=100,
            step=5,
            key="param_vol_extra_pct",
            help="🔼 Subir: menos señales pero mejor confirmadas (menos riesgo). 🔽 Bajar: MÁS señales y MÁS riesgo de entradas débiles. Por defecto: +15% sobre la media de 20 velas"
        )
        ratio_obj_val = st.number_input(
            "Ratio R/B objetivo",
            min_value=1.0,
            max_value=5.0,
            step=0.1,
            format="%.1f",
            key="param_ratio_objetivo",
            help="No cambia el nº de entradas. 🔼 Subir: objetivo más lejano (menos aciertos, más riesgo de volver a entrada/SL). 🔽 Bajar: se alcanza antes con menos ganancia. Por defecto: 2.2 (1 : 2.2)"
        )

    margen_ema_val = st.slider(
        "Tolerancia apoyo en EMA (%)",
        min_value=0.0,
        max_value=3.0,
        step=0.1,
        format="%.1f%%",
        key="param_margen_ema_pct",
        help="🔼 Subir: MÁS señales y MÁS riesgo de comprar alejado de la media (más caro). 🔽 Bajar: menos señales, exige apoyo casi exacto en la EMA. Por defecto: 0.5% por debajo."
    ) 
    st.divider()
    st.subheader("🛡️ Gestión de Riesgo (Web y Telegram)")
    solo_primera_val = st.checkbox(
        "Entrar solo en la 1ª alerta del mismo activo",
        key="param_solo_primera",
        help="Evita abrir varias compras seguidas en el mismo activo mientras ya hay una operación abierta."
    )
    usar_sl_tp_val = st.checkbox(
        "Respetar Stop Loss y Take Profit",
        key="param_usar_sl_tp",
        help="Si lo desmarcas, el backtest ignora el SL/TP y cierra solo con alerta de VENTA."
    )
    capital_compra_val = st.number_input(
        "Cantidad a invertir por compra (€)",
        min_value=50.0,
        max_value=50000.0,
        step=100.0,
        key="param_capital_compra"
    )
    sl_pct_val = st.slider(
        "Stop Loss (%)",
        min_value=0.5,
        max_value=10.0,
        step=0.1,
        format="-%.1f%%",
        key="param_sl_pct"
    )
    tp_pct_val = st.slider(
        "Take Profit / Objetivo (%)",
        min_value=1.0,
        max_value=20.0,
        step=0.5,
        format="+%.1f%%",
        key="param_tp_pct"
    )

    comision_pct = (2.0 / capital_compra_val) * 100
    ratio_actual = tp_pct_val / sl_pct_val if sl_pct_val > 0 else 0
    with st.expander("ℹ️ Guía rápida SL / TP y consecuencias"):
        st.markdown(f"""
        * **Stop Loss actual: `-{sl_pct_val:.1f}%`** *(Recomendado: **1.5%–3.5%** acciones/ETFs, **3.0%–6.0%** BTC-EUR)*
          * Muy bajo (`<1%`): te saca por ruido de 15 min (~8/10 fallos).
          * Muy alto (`>6%`): pérdidas más grandes por fallo.
        * **Take Profit actual: `+{tp_pct_val:.1f}%`** *(Ratio `1 : {ratio_actual:.2f}`)*
          * Muy bajo (`<2%`): las comisiones se comen el beneficio.
          * Muy alto (`>10%`): cuesta más llegar antes de que se gire.
        * **Comisión Trade Republic (2 € ida y vuelta):** con `{capital_compra_val:.0f} €`, equivale a **`-{comision_pct:.2f}%`** fijo por operación.
        """)


    params_preview = obtener_parametros_actuales()
    etiqueta_perfil, desc_perfil, color_perfil = evaluar_perfil_parametros(params_preview)
    st.markdown(
        f"""
        <div style="background-color:#1e2129; border-left:4px solid {color_perfil}; padding:8px 10px; border-radius:6px; margin-bottom:10px;">
            <div style="font-weight:700; font-size:13px; color:{color_perfil};">{etiqueta_perfil}</div>
            <div style="font-size:11.5px; color:#cbd5e1; margin-top:2px;">{desc_perfil}</div>
        </div>
        """,
        unsafe_allow_html=True
    )

    col_btn_reset, col_btn_save = st.columns(2)
    with col_btn_reset:
        st.button(
            "🔄 Restablecer",
            on_click=restablecer_parametros_defecto,
            use_container_width=True,
            help="Devuelve RSI (32/50/68), Volumen (+15%), EMA (50) y Ratio (2.2) a sus valores por defecto."
        )
    with col_btn_save:
        if st.button("☁️ Guardar al Bot", use_container_width=True, help="Guarda estos parámetros en GitHub para que vigilante.py los use."):
            guardar_cartera_en_disco()

    alcance_alertas = st.selectbox(
        "Historial a escanear para alertas",
        ["Todo el periodo descargado (máx. alertas)", "Últimas 100 velas (misma vista gráfico)"],
        index=0
    )

    st.divider()
    st.subheader("🎨 Orden de Paneles en Pantalla")
    pos_1 = st.selectbox("1ª Posición (Arriba)", OPCIONES_BLOQUES, index=0)
    opciones_restantes_2 = [b for b in OPCIONES_BLOQUES if b != pos_1]
    pos_2 = st.selectbox("2ª Posición (Centro)", opciones_restantes_2, index=0)
    pos_3 = [b for b in OPCIONES_BLOQUES if b not in (pos_1, pos_2)][0]
    st.caption(f"**3ª Posición (Abajo):** {pos_3}")
    orden_paneles = [pos_1, pos_2, pos_3]

    st.divider()
    st.subheader("📊 Capas del Gráfico")
    mostrar_bollinger = st.checkbox("Mostrar Bandas de Bollinger y EMA", value=True)
    mostrar_rsi = st.checkbox("Mostrar Panel RSI", value=True)
    mostrar_volumen = st.checkbox("Mostrar Volúmenes Compra/Venta", value=True)
    mostrar_senales = st.checkbox("Marcar Señales Compra/Momentum/Venta", value=True)
    mostrar_niveles_auto = st.checkbox("Mostrar Suelo, Techo y Stop Loss automáticos", value=True)

    st.divider()
    st.subheader("📲 Notificaciones Telegram (Opcional)")
    try:
        token_secreto = st.secrets.get("TELEGRAM_TOKEN", "")
        chat_secreto = str(st.secrets.get("TELEGRAM_CHAT_ID", ""))
    except Exception:
        token_secreto = ""
        chat_secreto = ""

    if token_secreto and chat_secreto:
        st.success("🔒 Credenciales cargadas de forma segura desde Secrets")

    token_manual = st.text_input("Bot Token (opcional si usas Secrets)", type="password")
    chat_manual = st.text_input("Chat ID (opcional si usas Secrets)")

    TELEGRAM_TOKEN = token_manual if token_manual else token_secreto
    TELEGRAM_CHAT_ID = chat_manual if chat_manual else chat_secreto

    if st.button("🧪 Enviar mensaje de prueba", use_container_width=True):
        if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
            url_prueba = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            lista_chats_prueba = [cid.strip() for cid in str(TELEGRAM_CHAT_ID).split(",") if cid.strip()]
            enviados_ok = 0
            for cid in lista_chats_prueba:
                try:
                    resp = requests.post(
                        url_prueba,
                        json={
                            "chat_id": cid,
                            "text": "✅ <b>Conexión exitosa:</b> Tu Monitor Trade Republic en Streamlit está conectado a Telegram.",
                            "parse_mode": "HTML"
                        },
                        timeout=10
                    )
                    if resp.status_code == 200:
                        enviados_ok += 1
                    else:
                        st.error(f"Error de Telegram ({resp.status_code}) en {cid}: {resp.json().get('description', 'Revisa Token o Chat ID')}")
                except Exception as e:
                    st.error(f"Error de red ({cid}): {e}")
            if enviados_ok > 0:
                st.success(f"¡Mensaje enviado correctamente a {enviados_ok} chat(s)! Revisa Telegram.")
        else:
            st.warning("Falta el Bot Token o el Chat ID.")


    if st.button("🚨 Simular alerta real completa (TG + Historial)", use_container_width=True):
        if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
            msg_sim = (
                "🟢🟢🟢 <b>COMPRA [15 MIN] (TEST)</b> 🟢🟢🟢\n"
                "₿ <b>BTC-EUR (TEST SISTEMA)</b>\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "💵 <b>Precio:</b>    <code>Prueba 55,000.00 €</code>\n"
                "🛡️ <b>Stop Loss:</b> <code>Prueba 54,500.00 €</code> (-0.91%)\n"
                "🎯 <b>Objetivo:</b>  <code>Prueba 56,100.00 €</code> (+2.00%)\n"
                "⚖️ <b>Ratio R/B:</b> <code>1 : 2.2</code> ✅\n"
                "━━━━━━━━━━━━━━━━━━━━\n"
                "📊 <i>Prueba de flujo completo Telegram + Historial Web</i>\n"
                f"🕒 Vela: <code>{datetime.now().strftime('%Y-%m-%d %H:%M')}</code>"
            )
            url_sim = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
            for cid in [c.strip() for c in str(TELEGRAM_CHAT_ID).split(",") if c.strip()]:
                requests.post(url_sim, json={"chat_id": cid, "text": msg_sim, "parse_mode": "HTML"}, timeout=10)

            hist_actual = []
            if os.path.exists(ARCHIVO_HISTORIAL_TG):
                try:
                    with open(ARCHIVO_HISTORIAL_TG, "r", encoding="utf-8") as f:
                        hist_actual = json.load(f)
                except Exception:
                    hist_actual = []

            hist_actual.insert(0, {
                "fecha": datetime.now().strftime("%d/%m/%Y %H:%M"),
                "hora_vela": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "icono": "₿",
                "ticker": "BTC-EUR",
                "nombre": "BTC-EUR (TEST SISTEMA)",
                "intervalo": "15 MIN",
                "tipo": "COMPRA",
                "precio": 55000.00,
                "stop_loss": 54500.00,
                "soporte": 54770.00,
                "techo": 56100.00,
                "objetivo": 56100.00,
                "pct_sl": -0.91,
                "pct_tp": 2.00,
                "ratio": 2.2,
                "motivo": "Prueba de flujo completo Telegram + Historial Web"
            })
            with open(ARCHIVO_HISTORIAL_TG, "w", encoding="utf-8") as f:
                json.dump(hist_actual[:50], f, indent=2, ensure_ascii=False)
            subir_a_github(ARCHIVO_HISTORIAL_TG, "Test alerta simulada desde Streamlit")
            st.success("✅ Alerta simulada enviada a Telegram y guardada en el Historial.")
            st.rerun()
        else:
            st.warning("Falta el Bot Token o el Chat ID.")

    ejecutar = st.toggle("🟢 Activar Monitor en Tiempo Real", value=False)

PARAMS_ACTIVOS = obtener_parametros_actuales()


# ==========================================
# FUNCIÓN FISCAL IRPF ESPAÑA (BASE DEL AHORRO)
# ==========================================
def calcular_irpf_espana(beneficio_neto: float) -> tuple[float, float]:
    """Calcula el impuesto progresivo de la base del ahorro en España."""
    if beneficio_neto <= 0:
        return 0.0, 0.0

    tramos = [
        (6000.0, 0.19),
        (50000.0, 0.21),
        (200000.0, 0.23),
        (300000.0, 0.27),
        (float("inf"), 0.30),
    ]

    impuesto = 0.0
    limite_anterior = 0.0
    restante = beneficio_neto

    for limite_superior, tipo in tramos:
        ancho_tramo = limite_superior - limite_anterior
        base_en_tramo = min(restante, ancho_tramo)
        impuesto += base_en_tramo * tipo
        restante -= base_en_tramo
        limite_anterior = limite_superior
        if restante <= 0:
            break

    tipo_efectivo = (impuesto / beneficio_neto) * 100
    return impuesto, tipo_efectivo


# ==========================================
# DESPLEGABLE EDUCATIVO DE ESTRATEGIA (DINÁMICO)
# ==========================================
def renderizar_guia_estrategia(params: dict, intervalo: str):
    with st.expander("📖 Guía de Estrategia Swing, Filtro EMA, Gestión de Comisiones y Reglas Activas", expanded=False):
        col_ind, col_reglas = st.columns([1.15, 1])

        with col_ind:
            st.markdown("### 📐 Indicadores y Lógica de Recorrido Largo")
            st.markdown(
                f"""
                * **Media Móvil Exponencial (EMA {params['ema_periodo']}):** Define la **tendencia principal**. Buscamos compras o rupturas cuando el precio acompaña la tendencia alcista (`Precio ≥ EMA {params['ema_periodo']}` con tolerancia del `{params['margen_ema_pct']:.1f}%`).
                * **Bandas de Bollinger (20 sesiones, ±2 desv.):** Miden la volatilidad y los extremos del precio alrededor de la **SMA 20**.
                * **RSI Wilder (14 periodos):** Exigimos sobreventa clara (`≤ {params['rsi_compra']}`) para comprar y **sobrecompra real (`≥ {params['rsi_venta']}`) para vender**, dejando correr los beneficios.
                * **Volumen Fuerte (`{params['vol_extra_pct']:+d}%` sobre Media 20):** Filtra los movimientos laterales sin interés institucional.
                * **Stop Loss y Ratio Riesgo/Beneficio (`1 : {params['ratio_objetivo']:.1f}`):** El Stop Loss se coloca un `0.5%` por debajo del soporte de 20 velas, buscando objetivos al menos **{params['ratio_objetivo']:.1f} veces superiores** al riesgo asumido.
                """
            )

        with col_reglas:
            st.markdown("### ⚙️ Reglas Activas en Este Momento")
            if params["exigir_ema50"]:
                st.success(f"**1. 🟢 COMPRA (`▲`) en Tendencia:** Precio ≤ BB Inf + RSI ≤ {params['rsi_compra']} + Apoyo EMA {params['ema_periodo']} + Vol {params['vol_extra_pct']:+d}%.")
            else:
                st.success(f"**1. 🟢 COMPRA (`▲`) Rebote:** Precio ≤ BB Inf + RSI ≤ {params['rsi_compra']} + Vol {params['vol_extra_pct']:+d}%.")

            if not params["incluir_momentum"]:
                st.warning("**2. 🟡 MOMENTUM (`◆`):** Desactivada.")
            elif params["exigir_ema50"]:
                st.info(f"**2. 🟡 MOMENTUM (`◆`) con Fuerza:** RSI cruza {params['rsi_momentum']} al alza + Precio > SMA 20 y EMA {params['ema_periodo']} + Vol {params['vol_extra_pct']:+d}%.")
            else:
                st.warning(f"**2. 🟡 MOMENTUM (`◆`) Básico:** RSI cruza {params['rsi_momentum']} al alza + Precio > SMA 20 + Vol {params['vol_extra_pct']:+d}%.")

            st.error(f"**3. 🔴 VENTA (`▼`) Sobrecompra Real:** Precio ≥ BB Sup + **RSI ≥ {params['rsi_venta']}** + Vol {params['vol_extra_pct']:+d}%.")
            st.info(
                "💡 **Regla de Oro para Comisiones (2 € ida y vuelta):**\n"
                "- Opera y cierra **siempre en la misma temporalidad** (`15m`, `1h` o `1d`).\n"
                "- Evita velas de `5m`, donde los recorridos son demasiado cortos para compensar la comisión."
            )
            st.caption(f"⏱️ **Temporalidad activa en gráfico:** `{intervalo}`")


# ==========================================
# CÁLCULO DE INDICADORES Y NIVELES OPERATIVOS
# ==========================================
def calcular_indicadores(df: pd.DataFrame, params: dict) -> pd.DataFrame:
    ema_per = int(params["ema_periodo"])
    rsi_c = float(params["rsi_compra"])
    rsi_v = float(params["rsi_venta"])
    rsi_m = float(params["rsi_momentum"])
    mult_vol = 1.0 + (float(params["vol_extra_pct"]) / 100.0)
    margen_ema = 1.0 - (float(params["margen_ema_pct"]) / 100.0)
    exigir_ema = bool(params["exigir_ema50"])
    ver_mom = bool(params["incluir_momentum"])

    df["BB_Media"] = df["Close"].rolling(window=20).mean()
    df["EMA_Tendencia"] = df["Close"].ewm(span=ema_per, adjust=False).mean()
    std = df["Close"].rolling(window=20).std()
    df["BB_Superior"] = df["BB_Media"] + (2 * std)
    df["BB_Inferior"] = df["BB_Media"] - (2 * std)

    delta = df["Close"].diff()
    ganancia = delta.where(delta > 0, 0.0)
    perdida = -delta.where(delta < 0, 0.0)
    media_ganancia = ganancia.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    media_perdida = perdida.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = media_ganancia / media_perdida
    df["RSI"] = 100 - (100 / (1 + rs))

    df["Vol_Compra"] = np.where(df["Close"] >= df["Open"], df["Volume"], 0)
    df["Vol_Venta"] = np.where(df["Close"] < df["Open"], df["Volume"], 0)
    df["Vol_Media_20"] = df["Volume"].rolling(window=20).mean()

    volumen_valido = df["Volume"] > (df["Vol_Media_20"] * mult_vol)
    vela_verde = df["Close"] >= df["Open"]
    rsi_subiendo = df["RSI"] > df["RSI"].shift(1)
    ver_compra = bool(params.get("incluir_compra", True))

    if not ver_compra:
        df["Senal_Compra"] = False
    elif exigir_ema:
        tendencia_alcista = df["Close"] >= (df["EMA_Tendencia"] * margen_ema)
        df["Senal_Compra"] = (df["RSI"] <= rsi_c) & (df["Close"] <= df["BB_Inferior"]) & volumen_valido & tendencia_alcista & rsi_subiendo & vela_verde
    else:
        df["Senal_Compra"] = (df["RSI"] <= rsi_c) & (df["Close"] <= df["BB_Inferior"]) & volumen_valido & rsi_subiendo & vela_verde

    df["Senal_Venta"] = (df["Close"] >= df["BB_Superior"]) & (df["RSI"] >= rsi_v) & volumen_valido



    if ver_mom:
        cruce_rsi = (df["RSI"].shift(1) < rsi_m) & (df["RSI"] >= rsi_m)
        if exigir_ema:
            df["Senal_Momentum"] = cruce_rsi & (df["Close"] > df["BB_Media"]) & (df["Close"] > df["EMA_Tendencia"]) & volumen_valido
        else:
            df["Senal_Momentum"] = cruce_rsi & (df["Close"] > df["BB_Media"]) & volumen_valido
    else:
        df["Senal_Momentum"] = False

    return df


def calcular_niveles_operativos(df: pd.DataFrame, idx: int = -1, tipo: str = "COMPRA", ratio_obj: float = 2.2, params: dict = None) -> dict:
    pos = idx if idx >= 0 else len(df) + idx
    inicio = max(0, pos - 19)
    ventana = df.iloc[inicio:pos + 1]

    precio = float(df["Close"].iloc[pos])
    soporte = float(ventana["Low"].min())
    techo = float(ventana["High"].max())

    params = params or PARAMS_ACTIVOS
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
        "precio": precio,
        "soporte": soporte,
        "techo": techo,
        "stop_loss": stop_loss,
        "objetivo": objetivo,
        "pct_sl": pct_sl,
        "pct_tp": pct_tp,
        "ratio": ratio
    }


def evaluar_vela(ticker: str, df: pd.DataFrame, pos: int, params: dict) -> dict | None:
    fila_actual = df.iloc[pos]
    fila_anterior = df.iloc[pos - 1]

    precio = float(fila_actual["Close"])
    rsi_actual = float(fila_actual["RSI"])
    rsi_anterior = float(fila_anterior["RSI"])
    bb_inf = float(fila_actual["BB_Inferior"])
    bb_sup = float(fila_actual["BB_Superior"])
    bb_med = float(fila_actual["BB_Media"])
    ema_t = float(fila_actual["EMA_Tendencia"])
    vol_actual = float(fila_actual["Volume"])
    vol_medio = float(fila_actual["Vol_Media_20"])

    if pd.isna(rsi_actual) or pd.isna(bb_inf) or pd.isna(vol_medio) or pd.isna(ema_t):
        return None

    ema_per = int(params["ema_periodo"])
    rsi_c = float(params["rsi_compra"])
    rsi_v = float(params["rsi_venta"])
    rsi_m = float(params["rsi_momentum"])
    mult_vol = 1.0 + (float(params["vol_extra_pct"]) / 100.0)
    margen_ema = 1.0 - (float(params["margen_ema_pct"]) / 100.0)
    ratio_obj = float(params["ratio_objetivo"])
    exigir_ema = bool(params["exigir_ema50"])
    ver_mom = bool(params["incluir_momentum"])

    volumen_fuerte = vol_actual > (vol_medio * mult_vol)
    tendencia_alcista = (precio >= ema_t * margen_ema) if exigir_ema else True
    icono = obtener_icono_activo(ticker)

    apertura = float(fila_actual["Open"])
    vela_verde = precio >= apertura
    rsi_subiendo = rsi_actual > rsi_anterior

    ver_compra = bool(params.get("incluir_compra", True))
    if ver_compra and rsi_actual <= rsi_c and precio <= bb_inf and volumen_fuerte and tendencia_alcista and rsi_subiendo and vela_verde:
        niv = calcular_niveles_operativos(df, pos, "COMPRA", ratio_obj)
        motivo = f"Sobreventa BB Inf ({bb_inf:.2f} €) + RSI {rsi_actual:.1f} + EMA{ema_per} ({ema_t:.2f} €) + Vol {params['vol_extra_pct']:+d}%"
        return {
            "tipo": "COMPRA",
            "color": "#00e676",
            "icono": icono,
            "niveles": niv,
            "motivo": motivo,
            "mensaje": (
                f"🟢 COMPRA {icono} {ticker} | Precio: {precio:.2f} € | "
                f"Stop Loss: {niv['stop_loss']:.2f} € ({niv['pct_sl']:+.2f}%) | "
                f"Suelo/Techo: {niv['soporte']:.2f} / {niv['techo']:.2f} € | "
                f"Objetivo: {niv['objetivo']:.2f} € (Ratio 1:{niv['ratio']:.1f}) | {motivo}"
            )
        }

    if ver_mom:
        cruce_rsi = (rsi_anterior < rsi_m <= rsi_actual)
        condicion_extra = (precio > bb_med and precio > ema_t and volumen_fuerte) if exigir_ema else (precio > bb_med and volumen_fuerte)
        if cruce_rsi and condicion_extra:
            niv = calcular_niveles_operativos(df, pos, "MOMENTUM", ratio_obj)
            motivo = f"Ruptura RSI {rsi_m:.0f} ({rsi_anterior:.1f}→{rsi_actual:.1f}) > SMA20 & EMA{ema_per} ({ema_t:.2f} €) + Vol"
            return {
                "tipo": "MOMENTUM",
                "color": "#ffd54f",
                "icono": icono,
                "niveles": niv,
                "motivo": motivo,
                "mensaje": (
                    f"🟡 MOMENTUM {icono} {ticker} | Precio: {precio:.2f} € | "
                    f"Stop Loss: {niv['stop_loss']:.2f} € ({niv['pct_sl']:+.2f}%) | "
                    f"Suelo/Techo: {niv['soporte']:.2f} / {niv['techo']:.2f} € | "
                    f"Objetivo: {niv['objetivo']:.2f} € (Ratio 1:{niv['ratio']:.1f}) | {motivo}"
                )
            }

    if precio >= bb_sup and rsi_actual >= rsi_v and volumen_fuerte:
        niv = calcular_niveles_operativos(df, pos, "VENTA", ratio_obj)
        motivo = f"Sobrecompra Techo BB Sup ({bb_sup:.2f} €) + RSI {rsi_actual:.1f} + Vol {params['vol_extra_pct']:+d}%"
        return {
            "tipo": "VENTA",
            "color": "#ff5252",
            "icono": icono,
            "niveles": niv,
            "motivo": motivo,
            "mensaje": (
                f"🔴 VENTA {icono} {ticker} | Precio: {precio:.2f} € | "
                f"Stop Loss: {niv['stop_loss']:.2f} € ({niv['pct_sl']:+.2f}%) | "
                f"Suelo/Techo: {niv['soporte']:.2f} / {niv['techo']:.2f} € | "
                f"Objetivo: {niv['objetivo']:.2f} € (Ratio 1:{niv['ratio']:.1f}) | {motivo}"
            )
        }

    return None


# ==========================================
# GENERADOR DE GRÁFICOS INTERACTIVOS (PLOTLY)
# ==========================================
def construir_grafico(
    ticker: str,
    df: pd.DataFrame,
    params: dict,
    ver_bb: bool,
    ver_rsi: bool,
    ver_vol: bool,
    ver_senales: bool,
    ver_niveles_auto: bool,
    niveles_auto: dict,
    suelo_manual: float,
    techo_manual: float,
    es_movil: bool,
    modo_dedicado: bool = False
) -> go.Figure:
    filas = 1 + int(ver_vol) + int(ver_rsi)
    alturas = [0.55]
    if ver_vol and ver_rsi:
        alturas = [0.50, 0.22, 0.28]
    elif ver_vol or ver_rsi:
        alturas = [0.68, 0.32]

    titulos_sub = ["Cotización (€)"]
    if ver_vol:
        titulos_sub.append("Volumen Compra / Venta")
    if ver_rsi:
        titulos_sub.append("RSI (14)")

    fig = make_subplots(
        rows=filas,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.045 if modo_dedicado else 0.04,
        row_heights=alturas,
        subplot_titles=titulos_sub if modo_dedicado else None
    )

    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Precio (€)",
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350"
        ),
        row=1, col=1
    )

    if ver_bb:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Superior"],
            line=dict(color="rgba(33, 150, 243, 0.6)", width=1),
            name="BB Sup"
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Media"],
            line=dict(color="#ff9800", width=1.2, dash="dot"),
            name="SMA 20"
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Inferior"],
            line=dict(color="rgba(33, 150, 243, 0.6)", width=1),
            fill="tonexty",
            fillcolor="rgba(33, 150, 243, 0.08)",
            name="BB Inf"
        ), row=1, col=1)

        if "EMA_Tendencia" in df.columns:
            fig.add_trace(go.Scatter(
                x=df.index, y=df["EMA_Tendencia"],
                line=dict(color="#00e5ff", width=1.8),
                name=f"EMA {params['ema_periodo']}"
            ), row=1, col=1)

    if ver_niveles_auto and niveles_auto:
        fig.add_hline(
            y=niveles_auto["techo"],
            line_dash="dash",
            line_color="#00e676",
            annotation_text=f"Techo Auto: {niveles_auto['techo']:.2f} €",
            annotation_position="top left",
            row=1, col=1
        )
        fig.add_hline(
            y=niveles_auto["soporte"],
            line_dash="dash",
            line_color="#ffa726",
            annotation_text=f"Suelo Auto: {niveles_auto['soporte']:.2f} €",
            annotation_position="bottom left",
            row=1, col=1
        )
        fig.add_hline(
            y=niveles_auto["stop_loss"],
            line_dash="dot",
            line_color="#ff1744",
            annotation_text=f"Stop Loss: {niveles_auto['stop_loss']:.2f} €",
            annotation_position="bottom right",
            row=1, col=1
        )

    if suelo_manual > 0:
        fig.add_hline(
            y=suelo_manual,
            line_dash="solid",
            line_color="#00bcd4",
            line_width=2,
            annotation_text=f"Suelo Manual: {suelo_manual:.2f} €",
            annotation_position="bottom left",
            row=1, col=1
        )

    if techo_manual > 0:
        fig.add_hline(
            y=techo_manual,
            line_dash="solid",
            line_color="#e040fb",
            line_width=2,
            annotation_text=f"Techo Manual: {techo_manual:.2f} €",
            annotation_position="top left",
            row=1, col=1
        )

    if ver_senales:
        compras = df[df["Senal_Compra"]]
        momentums = df[df["Senal_Momentum"]]
        ventas = df[df["Senal_Venta"]]

        if not compras.empty:
            fig.add_trace(go.Scatter(
                x=compras.index,
                y=compras["Low"] * 0.996,
                mode="markers+text",
                marker=dict(symbol="triangle-up", size=13, color="#00e676", line=dict(width=1, color="black")),
                text=["COMPRA"] * len(compras),
                textposition="bottom center",
                textfont=dict(color="#00e676", size=9),
                name="Compra"
            ), row=1, col=1)

        if not momentums.empty:
            fig.add_trace(go.Scatter(
                x=momentums.index,
                y=momentums["Low"] * 0.997,
                mode="markers+text",
                marker=dict(symbol="diamond", size=11, color="#ffd54f", line=dict(width=1, color="black")),
                text=["MOM"] * len(momentums),
                textposition="bottom center",
                textfont=dict(color="#ffd54f", size=8),
                name="Momentum"
            ), row=1, col=1)

        if not ventas.empty:
            fig.add_trace(go.Scatter(
                x=ventas.index,
                y=ventas["High"] * 1.004,
                mode="markers+text",
                marker=dict(symbol="triangle-down", size=13, color="#ff1744", line=dict(width=1, color="black")),
                text=["VENTA"] * len(ventas),
                textposition="top center",
                textfont=dict(color="#ff1744", size=9),
                name="Venta"
            ), row=1, col=1)

    fila_actual = 2

    if ver_vol:
        fig.add_trace(go.Bar(
            x=df.index, y=df["Vol_Compra"],
            marker_color="rgba(38, 166, 154, 0.7)",
            name="Vol. Compra"
        ), row=fila_actual, col=1)

        fig.add_trace(go.Bar(
            x=df.index, y=df["Vol_Venta"],
            marker_color="rgba(239, 83, 80, 0.7)",
            name="Vol. Venta"
        ), row=fila_actual, col=1)

        fig.add_trace(go.Scatter(
            x=df.index, y=df["Vol_Media_20"],
            line=dict(color="#ffd54f", width=1.2),
            name="Media Vol"
        ), row=fila_actual, col=1)

        fig.update_yaxes(title_text="Vol", row=fila_actual, col=1)
        fila_actual += 1

    if ver_rsi:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["RSI"],
            line=dict(color="#ab47bc", width=1.8),
            name="RSI (14)"
        ), row=fila_actual, col=1)

        fig.add_hline(y=params["rsi_venta"], line_dash="dot", line_color="rgba(239, 83, 80, 0.65)", row=fila_actual, col=1)
        fig.add_hline(y=params["rsi_momentum"], line_dash="dash", line_color="#ffa726", row=fila_actual, col=1)
        fig.add_hline(y=params["rsi_compra"], line_dash="dash", line_color="#26a69a", row=fila_actual, col=1)

        fig.update_yaxes(title_text="RSI", range=[0, 100], row=fila_actual, col=1)

    if modo_dedicado:
        altura = 740 if es_movil else 820
        margenes = dict(l=8, r=8, t=55, b=15)
    else:
        altura = (420 if filas == 3 else 350) if es_movil else (660 if filas == 3 else 530)
        margenes = dict(l=8, r=8, t=42, b=15) if es_movil else dict(l=20, r=20, t=55, b=20)

    fig.update_layout(
        title=f"{obtener_icono_activo(ticker)} {ticker} ({INTERVALO_VELA})",
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        height=altura,
        margin=margenes,
        barmode="stack",
        dragmode="pan",
        hovermode="x unified" if modo_dedicado else "closest",
        newshape=dict(line_color="#00e5ff", line_width=2),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0)
    )
    fig.update_yaxes(title_text="€", row=1, col=1)

    return fig


def enviar_telegram(mensaje: str):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        lista_chats = [cid.strip() for cid in str(TELEGRAM_CHAT_ID).split(",") if cid.strip()]
        for chat_id in lista_chats:
            try:
                requests.post(
                    url,
                    json={"chat_id": chat_id, "text": mensaje, "parse_mode": "HTML"},
                    timeout=10
                )
            except Exception as e:
                st.error(f"Error enviando a Telegram ({chat_id}): {e}")


# ==========================================
# PESTAÑAS PRINCIPALES DE LA APLICACIÓN
# ==========================================
if not seleccionados_etiquetas:
    st.warning("Selecciona al menos un activo en el menú lateral para comenzar.")
    st.stop()

tab_principal, tab_grafica_dedicada, tab_calculadora = st.tabs([
    "📊 Panel Principal",
    "📈 Gráficas Sincronizadas",
    "🧮 Calculadora de Operación"
])

# ------------------------------------------
# PESTAÑA 1: PANEL PRINCIPAL (ALERTAS, GRÁFICO Y TABLA)
# ------------------------------------------
with tab_principal:
    renderizar_guia_estrategia(PARAMS_ACTIVOS, INTERVALO_VELA)

    placeholders = {}
    for idx, nombre_bloque in enumerate(orden_paneles):
        if idx > 0:
            st.divider()
        placeholders[nombre_bloque] = st.container()

    with placeholders["🔔 Alertas Detectadas"]:
        if modo_movil:
            filtro_ticker_alertas = st.multiselect(
                "Filtrar por activo(s)",
                options=TICKERS,
                default=[],
                placeholder="Todos los activos..."
            )
            filtro_tipo_alertas = st.selectbox(
                "Tipo de señal",
                options=["Todas las señales", "🟢 Solo Compras", "🔴 Solo Ventas", "🟡 Solo Momentum (RSI)"],
                index=0
            )
        else:
            col_filtro_act, col_filtro_tipo = st.columns([2, 1])
            with col_filtro_act:
                filtro_ticker_alertas = st.multiselect(
                    "Filtrar alertas por activo(s) (vacío = mostrar todos los vigilados)",
                    options=TICKERS,
                    default=[],
                    placeholder="Selecciona uno o varios tickers para filtrar..."
                )
            with col_filtro_tipo:
                filtro_tipo_alertas = st.selectbox(
                    "Filtrar por tipo de señal",
                    options=["Todas las señales", "🟢 Solo Compras", "🔴 Solo Ventas", "🟡 Solo Momentum (RSI)"],
                    index=0
                )

        tab_escaneo, tab_telegram_hist = st.tabs(["🔎 Escaneo en Vivo (Web)", "📲 Historial Enviado a Telegram"])

        with tab_escaneo:
            header_alertas_placeholder = st.empty()
            alertas_placeholder = st.empty()

        with tab_telegram_hist:
            if os.path.exists(ARCHIVO_HISTORIAL_TG):
                try:
                    with open(ARCHIVO_HISTORIAL_TG, "r", encoding="utf-8") as f:
                        hist_tg = json.load(f)

                    if hist_tg:
                        hist_tg_filtrado = hist_tg
                        if filtro_ticker_alertas:
                            hist_tg_filtrado = [
                                item for item in hist_tg_filtrado
                                if item.get("ticker") in filtro_ticker_alertas
                                or any(t in str(item.get("nombre", "")) for t in filtro_ticker_alertas)
                            ]

                        if filtro_tipo_alertas == "🟢 Solo Compras":
                            hist_tg_filtrado = [item for item in hist_tg_filtrado if item.get("tipo") == "COMPRA"]
                        elif filtro_tipo_alertas == "🔴 Solo Ventas":
                            hist_tg_filtrado = [item for item in hist_tg_filtrado if item.get("tipo") == "VENTA"]
                        elif filtro_tipo_alertas == "🟡 Solo Momentum (RSI)":
                            hist_tg_filtrado = [item for item in hist_tg_filtrado if item.get("tipo") == "MOMENTUM"]

                        st.caption(f"Mostrando {len(hist_tg_filtrado)} de {len(hist_tg)} alertas enviadas a Telegram")

                        if not hist_tg_filtrado:
                            st.info("No hay alertas en el historial de Telegram que coincidan con los filtros seleccionados.")
                        else:
                            for item_tg in hist_tg_filtrado[:25]:
                                t_tipo = item_tg.get("tipo", "COMPRA")
                                borde_c = "#00e676" if t_tipo == "COMPRA" else ("#ff5252" if t_tipo == "VENTA" else "#ffd54f")
                                etiq_t = "🟢 COMPRA" if t_tipo == "COMPRA" else ("🔴 VENTA" if t_tipo == "VENTA" else "🟡 MOMENTUM")
                                accion_tg = "COMPRAR" if t_tipo in ("COMPRA", "MOMENTUM") else "VENDER"
                                ticker_tg = html.escape(str(item_tg.get("ticker") or item_tg.get("nombre", "")))

                                st.markdown(f"""
                                <div style="background-color:#1e2129; border-left:5px solid {borde_c}; padding:10px 12px; margin-bottom:8px; border-radius:6px; color:#f0f2f6; font-size:13px;">
                                    <strong>{etiq_t} [{html.escape(str(item_tg.get('intervalo', '')))}] — {item_tg.get('icono', '📌')} {html.escape(str(item_tg.get('nombre', '')))}</strong>
                                    <span style="float:right; opacity:0.75; font-size:12px;">{html.escape(str(item_tg.get('fecha', '')))}</span><br>
                                    💵 Entrada: <code>{item_tg.get('precio')} €</code> &nbsp;|&nbsp;
                                    🛡️ Stop Loss: <code>{item_tg.get('stop_loss')} €</code> ({item_tg.get('pct_sl', 0):+.2f}%)<br>
                                    🧱 Suelo/Techo: <code>{item_tg.get('soporte')} €</code> / <code>{item_tg.get('techo')} €</code> &nbsp;|&nbsp;
                                    🎯 Objetivo: <code>{item_tg.get('objetivo')} €</code> (Ratio <code>1:{item_tg.get('ratio')}</code>)<br>
                                    <small style="opacity:0.85;">📊 {html.escape(str(item_tg.get('motivo', '')))}</small>
                                    <details style="margin-top:6px; font-family:sans-serif; font-size:12px; color:#cbd5e1;">
                                        <summary style="cursor:pointer; color:#38bdf8; font-weight:600;">⚡ Ver datos para Orden Límite en Trade Republic</summary>
                                        <div style="background:#13161c; padding:8px 10px; border-radius:4px; margin-top:4px; border:1px solid #2d3343;">
                                            <b>Operación:</b> {accion_tg} <code>{ticker_tg}</code> &nbsp;|&nbsp;
                                            <b>Límite:</b> <code>{item_tg.get('precio')} €</code> &nbsp;|&nbsp;
                                            <b>Stop Loss:</b> <code>{item_tg.get('stop_loss')} €</code> &nbsp;|&nbsp;
                                            <b>Objetivo:</b> <code>{item_tg.get('objetivo')} €</code>
                                        </div>
                                    </details>
                                </div>
                                """, unsafe_allow_html=True)
                    else:
                        st.info("El historial de Telegram está vacío todavía.")
                except Exception as e:
                    st.warning(f"No se pudo leer historial_alertas.json: {e}")
            else:
                st.info("Aún no se ha generado historial_alertas.json (se crea automáticamente cuando vigilante.py envía una alerta).")

    with placeholders["📉 Gráfica y Plan Operativo"]:
        st.subheader("📉 Gráfica Técnica y Niveles Suelo / Techo")
        panel_metricas_placeholder = st.empty()

        ticker_grafico_actual = st.session_state.ticker_seleccionado_grafico or TICKERS[0]
        niveles_guardados_ticker = st.session_state.niveles_manuales.get(ticker_grafico_actual, {"suelo": 0.0, "techo": 0.0})

        with st.expander("✏️ Marcar Suelo y Techo Manualmente (y sincronizar)", expanded=False):
            st.caption("Puedes escribir valores exactos aquí o usar el icono de línea ╱ en la barra superior del gráfico para dibujar directamente sobre las velas.")
            c_m1, c_m2, c_m3 = st.columns([1, 1, 1])
            suelo_man_input = c_m1.number_input(
                f"Suelo manual {ticker_grafico_actual} (€)",
                min_value=0.0,
                value=float(niveles_guardados_ticker.get("suelo", 0.0)),
                step=0.5,
                format="%.2f"
            )
            techo_man_input = c_m2.number_input(
                f"Techo manual {ticker_grafico_actual} (€)",
                min_value=0.0,
                value=float(niveles_guardados_ticker.get("techo", 0.0)),
                step=0.5,
                format="%.2f"
            )
            with c_m3:
                st.write("")
                if st.button("💾 Guardar niveles", use_container_width=True):
                    st.session_state.niveles_manuales[ticker_grafico_actual] = {
                        "suelo": float(suelo_man_input),
                        "techo": float(techo_man_input)
                    }
                    guardar_cartera_en_disco()

        grafico_placeholder = st.empty()

    with placeholders["📊 Resumen Técnico"]:
        st.subheader("📊 Resumen Técnico (Pincha en una fila para ver su gráfica)")
        tabla_placeholder = st.empty()
        avisos_tabla_placeholder = st.empty()

# ------------------------------------------
# PESTAÑA 2: GRÁFICAS INDEPENDIENTES SINCRONIZADAS (MÓVIL / PC)
# ------------------------------------------
with tab_grafica_dedicada:
    st.subheader("📈 Visor Técnico Completo (3 Paneles Sincronizados)")
    st.caption("Haz zoom o arrastra en cualquiera de los 3 gráficos (Cotización, Volumen o RSI) y los otros dos se ajustarán automáticamente a la misma fecha. Haz doble toque para reiniciar el zoom.")

    col_sel_g, col_velas_g = st.columns([2, 1]) if not modo_movil else (st.container(), st.container())
    with col_sel_g:
        mapa_t_etq = {catalogo_completo[etq]: etq for etq in seleccionados_etiquetas}
        ticker_dedicado = st.selectbox(
            "Activo a analizar en detalle:",
            options=TICKERS,
            index=TICKERS.index(st.session_state.ticker_seleccionado_grafico) if st.session_state.ticker_seleccionado_grafico in TICKERS else 0,
            format_func=lambda t: f"{obtener_icono_activo(t)} {mapa_t_etq.get(t, t)}"
        )
        if ticker_dedicado != st.session_state.ticker_seleccionado_grafico:
            st.session_state.ticker_seleccionado_grafico = ticker_dedicado

    with col_velas_g:
        num_velas_ver = st.selectbox(
            "Velas visibles:",
            options=[50, 100, 200, 500],
            index=1
        )

    grafico_dedicado_placeholder = st.empty()

# ------------------------------------------
# PESTAÑA 3: CALCULADORA DE INVERSIÓN Y BENEFICIO/PÉRDIDA
# ------------------------------------------
with tab_calculadora:
    st.subheader("🧮 Calculadora de Posición y Beneficio / Pérdida")

    modo_compra = st.radio(
        "¿Cómo quieres calcular la compra?",
        ["Por dinero invertido (€)", "Por número de títulos"],
        horizontal=True
    )

    c_calc1, c_calc2 = st.columns(2)
    with c_calc1:
        precio_compra_calc = st.number_input(
            "Precio de compra (€)",
            min_value=0.0001,
            value=100.00,
            step=0.50,
            format="%.4f",
            key="calc_precio_compra"
        )
    with c_calc2:
        comision_calc = st.number_input(
            "Comisión total compra + venta (€)",
            min_value=0.0,
            value=2.00,
            step=0.50,
            format="%.2f",
            help="En Trade Republic suele ser 1 € por compra + 1 € por venta = 2 €",
            key="calc_comision"
        )

    if modo_compra == "Por dinero invertido (€)":
        capital_invertido_calc = st.number_input(
            "Dinero invertido (€)",
            min_value=1.0,
            value=1000.00,
            step=50.0,
            format="%.2f",
            key="calc_capital"
        )
        titulos_calc = capital_invertido_calc / precio_compra_calc if precio_compra_calc > 0 else 0.0
        titulos_enteros = int(titulos_calc)
        coste_enteros = titulos_enteros * precio_compra_calc
        st.info(
            f"📦 **Títulos comprados (fraccionados):** `{titulos_calc:,.6f}` títulos\n\n"
            f"🔢 **En títulos enteros:** `{titulos_enteros}` títulos (importe: `{coste_enteros:,.2f} €`, sobrante: `{capital_invertido_calc - coste_enteros:,.2f} €`)"
        )
    else:
        titulos_calc = st.number_input(
            "Número de títulos",
            min_value=0.000001,
            value=10.0,
            step=1.0,
            format="%.6f",
            key="calc_titulos"
        )
        capital_invertido_calc = titulos_calc * precio_compra_calc
        st.info(f"💶 **Capital total invertido (sin comisiones):** `{capital_invertido_calc:,.2f} €`")

    st.divider()
    st.markdown("#### 🎯 Simulación de Venta e Impuestos")

    col_v1, col_v2 = st.columns([2, 1]) if not modo_movil else (st.container(), st.container())
    with col_v1:
        precio_venta_calc = st.number_input(
            "Precio de venta (€)",
            min_value=0.0001,
            value=round(precio_compra_calc * 1.05, 4),
            step=0.50,
            format="%.4f",
            key="calc_precio_venta"
        )
    with col_v2:
        st.write("")
        aplicar_impuestos_es = st.toggle(
            "🇪🇸 Descontar IRPF España",
            value=True,
            help="Calcula el impuesto marginal teniendo en cuenta tus ganancias o pérdidas netas acumuladas en el año."
        )

    ganancia_previa_anual = 0.0
    if aplicar_impuestos_es:
        ganancia_previa_anual = st.number_input(
            "Ganancias/pérdidas netas previas este año (€)",
            value=0.0,
            step=500.0,
            format="%.2f",
            help="Pon en positivo lo que ya llevas ganado este año (para saltar de tramo si superas 6.000 €) o en negativo si arrastras pérdidas que compensan esta ganancia.",
            key="calc_previa_anual"
        )

    valor_venta_bruto = titulos_calc * precio_venta_calc
    beneficio_antes_imp = valor_venta_bruto - capital_invertido_calc - comision_calc

    if aplicar_impuestos_es:
        base_antes = max(0.0, ganancia_previa_anual)
        base_despues = max(0.0, ganancia_previa_anual + beneficio_antes_imp)
        imp_antes, _ = calcular_irpf_espana(base_antes)
        imp_despues, _ = calcular_irpf_espana(base_despues)
        impuesto_es = max(0.0, imp_despues - imp_antes)
        tipo_efectivo_es = (impuesto_es / beneficio_antes_imp * 100) if beneficio_antes_imp > 0 else 0.0
    else:
        impuesto_es, tipo_efectivo_es = 0.0, 0.0

    beneficio_final = beneficio_antes_imp - impuesto_es
    rentabilidad_pct = (beneficio_final / capital_invertido_calc * 100) if capital_invertido_calc > 0 else 0.0
    precio_breakeven = (capital_invertido_calc + comision_calc) / titulos_calc if titulos_calc > 0 else 0.0

    if modo_movil:
        r1, r2 = st.columns(2)
        r1.metric("💰 Valor Venta Bruto", f"{valor_venta_bruto:,.2f} €")
        r2.metric("⚖️ Break-even (0 €)", f"{precio_breakeven:,.4f} €")

        r3, r4 = st.columns(2)
        r3.metric(
            "📊 Beneficio antes IRPF",
            f"{beneficio_antes_imp:+,.2f} €"
        )
        r4.metric(
            "🏛️ Impuestos IRPF (ES)",
            f"-{impuesto_es:,.2f} €" if aplicar_impuestos_es else "0,00 €",
            f"Tipo medio: {tipo_efectivo_es:.1f}%" if aplicar_impuestos_es and impuesto_es > 0 else "No aplicado",
            delta_color="off"
        )

        st.metric(
            "✅ Beneficio / Pérdida Limpio en Cuenta",
            f"{beneficio_final:+,.2f} €",
            f"{rentabilidad_pct:+.2f} % neto"
        )
    else:
        r1, r2, r3, r4 = st.columns(4)
        r1.metric("💰 Valor Venta Bruto", f"{valor_venta_bruto:,.2f} €")
        r2.metric("📊 Beneficio antes IRPF", f"{beneficio_antes_imp:+,.2f} €")
        r3.metric(
            "🏛️ Impuestos IRPF (ES)",
            f"-{impuesto_es:,.2f} €" if aplicar_impuestos_es else "0,00 €",
            f"Tipo medio: {tipo_efectivo_es:.1f}%" if aplicar_impuestos_es and impuesto_es > 0 else "Desactivado",
            delta_color="off"
        )
        r4.metric(
            "✅ Beneficio Limpio en Cuenta",
            f"{beneficio_final:+,.2f} €",
            f"{rentabilidad_pct:+.2f} % neto"
        )
        st.caption(f"⚖️ **Precio mínimo Break-even (cubrir comisiones sin ganar ni perder):** `{precio_breakeven:,.4f} €`")


# ==========================================
# PROCESAMIENTO DE DATOS Y ACTUALIZACIÓN
# ==========================================
def procesar_y_actualizar(enviar_notificaciones_externas: bool):
    avisos_datos = []
    mapa_ticker_a_nombre = {v: k for k, v in catalogo_completo.items()}
    resumen_mercado = []
    datos_por_ticker = {}
    alertas_detectadas_sesion = []
    periodo = "6mo" if INTERVALO_VELA == "1d" else ("2mo" if INTERVALO_VELA == "1h" else "15d")
    min_velas = max(55, int(PARAMS_ACTIVOS["ema_periodo"]) + 5)

    for ticker in TICKERS:
        try:
            datos = yf.download(ticker, period=periodo, interval=INTERVALO_VELA, progress=False)
            if isinstance(datos.columns, pd.MultiIndex):
                datos.columns = datos.columns.get_level_values(0)
                
            nombre_mostrar = mapa_ticker_a_nombre.get(ticker, ticker)
            if datos.empty:
                avisos_datos.append(f"⚠️ Sin datos en Yahoo Finance para **{nombre_mostrar}**")
                continue
            if len(datos) < min_velas:
                avisos_datos.append(f"⚠️ **{nombre_mostrar}** solo tiene {len(datos)} velas (hacen falta {min_velas} para la EMA).")
                continue

            df_ind = calcular_indicadores(datos, PARAMS_ACTIVOS)
            ultima = df_ind.iloc[-1]
            datos_por_ticker[ticker] = df_ind
            niveles_ult = calcular_niveles_operativos(df_ind, -1, "COMPRA", float(PARAMS_ACTIVOS["ratio_objetivo"]))

            col_ema_nombre = f"EMA {PARAMS_ACTIVOS['ema_periodo']}"
            resumen_mercado.append({
                "Activo": mapa_ticker_a_nombre.get(ticker, f"{obtener_icono_activo(ticker)} {ticker}"),
                "Ticker": ticker,
                "Precio (€)": round(float(ultima["Close"]), 2),
                col_ema_nombre: round(float(ultima["EMA_Tendencia"]), 2),
                "Suelo 20v": round(niveles_ult["soporte"], 2),
                "Techo 20v": round(niveles_ult["techo"], 2),
                "Stop Loss": round(niveles_ult["stop_loss"], 2),
                "RSI (14)": round(float(ultima["RSI"]), 2),
                "BB Inf": round(float(ultima["BB_Inferior"]), 2),
                "BB Sup": round(float(ultima["BB_Superior"]), 2),
            })

            ventana_escaneo = df_ind.tail(100) if "100 velas" in alcance_alertas else df_ind
            offset_inicio = len(df_ind) - len(ventana_escaneo)

            for i in range(1, len(ventana_escaneo)):
                pos_real = offset_inicio + i
                timestamp_vela = ventana_escaneo.index[i]

                alerta = evaluar_vela(ticker, df_ind, pos_real, PARAMS_ACTIVOS)
                if alerta:
                    hora_vela = timestamp_vela.strftime("%d/%m/%Y %H:%M")
                    texto_alerta = f"[{hora_vela}]  {alerta['mensaje']}"
                    alertas_detectadas_sesion.append({
                        "timestamp": timestamp_vela,
                        "ticker": ticker,
                        "tipo": alerta["tipo"],
                        "texto": texto_alerta,
                        "niveles": alerta["niveles"],
                        "color": alerta["color"]
                    })

                    id_tg = f"{ticker}_{str(timestamp_vela)}_{PARAMS_ACTIVOS['rsi_compra']}_{PARAMS_ACTIVOS['rsi_venta']}"
                    if enviar_notificaciones_externas and i == len(ventana_escaneo) - 1 and id_tg not in st.session_state.telegram_enviados_ids:
                        st.session_state.telegram_enviados_ids.add(id_tg)
                        niv = alerta["niveles"]
                        accion_tr = "COMPRAR" if alerta["tipo"] in ("COMPRA", "MOMENTUM") else "VENDER"
                        msg_html = (
                            f"<b>{alerta['tipo']} [{INTERVALO_VELA}]</b> — {alerta['icono']} <b>{ticker}</b>\n"
                            f"💵 Precio señal: <code>{niv['precio']:.2f} €</code>\n"
                            f"🛡️ Stop Loss: <code>{niv['stop_loss']:.2f} €</code> ({niv['pct_sl']:+.2f}%)\n"
                            f"🧱 Suelo/Techo: <code>{niv['soporte']:.2f} €</code> / <code>{niv['techo']:.2f} €</code>\n"
                            f"🎯 Objetivo: <code>{niv['objetivo']:.2f} €</code> (Ratio <code>1:{niv['ratio']:.1f}</code>)\n"
                            f"📊 <i>{html.escape(alerta['motivo'])}</i>\n"
                            f"⏱️ <i>Operar y cerrar en temporalidad: <b>{INTERVALO_VELA}</b></i>\n"
                            f"<blockquote expandable>"
                            f"⚡ <b>Datos para Orden Límite en Trade Republic:</b>\n"
                            f"• <b>Operación:</b> {accion_tr} <code>{ticker}</code>\n"
                            f"• <b>Precio Límite:</b> <code>{niv['precio']:.2f} €</code>\n"
                            f"• <b>Stop Loss:</b> <code>{niv['stop_loss']:.2f} €</code>\n"
                            f"• <b>Objetivo (Take Profit):</b> <code>{niv['objetivo']:.2f} €</code>"
                            f"</blockquote>"
                        )
                        enviar_telegram(msg_html)

        except Exception as e:
            st.error(f"Error con {ticker}: {e}")

    alertas_detectadas_sesion.sort(key=lambda x: x["timestamp"], reverse=True)

    alertas_filtradas = alertas_detectadas_sesion
    if filtro_ticker_alertas:
        alertas_filtradas = [a for a in alertas_filtradas if a["ticker"] in filtro_ticker_alertas]

    if filtro_tipo_alertas == "🟢 Solo Compras":
        alertas_filtradas = [a for a in alertas_filtradas if a["tipo"] == "COMPRA"]
    elif filtro_tipo_alertas == "🔴 Solo Ventas":
        alertas_filtradas = [a for a in alertas_filtradas if a["tipo"] == "VENTA"]
    elif filtro_tipo_alertas == "🟡 Solo Momentum (RSI)":
        alertas_filtradas = [a for a in alertas_filtradas if a["tipo"] == "MOMENTUM"]

# Comparativa de alertas con parámetros por defecto
    alertas_defecto_count = 0
    for t_def, df_def in datos_por_ticker.items():
        v_def = df_def.tail(100) if "100 velas" in alcance_alertas else df_def
        off_def = len(df_def) - len(v_def)
        for idx_d in range(1, len(v_def)):
            if evaluar_vela(t_def, df_def, off_def + idx_d, PARAMS_ESTRATEGIA_DEFECTO):
                alertas_defecto_count += 1

    diff_alertas = len(alertas_detectadas_sesion) - alertas_defecto_count
    texto_diff = f"{diff_alertas:+d} vs recomendados ({alertas_defecto_count})"

    header_alertas_placeholder.subheader(
        f"🔔 Alertas Detectadas ({len(alertas_filtradas)} de {len(alertas_detectadas_sesion)} | {texto_diff})"
    )

    with placeholders["🔔 Alertas Detectadas"]:
        with st.expander("📈 Simular Rentabilidad de los Parámetros Actuales (Backtest con Comisiones)", expanded=False):
            c_bt1, c_bt2, c_bt3 = st.columns(3)
            cap_bt = float(PARAMS_ACTIVOS["capital_compra"])
            c_bt1.metric("Capital por operación (€)", f"{cap_bt:,.2f} €")
            com_bt = c_bt2.number_input("Comisión ida y vuelta (€)", min_value=0.0, value=2.0, step=0.5, key="bt_comision")
            plazo_min_dias = c_bt3.selectbox(
                "Franja temporal mínima (días)",
                options=[0, 15, 30],
                format_func=lambda x: "Sin mínimo (1ª VENTA)" if x == 0 else f"Mínimo {x} días",
                key="bt_plazo_min_dias",
                help="Ignora las señales de VENTA que lleguen antes de que pasen estos días desde la entrada."
            )
            if PARAMS_ACTIVOS.get("usar_sl_tp", True) and plazo_min_dias > 0:
                st.warning(
                    "⚠️ **Stop Loss / Take Profit están activos:** el SL/TP sigue cerrando operaciones antes "
                    f"de los {plazo_min_dias} días. Desmarca **Respetar Stop Loss y Take Profit** para probar "
                    f"las salidas por alerta VENTA tras {plazo_min_dias} días."
                )

            res_actual = simular_backtest_estrategia(datos_por_ticker, PARAMS_ACTIVOS, cap_bt, com_bt, plazo_min_dias)
            res_def = simular_backtest_estrategia(datos_por_ticker, PARAMS_ESTRATEGIA_DEFECTO, cap_bt, com_bt, plazo_min_dias)

            m_bt1, m_bt2, m_bt3, m_bt4 = st.columns(4)
            m_bt1.metric(
                "Operaciones Simuladas",
                f"{res_actual['total_ops']}",
                f"{res_actual['total_ops'] - res_def['total_ops']:+d} vs estándar"
            )
            m_bt2.metric(
                "Tasa de Acierto",
                f"{res_actual['win_rate']:.1f}%",
                f"{res_actual['win_rate'] - res_def['win_rate']:+.1f}% vs estándar"
            )
            m_bt3.metric(
                "Beneficio Neto Total",
                f"{res_actual['pnl_total']:+,.2f} €",
                f"{res_actual['pnl_total'] - res_def['pnl_total']:+,.2f} € vs estándar"
            )
            m_bt4.metric(
                "Media por Operación",
                f"{res_actual['beneficio_medio']:+,.2f} €"
            )

            st.markdown(
                f"""
                <div style="font-size: 16px; background-color: #1e2129; border-left: 4px solid #38bdf8;
                            padding: 10px 14px; border-radius: 6px; margin: 10px 0; color: #f0f2f6;">
                    📌 <b>Operaciones abiertas:</b> {res_actual['abiertas']} &nbsp;|&nbsp;
                    💼 <b>Capital paralizado:</b> {res_actual['capital_paralizado']:,.2f} € &nbsp;|&nbsp;
                    📊 <b>P&amp;L latente estimado:</b> {res_actual['pnl_abierto']:+,.2f} €
                </div>
                """,
                unsafe_allow_html=True
            )

            if res_actual["detalle"]:
                st.dataframe(pd.DataFrame(res_actual["detalle"]), use_container_width=True, hide_index=True)
            else:
                st.info("No hay operaciones de compra/momentum suficientes en este periodo con los filtros actuales.")
    if not alertas_filtradas:
        alertas_placeholder.info("Ningún activo cumple las condiciones con los parámetros actuales.")
    else:
        filas_html = []
        wrap_style = "white-space:normal;" if modo_movil else "white-space:nowrap;"
        for item in alertas_filtradas:
            texto_seguro = html.escape(item["texto"])
            niv_item = item.get("niveles", {})
            accion_web = "COMPRAR" if item["tipo"] in ("COMPRA", "MOMENTUM") else "VENDER"
            ficha_orden = ""
            if niv_item:
                ficha_orden = (
                    f'<details style="margin-top:6px; font-family:sans-serif; font-size:12px; color:#cbd5e1;">'
                    f'<summary style="cursor:pointer; color:#38bdf8; font-weight:600;">⚡ Ver datos para Orden Límite en Trade Republic</summary>'
                    f'<div style="background:#13161c; padding:8px 10px; border-radius:4px; margin-top:4px; border:1px solid #2d3343;">'
                    f'<b>Operación:</b> {accion_web} <code>{html.escape(item["ticker"])}</code> &nbsp;|&nbsp; '
                    f'<b>Límite:</b> <code>{niv_item["precio"]:.2f} €</code> &nbsp;|&nbsp; '
                    f'<b>Stop Loss:</b> <code>{niv_item["stop_loss"]:.2f} €</code> &nbsp;|&nbsp; '
                    f'<b>Objetivo:</b> <code>{niv_item["objetivo"]:.2f} €</code>'
                    f'</div></details>'
                )

            filas_html.append(
                f'<div style="background-color:#1e2129; border-left:4px solid {item["color"]}; '
                f'padding:8px 12px; margin-bottom:6px; border-radius:4px; '
                f'font-family:monospace; font-size:12.5px; color:#f0f2f6; {wrap_style}">'
                f'{texto_seguro}{ficha_orden}</div>'
            )

        caja_scroll_html = (
            '<div style="max-height: 290px; overflow-y: auto; overflow-x: auto; '
            'padding: 10px; border: 1px solid #31333f; border-radius: 8px; background-color: #0e1117;">'
            + "".join(filas_html)
            + '</div>'
        )
        alertas_placeholder.markdown(caja_scroll_html, unsafe_allow_html=True)

    if resumen_mercado:
        df_resumen = pd.DataFrame(resumen_mercado)
        col_ema_nombre = f"EMA {PARAMS_ACTIVOS['ema_periodo']}"
        cols_visibles = ["Activo", "Precio (€)", col_ema_nombre, "Suelo 20v", "Techo 20v", "Stop Loss", "RSI (14)"] if modo_movil else [
            "Activo", "Precio (€)", col_ema_nombre, "Suelo 20v", "Techo 20v", "Stop Loss", "RSI (14)", "BB Inf", "BB Sup"
        ]
        evento_tabla = tabla_placeholder.dataframe(
            df_resumen[cols_visibles],
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="tabla_mercado_interactiva"
        )

        filas_seleccionadas = evento_tabla.selection.rows
        if filas_seleccionadas:
            indice_fila = filas_seleccionadas[0]
            if 0 <= indice_fila < len(df_resumen):
                ticker_clicado = df_resumen.iloc[indice_fila]["Ticker"]
                if st.session_state.ticker_seleccionado_grafico != ticker_clicado:
                    st.session_state.ticker_seleccionado_grafico = ticker_clicado
                    st.rerun()

    if avisos_datos:
        avisos_tabla_placeholder.warning(
            "**Activos omitidos de la tabla:**\n\n" + "\n\n".join(avisos_datos)
        )
    else:
        avisos_tabla_placeholder.empty()

    ticker_actual = st.session_state.ticker_seleccionado_grafico
    if ticker_actual in datos_por_ticker:
        df_graf = datos_por_ticker[ticker_actual]
        niveles_auto = calcular_niveles_operativos(df_graf, -1, "COMPRA", float(PARAMS_ACTIVOS["ratio_objetivo"]))

        with panel_metricas_placeholder.container():
            if modo_movil:
                m1, m2 = st.columns(2)
                m3, m4 = st.columns(2)
            else:
                m1, m2, m3, m4 = st.columns(4)

            m1.metric("💵 Precio Actual", f"{niveles_auto['precio']:.2f} €")
            m2.metric(
                "🛡️ Stop Loss (Suelo)",
                f"{niveles_auto['stop_loss']:.2f} €",
                f"{niveles_auto['pct_sl']:+.2f}%",
                delta_color="inverse"
            )
            m3.metric(
                "🎯 Objetivo (Techo)",
                f"{niveles_auto['objetivo']:.2f} €",
                f"{niveles_auto['pct_tp']:+.2f}%"
            )
            m4.metric(
                "⚖️ Ratio Riesgo/Benef.",
                f"1 : {niveles_auto['ratio']:.1f}",
                "Óptimo ✅" if niveles_auto["ratio"] >= 1.8 else "Ajustado ⚠️"
            )

        fig = construir_grafico(
            ticker_actual,
            df_graf.tail(100),
            PARAMS_ACTIVOS,
            mostrar_bollinger,
            mostrar_rsi,
            mostrar_volumen,
            mostrar_senales,
            mostrar_niveles_auto,
            niveles_auto,
            suelo_man_input,
            techo_man_input,
            modo_movil,
            modo_dedicado=False
        )
        config_plotly = {
            "displayModeBar": True,
            "scrollZoom": not modo_movil,
            "modeBarButtonsToAdd": ["drawline", "drawrect", "eraseshape"]
        }
        grafico_placeholder.plotly_chart(fig, use_container_width=True, config=config_plotly)

        niveles_man_ded = st.session_state.niveles_manuales.get(ticker_actual, {"suelo": 0.0, "techo": 0.0})
        fig_dedicada = construir_grafico(
            ticker_actual,
            df_graf.tail(num_velas_ver),
            PARAMS_ACTIVOS,
            mostrar_bollinger,
            True,
            True,
            mostrar_senales,
            mostrar_niveles_auto,
            niveles_auto,
            float(niveles_man_ded.get("suelo", 0.0)),
            float(niveles_man_ded.get("techo", 0.0)),
            modo_movil,
            modo_dedicado=True
        )
        config_dedicada = {
            "displayModeBar": True,
            "scrollZoom": True,
            "displaylogo": False,
            "modeBarButtonsToRemove": ["lasso2d", "select2d"]
        }
        grafico_dedicado_placeholder.plotly_chart(fig_dedicada, use_container_width=True, config=config_dedicada)


if ejecutar:
    while ejecutar:
        procesar_y_actualizar(enviar_notificaciones_externas=True)
        time.sleep(ESPERA_SEGUNDOS)
else:
    procesar_y_actualizar(enviar_notificaciones_externas=False)


# ==============================================================================
# MÓDULO DE REGISTRO DE OPERACIONES Y CONTABILIDAD POR USUARIO (EN PESTAÑA 1)
# ==============================================================================
with tab_principal:
    st.divider()
    st.header("📒 Registro de Transacciones y Balance por Usuario")

    USUARIOS = ["Usuario 1", "Usuario 2", "Pruebas"]

    def cargar_operaciones():
        if os.path.exists(ARCHIVO_OPS):
            try:
                with open(ARCHIVO_OPS, "r", encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return []
        return []

    def guardar_operaciones(lista_ops):
        with open(ARCHIVO_OPS, "w", encoding="utf-8") as f:
            json.dump(lista_ops, f, indent=2, ensure_ascii=False)
        subir_a_github(ARCHIVO_OPS, "Actualizar operaciones desde Streamlit")

    if "operaciones" not in st.session_state:
        st.session_state.operaciones = cargar_operaciones()

    col_form, col_sync = st.columns([2, 1]) if not modo_movil else (st.container(), st.container())

    with col_form:
        st.subheader("➕ Registrar nueva transacción")
        modo_registro = st.radio(
            "Introducir operación por:",
            ["💶 Dinero aportado / recibido (€)", "📦 Cantidad de títulos"],
            horizontal=True,
            key="modo_registro_op"
        )

        with st.form("form_nueva_operacion", clear_on_submit=True):
            if modo_movil:
                usuario_op = st.selectbox("Usuario", USUARIOS)
                tipo_op = st.selectbox("Tipo", ["COMPRA", "VENTA"])
                fecha_op = st.date_input("Fecha")
                ticker_op = st.text_input("Ticker (ej. EUNL.DE)", placeholder="EUNL.DE").strip().upper()
                if modo_registro == "💶 Dinero aportado / recibido (€)":
                    importe_op = st.number_input("Importe sin comisión (€)", min_value=0.01, value=500.0, step=50.0, format="%.2f")
                else:
                    cantidad_op = st.number_input("Cantidad / Títulos", min_value=0.000001, value=1.0, step=0.1, format="%.6f")
                precio_op = st.number_input("Precio del activo (€)", min_value=0.0001, value=100.0, step=0.5, format="%.4f")
                comision_op = st.number_input("Comisión (€)", min_value=0.0, value=1.0, step=0.5, format="%.2f")
            else:
                c1, c2, c3 = st.columns(3)
                usuario_op = c1.selectbox("Usuario", USUARIOS)
                tipo_op = c2.selectbox("Tipo", ["COMPRA", "VENTA"])
                fecha_op = c3.date_input("Fecha")

                c4, c5, c6, c7 = st.columns(4)
                ticker_op = c4.text_input("Ticker (ej. EUNL.DE)", placeholder="EUNL.DE").strip().upper()
                if modo_registro == "💶 Dinero aportado / recibido (€)":
                    importe_op = c5.number_input("Importe sin comisión (€)", min_value=0.01, value=500.0, step=50.0, format="%.2f")
                else:
                    cantidad_op = c5.number_input("Cantidad / Títulos", min_value=0.000001, value=1.0, step=0.1, format="%.6f")
                precio_op = c6.number_input("Precio del activo (€)", min_value=0.0001, value=100.0, step=0.5, format="%.4f")
                comision_op = c7.number_input("Comisión (€)", min_value=0.0, value=1.0, step=0.5, format="%.2f")

            nota_op = st.text_input("Nota opcional (ej. Señal RSI, aportación mensual...)")
            enviado = st.form_submit_button("💾 Guardar transacción", use_container_width=True)

            if enviado:
                if not ticker_op:
                    st.error("Debes indicar el Ticker del activo (por ejemplo: EUNL.DE, APC.DE o BTC-EUR).")
                else:
                    if modo_registro == "💶 Dinero aportado / recibido (€)":
                        titulos_finales = float(importe_op) / float(precio_op)
                    else:
                        titulos_finales = float(cantidad_op)

                    nuevo_id = max([op.get("id", 0) for op in st.session_state.operaciones], default=0) + 1
                    nueva = {
                        "id": nuevo_id,
                        "fecha": str(fecha_op),
                        "usuario": usuario_op,
                        "tipo": tipo_op,
                        "ticker": ticker_op,
                        "cantidad": round(titulos_finales, 6),
                        "precio": float(precio_op),
                        "comision": float(comision_op),
                        "nota": nota_op
                    }
                    st.session_state.operaciones.append(nueva)
                    guardar_operaciones(st.session_state.operaciones)
                    st.success(
                        f"Operación de {tipo_op} registrada para **{usuario_op}**: "
                        f"`{titulos_finales:.6f}` títulos de **{ticker_op}** a `{precio_op:.2f} €` "
                        f"(Importe: `{titulos_finales * precio_op:.2f} €`)."
                    )

    with col_sync:
        st.subheader("☁️ Copia de seguridad")
        st.caption("Descarga o restaura el historial de operaciones.")
        json_ops_str = json.dumps(st.session_state.operaciones, indent=2, ensure_ascii=False)
        st.download_button(
            label="⬇️ Descargar operaciones (.json)",
            data=json_ops_str,
            file_name="operaciones_usuarios.json",
            mime="application/json",
            use_container_width=True
        )
        archivo_subido = st.file_uploader("⬆️ Restaurar operaciones (.json)", type=["json"], key="upload_ops")
        if archivo_subido is not None:
            try:
                datos_restaurados = json.load(archivo_subido)
                if isinstance(datos_restaurados, list):
                    st.session_state.operaciones = datos_restaurados
                    guardar_operaciones(datos_restaurados)
                    st.success("Historial restaurado correctamente.")
            except Exception as e:
                st.error(f"Archivo inválido: {e}")

    if st.session_state.operaciones:
        df_ops = pd.DataFrame(st.session_state.operaciones)

        tickers_unicos = df_ops["ticker"].unique().tolist()
        precios_actuales = {}
        for t in tickers_unicos:
            try:
                hist = yf.Ticker(t).history(period="5d")
                if not hist.empty:
                    precios_actuales[t] = float(hist["Close"].iloc[-1])
            except Exception:
                pass

        resumen_usuarios = []
        for u in USUARIOS:
            ops_u = df_ops[df_ops["usuario"] == u]
            realizado = 0.0
            latente = 0.0
            invertido_actual = 0.0

            for t in ops_u["ticker"].unique():
                ops_t = ops_u[ops_u["ticker"] == t]
                titulos = 0.0
                coste_total = 0.0

                for _, row in ops_t.iterrows():
                    cant = float(row["cantidad"])
                    prec = float(row["precio"])
                    com = float(row["comision"])
                    if row["tipo"] == "COMPRA":
                        coste_total += (cant * prec) + com
                        titulos += cant
                    elif row["tipo"] == "VENTA":
                        if titulos > 0:
                            precio_medio = coste_total / titulos
                            ingreso_neto = (cant * prec) - com
                            realizado += ingreso_neto - (cant * precio_medio)
                            coste_total -= cant * precio_medio
                            titulos = max(0.0, titulos - cant)
                        else:
                            realizado += (cant * prec) - com

                if titulos > 0 and t in precios_actuales:
                    valor_mercado = titulos * precios_actuales[t]
                    latente += valor_mercado - coste_total
                    invertido_actual += coste_total

            resumen_usuarios.append({
                "Usuario": u,
                "Operaciones": len(ops_u),
                "Capital Invertido (€)": round(invertido_actual, 2),
                "P&L Realizado (€)": round(realizado, 2),
                "P&L Abierto (€)": round(latente, 2),
                "Balance Total (€)": round(realizado + latente, 2)
            })

        st.subheader("📊 Resumen de Resultados por Perfil")
        df_resumen_u = pd.DataFrame(resumen_usuarios)
        st.dataframe(df_resumen_u, use_container_width=True, hide_index=True)

        st.subheader("🏛️ Estimación Fiscal Anual (IRPF España - Compensación de Pérdidas y Ganancias)")
        df_ops["anio"] = pd.to_datetime(df_ops["fecha"]).dt.year
        anios_disponibles = sorted(df_ops["anio"].unique().tolist(), reverse=True)
        anio_fiscal = st.selectbox("Selecciona el ejercicio fiscal:", anios_disponibles, index=0)

        resumen_fiscal = []
        for u in USUARIOS:
            ops_u = df_ops[df_ops["usuario"] == u].sort_values(by=["fecha", "id"])
            ganancias_anio = 0.0
            perdidas_anio = 0.0

            for t in ops_u["ticker"].unique():
                ops_t = ops_u[ops_u["ticker"] == t]
                lotes_compra = []

                for _, row in ops_t.iterrows():
                    cant = float(row["cantidad"])
                    prec = float(row["precio"])
                    com = float(row["comision"])
                    anio_op = int(row["anio"])

                    if row["tipo"] == "COMPRA":
                        coste_unit = ((cant * prec) + com) / cant if cant > 0 else 0.0
                        lotes_compra.append([cant, coste_unit])
                    elif row["tipo"] == "VENTA":
                        ingreso_neto = (cant * prec) - com
                        coste_adquisicion_venta = 0.0
                        pendiente = cant

                        while pendiente > 1e-9 and lotes_compra:
                            lote = lotes_compra[0]
                            usado = min(pendiente, lote[0])
                            coste_adquisicion_venta += usado * lote[1]
                            lote[0] -= usado
                            pendiente -= usado
                            if lote[0] <= 1e-9:
                                lotes_compra.pop(0)

                        resultado_venta = ingreso_neto - coste_adquisicion_venta
                        if anio_op == anio_fiscal:
                            if resultado_venta >= 0:
                                ganancias_anio += resultado_venta
                            else:
                                perdidas_anio += resultado_venta

            neto_fiscal = ganancias_anio + perdidas_anio
            irpf_estimado, tipo_med = calcular_irpf_espana(neto_fiscal)

            resumen_fiscal.append({
                "Usuario": u,
                "Ejercicio": str(anio_fiscal),
                "Ganancias Brutas (€)": round(ganancias_anio, 2),
                "Pérdidas Compensables (€)": round(perdidas_anio, 2),
                "Saldo Neto Anual (€)": round(neto_fiscal, 2),
                "IRPF Estimado (€)": round(irpf_estimado, 2),
                "Tipo Efectivo (%)": f"{tipo_med:.2f}%"
            })

        st.dataframe(pd.DataFrame(resumen_fiscal), use_container_width=True, hide_index=True)

        st.subheader("📜 Historial Detallado de Transacciones")
        filtro_u = st.multiselect("Filtrar historial por usuario:", USUARIOS, default=USUARIOS)
        df_filtrado = df_ops[df_ops["usuario"].isin(filtro_u)].copy()
        df_filtrado["Total (€)"] = df_filtrado.apply(
            lambda r: round((r["cantidad"] * r["precio"]) + r["comision"], 2)
            if r["tipo"] == "COMPRA"
            else round((r["cantidad"] * r["precio"]) - r["comision"], 2),
            axis=1
        )
        st.dataframe(
            df_filtrado[["id", "fecha", "usuario", "tipo", "ticker", "cantidad", "precio", "comision", "Total (€)", "nota"]],
            use_container_width=True,
            hide_index=True
        )

        with st.expander("🗑️ Eliminar una operación errónea"):
            ids_disponibles = df_ops["id"].tolist()
            id_borrar = st.selectbox("Selecciona el ID de la operación a eliminar:", ids_disponibles)
            if st.button("Eliminar operación seleccionada"):
                st.session_state.operaciones = [op for op in st.session_state.operaciones if op["id"] != id_borrar]
                guardar_operaciones(st.session_state.operaciones)
                st.rerun()
    else:
        st.info("Aún no hay transacciones registradas. Usa el formulario superior para añadir la primera compra o venta.")
