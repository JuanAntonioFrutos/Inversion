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


# ==================
# ACTUALIZAR GITHUB
# ==================
def subir_a_github(nombre_archivo, mensaje_commit="Actualización automática desde Streamlit"):
    token = st.secrets.get("GITHUB_TOKEN", "").strip()
    if not token:
        st.warning("⚠️ Falta GITHUB_TOKEN en Secrets; guardado solo en local.")
        return False

    repo = "JuanAntonioFrutos/Inversion"
    url = f"https://api.github.com/repos/{repo}/contents/{nombre_archivo}"
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json"
    }

    try:
        # 1. Obtener el SHA actual del archivo en GitHub (necesario para sobrescribirlo)
        resp_get = requests.get(url, headers=headers, timeout=10)
        sha = resp_get.json().get("sha") if resp_get.status_code == 200 else None

        # 2. Leer el archivo local recién guardado y codificarlo en Base64
        with open(nombre_archivo, "rb") as f:
            contenido_b64 = base64.b64encode(f.read()).decode("utf-8")

        datos = {
            "message": mensaje_commit,
            "content": contenido_b64,
            "branch": "main"
        }
        if sha:
            datos["sha"] = sha

        # 3. Subir el cambio a GitHub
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
# CONFIGURACIÓN DE LA PÁGINA Y PERSISTENCIA
# ==========================================
st.set_page_config(page_title="Monitor Trade Republic - Alertas Técnicas", page_icon="📈", layout="wide")
st.title("📈 Monitor de Alertas Técnicas (Entorno Trade Republic - EUR)")

DIRECTORIO_BASE = os.path.dirname(os.path.abspath(__file__))
ARCHIVO_CARTERA = os.path.join(DIRECTORIO_BASE, "cartera_guardada.json")

# Catálogo base de activos populares en Trade Republic (EUR)
CATALOGO_TRADE_REPUBLIC = {
    # ETFs más populares en Trade Republic
    "EUNL.DE (iShares Core MSCI World EUR)": "EUNL.DE",
    "SXR8.DE (iShares Core S&P 500 EUR)": "SXR8.DE",
    "SXRV.DE (iShares Nasdaq 100 EUR)": "SXRV.DE",
    "IS3N.DE (iShares Core MSCI EM IMI)": "IS3N.DE",
    "VWCE.DE (Vanguard FTSE All-World EUR)": "VWCE.DE",
    "EXSA.DE (iShares STOXX Europe 600)": "EXSA.DE",
    # Acciones EE.UU. cotizadas en EUR en Alemania (XETRA/L&S)
    "APC.DE (Apple Inc. - EUR)": "APC.DE",
    "MSF.DE (Microsoft Corp. - EUR)": "MSF.DE",
    "NVD.DE (Nvidia Corp. - EUR)": "NVD.DE",
    "TL0.DE (Tesla Inc. - EUR)": "TL0.DE",
    "AMZ.DE (Amazon.com - EUR)": "AMZ.DE",
    "ABEA.DE (Alphabet / Google - EUR)": "ABEA.DE",
    "FB2A.DE (Meta Platforms - EUR)": "FB2A.DE",
    "NFC.DE (Netflix Inc. - EUR)": "NFC.DE",
    "AMD.DE (AMD - EUR)": "AMD.DE",
    "CCC3.DE (Coca-Cola - EUR)": "CCC3.DE",
    # Acciones Europeas / Alemanas / Españolas
    "SAP.DE (SAP SE)": "SAP.DE",
    "SIE.DE (Siemens AG)": "SIE.DE",
    "ALV.DE (Allianz SE)": "ALV.DE",
    "DTE.DE (Deutsche Telekom)": "DTE.DE",
    "ASML.AS (ASML Holding)": "ASML.AS",
    "MC.PA (LVMH)": "MC.PA",
    "SAN.MC (Banco Santander)": "SAN.MC",
    "BBVA.MC (BBVA)": "BBVA.MC",
    "ITX.MC (Inditex)": "ITX.MC",
    "IBE.MC (Iberdrola)": "IBE.MC",
    # Criptomonedas en Euros
    "BTC-EUR (Bitcoin EUR)": "BTC-EUR",
    "ETH-EUR (Ethereum EUR)": "ETH-EUR",
    "SOL-EUR (Solana EUR)": "SOL-EUR",
    "XRP-EUR (Ripple EUR)": "XRP-EUR",
    "ADA-EUR (Cardano EUR)": "ADA-EUR",
    "DOT-EUR (Polkadot EUR)": "DOT-EUR",
}

OPCIONES_BLOQUES = [
    "🔔 Alertas Detectadas",
    "📊 Resumen Técnico",
    "📉 Gráfica Técnica"
]

SELECCION_POR_DEFECTO = [
    "EUNL.DE (iShares Core MSCI World EUR)",
    "APC.DE (Apple Inc. - EUR)",
    "NVD.DE (Nvidia Corp. - EUR)",
    "TL0.DE (Tesla Inc. - EUR)",
    "BTC-EUR (Bitcoin EUR)"
]


def generar_json_cartera() -> str:
    """Serializa la cartera actual a una cadena JSON formateada."""
    datos = {
        "tickers_personalizados": st.session_state.tickers_personalizados,
        "seleccion_activa": st.session_state.seleccion_activa
    }
    return json.dumps(datos, ensure_ascii=False, indent=2)


def cargar_cartera_desde_disco() -> tuple[dict, list]:
    """Carga los activos personalizados y la selección guardada desde JSON."""
    if os.path.exists(ARCHIVO_CARTERA):
        try:
            with open(ARCHIVO_CARTERA, "r", encoding="utf-8") as f:
                datos = json.load(f)
                personalizados = datos.get("tickers_personalizados", {})
                seleccionados = datos.get("seleccion_activa", SELECCION_POR_DEFECTO)
                return personalizados, seleccionados
        except Exception:
            pass
    return {}, list(SELECCION_POR_DEFECTO)


def guardar_cartera_en_disco():
    """Guarda automáticamente los activos personalizados y la lista vigilada en JSON y los sube a GitHub."""
    try:
        with open(ARCHIVO_CARTERA, "w", encoding="utf-8") as f:
            f.write(generar_json_cartera())
        subir_a_github(os.path.basename(ARCHIVO_CARTERA), "Actualizar cartera desde Streamlit")
    except Exception as e:
        st.sidebar.error(f"No se pudo guardar la cartera: {e}")


# ==========================================
# INICIALIZACIÓN SEGURA DEL ESTADO DE SESIÓN
# ==========================================
if "cartera_cargada" not in st.session_state:
    pers_guardados, sel_guardada = cargar_cartera_desde_disco()
    st.session_state.tickers_personalizados = pers_guardados
    st.session_state.seleccion_activa = sel_guardada
    st.session_state.cartera_cargada = True

if "telegram_enviados_ids" not in st.session_state:
    st.session_state.telegram_enviados_ids = set()

if "ticker_seleccionado_grafico" not in st.session_state:
    st.session_state.ticker_seleccionado_grafico = None


def obtener_catalogo_actual() -> dict:
    return {**CATALOGO_TRADE_REPUBLIC, **st.session_state.tickers_personalizados}


def agregar_activo_a_cartera(etiqueta: str, simbolo: str):
    """Guarda el activo en el catálogo, lo marca como vigilado y persiste en disco."""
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
    """Convierte un ISIN oficial en los tickers europeos exactos (XETRA .DE, Ámsterdam .AS, etc.)."""
    url = "https://api.openfigi.com/v3/mapping"
    mapa_bolsas = {
        "GY": ".DE",  # XETRA (Alemania - Referencia Trade Republic)
        "GF": ".F",   # Frankfurt
        "NA": ".AS",  # Ámsterdam (Euronext)
        "SM": ".MC",  # Madrid
        "FP": ".PA",  # París
        "IM": ".MI",  # Milán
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
    """Busca por nombre, ticker o ISIN usando OpenFIGI + Yahoo Finance."""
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
# PANEL LATERAL (BUSCADOR, CARTERA, DISEÑO Y CONTROLES)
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
    st.header("⚙️ Cartera y Parámetros")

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

    with st.expander("💾 Exportar / Importar Cartera (.json)"):
        st.download_button(
            label="⬇️ Guardar / Descargar cartera (.json)",
            data=generar_json_cartera(),
            file_name="cartera_trade_republic.json",
            mime="application/json",
            use_container_width=True
        )
        if st.sidebar.button("☁️ Guardar y subir cartera a GitHub", use_container_width=True):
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
                    if isinstance(pers_imp, dict) and isinstance(sel_imp, list):
                        st.session_state.tickers_personalizados = pers_imp
                        st.session_state.seleccion_activa = sel_imp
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

    INTERVALO_VELA = st.selectbox("Temporalidad de vela", ["5m", "15m", "1h", "1d"], index=1)
    ESPERA_SEGUNDOS = st.number_input("Frecuencia de revisión (segundos)", min_value=30, max_value=3600, value=300, step=30)

    st.divider()
    st.subheader("🎨 Orden de Paneles en Pantalla")
    pos_1 = st.selectbox("1ª Posición (Arriba)", OPCIONES_BLOQUES, index=0)
    opciones_restantes_2 = [b for b in OPCIONES_BLOQUES if b != pos_1]
    pos_2 = st.selectbox("2ª Posición (Centro)", opciones_restantes_2, index=0)
    pos_3 = [b for b in OPCIONES_BLOQUES if b not in (pos_1, pos_2)][0]
    st.caption(f"**3ª Posición (Abajo):** {pos_3}")

    orden_paneles = [pos_1, pos_2, pos_3]

    st.divider()
    st.subheader("🎯 Filtro de Estrategia")
    alcance_alertas = st.selectbox(
        "Historial a escanear para alertas",
        ["Todo el periodo descargado (máx. alertas)", "Últimas 100 velas (misma vista gráfico)"],
        index=0
    )
    confirmar_bb_media = st.checkbox(
        "Exigir precio > Banda Media de Bollinger en Alerta Momentum (RSI 50)",
        value=True,
        help="Si está marcada, la alerta RSI 50 solo saltará si el precio además cotiza por encima de la media móvil de 20 sesiones (SMA 20)."
    )
    incluir_momentum_en_lista = st.checkbox(
        "Incluir alertas Momentum (RSI 50) en historial y gráfico",
        value=True
    )

    st.divider()
    st.subheader("📊 Capas del Gráfico")
    mostrar_bollinger = st.checkbox("Mostrar Bandas de Bollinger", value=True)
    mostrar_rsi = st.checkbox("Mostrar RSI (Niveles 30 y 50)", value=True)
    mostrar_volumen = st.checkbox("Mostrar Volúmenes Compra/Venta", value=True)
    mostrar_senales = st.checkbox("Marcar Señales Compra/Momentum/Venta en Gráfico", value=True)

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
            try:
                resp = requests.post(
                    url_prueba,
                    json={
                        "chat_id": TELEGRAM_CHAT_ID,
                        "text": "✅ Conexión exitosa: Tu Monitor Trade Republic en Streamlit está conectado a Telegram."
                    },
                    timeout=10
                )
                if resp.status_code == 200:
                    st.success("¡Mensaje enviado! Revisa tu Telegram.")
                else:
                    st.error(f"Error de Telegram ({resp.status_code}): {resp.json().get('description', 'Revisa Token o Chat ID')}")
            except Exception as e:
                st.error(f"Error de red: {e}")
        else:
            st.warning("Falta el Bot Token o el Chat ID.")

    ejecutar = st.toggle("🟢 Activar Monitor en Tiempo Real", value=False)

# ==========================================
# DESPLEGABLE EDUCATIVO Y DINÁMICO DE ESTRATEGIA
# ==========================================
def renderizar_guia_estrategia(exigir_bb_media: bool, ver_momentum: bool, intervalo: str):
    with st.expander("📖 Guía de Estrategia, Indicadores y Cómo Afectan tus Filtros Activos", expanded=False):
        col_ind, col_reglas = st.columns([1.15, 1])

        with col_ind:
            st.markdown("### 📐 ¿Qué mide cada indicador del sistema?")
            st.markdown(
                """
                * **Bandas de Bollinger (20 periodos, ±2 desviaciones):** Son un canal dinámico de volatilidad alrededor de la media móvil de las últimas 20 velas (**BB Media / SMA 20**):
                  * **BB Inferior:** Marca el límite estadístico bajo (el precio ha caído con fuerza respecto a su media reciente).
                  * **BB Media (SMA 20):** Es la línea central de equilibrio. Cuando el precio la supera, indica recuperación de tendencia a corto plazo.
                  * **BB Superior:** Marca el límite estadístico alto (el precio está muy estirado al alza).
                * **RSI de 14 periodos (Índice de Fuerza Relativa):** Mide de `0` a `100` la velocidad y fuerza de los movimientos del precio:
                  * **Zona ≤ 30 (Sobreventa extrema):** El activo ha sufrido ventas muy rápidas; aumenta la probabilidad de rebote técnico *(nota: el número `20` de los parámetros corresponde a las **20 sesiones** de Bollinger y volumen, mientras que el suelo de sobreventa del RSI es **30**)*.
                  * **Nivel 50 (Frontera de Momentum):** Divide el territorio bajista (`< 50`) del alcista (`> 50`). Cruzar `50` hacia arriba confirma que los compradores toman el control.
                  * **Zona ≥ 70 (Sobrecompra):** El precio sube con mucha inercia; por encima de `50` junto a la banda superior avisa de posible agotamiento.
                * **Volumen (Compra vs. Venta y Media 20):** Es el **detector de mentiras** del gráfico. El sistema exige que el **Volumen Total supere su media de las últimas 20 velas** para validar las señales de Compra y Venta.
                """
            )

        with col_reglas:
            st.markdown("### ⚙️ Cómo funciona tu estrategia según tus casillas")

            st.success(
                "**1. 🟢 Alerta de COMPRA (`▲` Verde) — SIEMPRE ACTIVA**\n"
                "- **Condición:** Precio $\le$ **BB Inferior** + **RSI** $\le 30$ + **Volumen** $>$ Media 20.\n"
                "- **Objetivo:** Detectar capitulaciones vendedoras con alto volumen justo en el suelo estadístico."
            )

            if not ver_momentum:
                st.warning(
                    "**2. 🟡 Alerta MOMENTUM (`◆` Amarillo) — DESACTIVADA**\n"
                    "- Has desmarcado *«Incluir alertas Momentum (RSI 50)»*.\n"
                    "- No se mostrarán ni en el historial ni en el gráfico; solo verás compras y ventas extremas."
                )
            else:
                if exigir_bb_media:
                    st.info(
                        "**2. 🟡 Alerta MOMENTUM (`◆` Amarillo) — MODO CONSERVADOR**\n"
                        "- **Condición:** El **RSI** cruza de $<50$ a $\ge 50$ **Y ADEMÁS** el Precio $>$ **BB Media (SMA 20)**.\n"
                        "- **Efecto práctico:** Filtra falsos amagos cuando el precio aún sigue por debajo de su media móvil."
                    )
                else:
                    st.warning(
                        "**2. 🟡 Alerta MOMENTUM (`◆` Amarillo) — MODO TEMPRANO**\n"
                        "- **Condición:** Basta con que el **RSI** cruce de $<50$ a $\ge 50$, aunque el precio siga por debajo de la **BB Media**.\n"
                        "- **Efecto práctico:** Avisa antes del giro alcista, pero genera más señales."
                    )

            st.error(
                "**3. 🔴 Alerta de VENTA (`▼` Rojo) — SIEMPRE ACTIVA**\n"
                "- **Condición:** Precio $\ge$ **BB Superior** + **RSI** $> 50$ + **Volumen** $>$ Media 20.\n"
                "- **Objetivo:** Avisar cuando el precio alcanza el techo estadístico con fuerte actividad para asegurar ganancias."
            )

            st.caption(f"⏱️ **Temporalidad actual (`{intervalo}`):** Todas las medias (20 velas) y el RSI (14 velas) se calculan sobre velas de `{intervalo}`.")


# ==========================================
# CÁLCULO DE INDICADORES Y SEÑALES HISTÓRICAS
# ==========================================
def calcular_indicadores(df: pd.DataFrame, exigir_bb_media: bool, ver_momentum: bool) -> pd.DataFrame:
    df["BB_Media"] = df["Close"].rolling(window=20).mean()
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

    volumen_alto = df["Volume"] > df["Vol_Media_20"]
    df["Senal_Compra"] = (df["RSI"] <= 30) & (df["Close"] <= df["BB_Inferior"]) & volumen_alto
    df["Senal_Venta"] = (df["Close"] >= df["BB_Superior"]) & (df["RSI"] > 50) & volumen_alto

    if ver_momentum:
        cruce_rsi_50 = (df["RSI"].shift(1) < 50) & (df["RSI"] >= 50)
        condicion_precio = (df["Close"] > df["BB_Media"]) if exigir_bb_media else True
        df["Senal_Momentum"] = cruce_rsi_50 & condicion_precio
    else:
        df["Senal_Momentum"] = False

    return df


# ==========================================
# MOTOR DE ESTRATEGIA CONSTANTE
# ==========================================
def evaluar_vela(ticker: str, fila_actual: pd.Series, fila_anterior: pd.Series, exigir_bb_media: bool, ver_momentum: bool) -> dict | None:
    precio = float(fila_actual["Close"])
    rsi_actual = float(fila_actual["RSI"])
    rsi_anterior = float(fila_anterior["RSI"])
    bb_inf = float(fila_actual["BB_Inferior"])
    bb_sup = float(fila_actual["BB_Superior"])
    bb_med = float(fila_actual["BB_Media"])
    vol_actual = float(fila_actual["Volume"])
    vol_medio = float(fila_actual["Vol_Media_20"])
    vol_compra = float(fila_actual["Vol_Compra"])
    vol_venta = float(fila_actual["Vol_Venta"])

    if pd.isna(rsi_actual) or pd.isna(bb_inf) or pd.isna(vol_medio):
        return None

    volumen_alto = vol_actual > vol_medio

    # 1. Señal de Compra
    if rsi_actual <= 30 and precio <= bb_inf and volumen_alto:
        return {
            "tipo": "COMPRA",
            "color": "#00e676",
            "mensaje": (
                f"🟢 COMPRA: {ticker}  |  "
                f"Precio: {precio:.2f} € (BB Inf: {bb_inf:.2f} €)  |  "
                f"RSI: {rsi_actual:.2f} (<= 30)  |  "
                f"Vol: {vol_actual:,.0f} > Media: {vol_medio:,.0f} (C: {vol_compra:,.0f} / V: {vol_venta:,.0f})"
            )
        }

    # 2. Alerta Momentum (RSI 50)
    if ver_momentum:
        cruce_rsi_50 = (rsi_anterior < 50 <= rsi_actual)
        condicion_precio = (precio > bb_med) if exigir_bb_media else True
        if cruce_rsi_50 and condicion_precio:
            filtro_texto = f"Precio {precio:.2f} € > BB Med {bb_med:.2f} €" if exigir_bb_media else f"BB Med: {bb_med:.2f} €"
            return {
                "tipo": "MOMENTUM",
                "color": "#ffd54f",
                "mensaje": (
                    f"🟡 MOMENTUM (RSI 50): {ticker}  |  "
                    f"{filtro_texto}  |  "
                    f"RSI: {rsi_anterior:.2f} -> {rsi_actual:.2f}  |  "
                    f"Vol C: {vol_compra:,.0f} / V: {vol_venta:,.0f}"
                )
            }

    # 3. Señal de Venta
    if precio >= bb_sup and rsi_actual > 50 and volumen_alto:
        return {
            "tipo": "VENTA",
            "color": "#ff5252",
            "mensaje": (
                f"🔴 VENTA: {ticker}  |  "
                f"Precio: {precio:.2f} € (BB Sup: {bb_sup:.2f} €)  |  "
                f"RSI: {rsi_actual:.2f} (> 50)  |  "
                f"Vol: {vol_actual:,.0f} > Media: {vol_medio:,.0f} (C: {vol_compra:,.0f} / V: {vol_venta:,.0f})"
            )
        }

    return None


# ==========================================
# GENERADOR DE GRÁFICOS INTERACTIVOS (PLOTLY)
# ==========================================
def construir_grafico(ticker: str, df: pd.DataFrame, ver_bb: bool, ver_rsi: bool, ver_vol: bool, ver_senales: bool) -> go.Figure:
    filas = 1 + int(ver_vol) + int(ver_rsi)
    alturas = [0.55]
    if ver_vol and ver_rsi:
        alturas = [0.50, 0.22, 0.28]
    elif ver_vol or ver_rsi:
        alturas = [0.68, 0.32]

    fig = make_subplots(
        rows=filas,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.04,
        row_heights=alturas
    )

    fig.add_trace(
        go.Candlestick(
            x=df.index,
            open=df["Open"],
            high=df["High"],
            low=df["Low"],
            close=df["Close"],
            name="Precio (EUR)",
            increasing_line_color="#26a69a",
            decreasing_line_color="#ef5350"
        ),
        row=1, col=1
    )

    if ver_bb:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Superior"],
            line=dict(color="rgba(33, 150, 243, 0.6)", width=1),
            name="BB Superior"
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Media"],
            line=dict(color="#ff9800", width=1.2, dash="dot"),
            name="BB Media (SMA 20)"
        ), row=1, col=1)

        fig.add_trace(go.Scatter(
            x=df.index, y=df["BB_Inferior"],
            line=dict(color="rgba(33, 150, 243, 0.6)", width=1),
            fill="tonexty",
            fillcolor="rgba(33, 150, 243, 0.08)",
            name="BB Inferior"
        ), row=1, col=1)

    if ver_senales:
        compras = df[df["Senal_Compra"]]
        momentums = df[df["Senal_Momentum"]]
        ventas = df[df["Senal_Venta"]]

        if not compras.empty:
            fig.add_trace(go.Scatter(
                x=compras.index,
                y=compras["Low"] * 0.996,
                mode="markers+text",
                marker=dict(symbol="triangle-up", size=14, color="#00e676", line=dict(width=1, color="black")),
                text=["COMPRA"] * len(compras),
                textposition="bottom center",
                textfont=dict(color="#00e676", size=10),
                name="Señal Compra"
            ), row=1, col=1)

        if not momentums.empty:
            fig.add_trace(go.Scatter(
                x=momentums.index,
                y=momentums["Low"] * 0.997,
                mode="markers+text",
                marker=dict(symbol="diamond", size=12, color="#ffd54f", line=dict(width=1, color="black")),
                text=["MOM"] * len(momentums),
                textposition="bottom center",
                textfont=dict(color="#ffd54f", size=9),
                name="Señal Momentum (RSI 50)"
            ), row=1, col=1)

        if not ventas.empty:
            fig.add_trace(go.Scatter(
                x=ventas.index,
                y=ventas["High"] * 1.004,
                mode="markers+text",
                marker=dict(symbol="triangle-down", size=14, color="#ff1744", line=dict(width=1, color="black")),
                text=["VENTA"] * len(ventas),
                textposition="top center",
                textfont=dict(color="#ff1744", size=10),
                name="Señal Venta"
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
            name="Media Vol (20)"
        ), row=fila_actual, col=1)

        fig.update_yaxes(title_text="Volumen", row=fila_actual, col=1)
        fila_actual += 1

    if ver_rsi:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["RSI"],
            line=dict(color="#ab47bc", width=1.8),
            name="RSI (14)"
        ), row=fila_actual, col=1)

        fig.add_hline(y=50, line_dash="dash", line_color="#ffa726", annotation_text="RSI 50", row=fila_actual, col=1)
        fig.add_hline(y=30, line_dash="dash", line_color="#26a69a", annotation_text="RSI 30", row=fila_actual, col=1)
        fig.add_hline(y=70, line_dash="dot", line_color="rgba(239, 83, 80, 0.5)", row=fila_actual, col=1)

        fig.update_yaxes(title_text="RSI", range=[0, 100], row=fila_actual, col=1)

    fig.update_layout(
        title=f"Análisis Técnico Trade Republic: {ticker} ({INTERVALO_VELA})",
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        height=650 if filas == 3 else 520,
        margin=dict(l=20, r=20, t=50, b=20),
        barmode="stack",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
    )
    fig.update_yaxes(title_text="Precio (€)", row=1, col=1)

    return fig


def enviar_telegram(mensaje: str):
    if TELEGRAM_TOKEN and TELEGRAM_CHAT_ID:
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        try:
            requests.post(url, json={"chat_id": TELEGRAM_CHAT_ID, "text": mensaje}, timeout=10)
        except Exception as e:
            st.error(f"Error enviando a Telegram: {e}")


# ==========================================
# INTERFAZ PRINCIPAL DINÁMICA (ANCHO COMPLETO Y ORDEN PERSONALIZABLE)
# ==========================================
renderizar_guia_estrategia(confirmar_bb_media, incluir_momentum_en_lista, INTERVALO_VELA)

if not seleccionados_etiquetas:
    st.warning("Selecciona al menos un activo en el menú lateral para comenzar.")
    st.stop()

placeholders = {}
for idx, nombre_bloque in enumerate(orden_paneles):
    if idx > 0:
        st.divider()
    placeholders[nombre_bloque] = st.container()

with placeholders["🔔 Alertas Detectadas"]:
    header_alertas_placeholder = st.empty()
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
            options=["Todas las señales", "🟢 Solo Compras", "🔴 Solo Ventas", "🟡 Solo Momentum (RSI 50)"],
            index=0
        )
    alertas_placeholder = st.empty()

with placeholders["📊 Resumen Técnico"]:
    st.subheader("📊 Resumen Técnico (Pincha en una fila o elige en la barra lateral)")
    tabla_placeholder = st.empty()

with placeholders["📉 Gráfica Técnica"]:
    st.subheader("📉 Gráfica Técnica del Activo")
    grafico_placeholder = st.empty()


# ==========================================
# PROCESAMIENTO DE DATOS Y ACTUALIZACIÓN
# ==========================================
def procesar_y_actualizar(enviar_notificaciones_externas: bool):
    resumen_mercado = []
    datos_por_ticker = {}
    alertas_detectadas_sesion = []
    periodo = "60d" if INTERVALO_VELA == "1d" else "7d"

    for ticker in TICKERS:
        try:
            datos = yf.download(ticker, period=periodo, interval=INTERVALO_VELA, progress=False)
            if isinstance(datos.columns, pd.MultiIndex):
                datos.columns = datos.columns.get_level_values(0)

            if datos.empty or len(datos) < 22:
                continue

            df_ind = calcular_indicadores(datos, confirmar_bb_media, incluir_momentum_en_lista)
            ultima = df_ind.iloc[-1]
            datos_por_ticker[ticker] = df_ind

            resumen_mercado.append({
                "Ticker": ticker,
                "Precio (€)": round(float(ultima["Close"]), 2),
                "BB Inf": round(float(ultima["BB_Inferior"]), 2),
                "BB Media": round(float(ultima["BB_Media"]), 2),
                "BB Sup": round(float(ultima["BB_Superior"]), 2),
                "RSI (14)": round(float(ultima["RSI"]), 2),
                "Vol Compra": int(ultima["Vol_Compra"]),
                "Vol Venta": int(ultima["Vol_Venta"]),
            })

            if "100 velas" in alcance_alertas:
                ventana_escaneo = df_ind.tail(100)
            else:
                ventana_escaneo = df_ind

            for i in range(1, len(ventana_escaneo)):
                vela_act = ventana_escaneo.iloc[i]
                vela_ant = ventana_escaneo.iloc[i - 1]
                timestamp_vela = ventana_escaneo.index[i]

                alerta = evaluar_vela(
                    ticker,
                    vela_act,
                    vela_ant,
                    confirmar_bb_media,
                    incluir_momentum_en_lista
                )
                if alerta:
                    hora_vela = timestamp_vela.strftime("%d/%m/%Y %H:%M")
                    texto_alerta = f"[{hora_vela}]  {alerta['mensaje']}"
                    alertas_detectadas_sesion.append({
                        "timestamp": timestamp_vela,
                        "ticker": ticker,
                        "tipo": alerta["tipo"],
                        "texto": texto_alerta,
                        "color": alerta["color"]
                    })

                    id_tg = f"{ticker}_{str(timestamp_vela)}_{confirmar_bb_media}"
                    if enviar_notificaciones_externas and i == len(ventana_escaneo) - 1 and id_tg not in st.session_state.telegram_enviados_ids:
                        st.session_state.telegram_enviados_ids.add(id_tg)
                        enviar_telegram(texto_alerta)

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
    elif filtro_tipo_alertas == "🟡 Solo Momentum (RSI 50)":
        alertas_filtradas = [a for a in alertas_filtradas if a["tipo"] == "MOMENTUM"]

    header_alertas_placeholder.subheader(
        f"🔔 Alertas Detectadas ({len(alertas_filtradas)} mostradas de {len(alertas_detectadas_sesion)} totales)"
    )

    if not alertas_filtradas:
        alertas_placeholder.info("Ningún activo cumple las condiciones con los filtros seleccionados.")
    else:
        filas_html = []
        for item in alertas_filtradas:
            texto_seguro = html.escape(item["texto"])
            filas_html.append(
                f'<div style="background-color:#1e2129; border-left:4px solid {item["color"]}; '
                f'padding:8px 12px; margin-bottom:6px; border-radius:4px; '
                f'font-family:monospace; font-size:13px; color:#f0f2f6; white-space:nowrap;">'
                f'{texto_seguro}</div>'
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
        evento_tabla = tabla_placeholder.dataframe(
            df_resumen,
            use_container_width=True,
            hide_index=True,
            on_select="rerun",
            selection_mode="single-row",
            key="tabla_mercado_interactiva"
        )

        filas_seleccionadas = evento_tabla.selection.rows
        if filas_seleccionadas:
            indice_fila = filas_seleccionadas[0]
            ticker_clicado = df_resumen.iloc[indice_fila]["Ticker"]
            if st.session_state.ticker_seleccionado_grafico != ticker_clicado:
                st.session_state.ticker_seleccionado_grafico = ticker_clicado
                st.rerun()

    ticker_actual = st.session_state.ticker_seleccionado_grafico
    if ticker_actual in datos_por_ticker:
        fig = construir_grafico(
            ticker_actual,
            datos_por_ticker[ticker_actual].tail(100),
            mostrar_bollinger,
            mostrar_rsi,
            mostrar_volumen,
            mostrar_senales
        )
        grafico_placeholder.plotly_chart(fig, use_container_width=True)


if ejecutar:
    while ejecutar:
        procesar_y_actualizar(enviar_notificaciones_externas=True)
        time.sleep(ESPERA_SEGUNDOS)
else:
    procesar_y_actualizar(enviar_notificaciones_externas=False)

# ==============================================================================
# MÓDULO DE REGISTRO DE OPERACIONES Y CONTABILIDAD POR USUARIO
# ==============================================================================
st.divider()
st.header("📒 Registro de Transacciones y Balance por Usuario")

ARCHIVO_OPS = "operaciones_usuarios.json"
# Puedes cambiar "Usuario 1" y "Usuario 2" por vuestros nombres reales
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

col_form, col_sync = st.columns([2, 1])

with col_form:
    with st.form("form_nueva_operacion", clear_on_submit=True):
        st.subheader("➕ Registrar nueva transacción")
        c1, c2, c3 = st.columns(3)
        usuario_op = c1.selectbox("Usuario", USUARIOS)
        tipo_op = c2.selectbox("Tipo", ["COMPRA", "VENTA"])
        fecha_op = c3.date_input("Fecha")

        c4, c5, c6, c7 = st.columns(4)
        ticker_op = c4.text_input("Ticker (ej. EUNL.DE)", placeholder="EUNL.DE").strip().upper()
        cantidad_op = c5.number_input("Cantidad / Títulos", min_value=0.000001, value=1.0, step=0.1, format="%.6f")
        precio_op = c6.number_input("Precio (€)", min_value=0.0001, value=100.0, step=0.5, format="%.4f")
        comision_op = c7.number_input("Comisión (€)", min_value=0.0, value=1.0, step=0.5, format="%.2f")

        nota_op = st.text_input("Nota opcional (ej. Señal RSI, prueba estratégica...)")
        enviado = st.form_submit_button("💾 Guardar transacción", use_container_width=True)

        if enviado:
            if not ticker_op:
                st.error("Debes indicar el Ticker del activo (por ejemplo: EUNL.DE, APC.DE o BTC-EUR).")
            else:
                nueva = {
                    "id": len(st.session_state.operaciones) + 1,
                    "fecha": str(fecha_op),
                    "usuario": usuario_op,
                    "tipo": tipo_op,
                    "ticker": ticker_op,
                    "cantidad": float(cantidad_op),
                    "precio": float(precio_op),
                    "comision": float(comision_op),
                    "nota": nota_op
                }
                st.session_state.operaciones.append(nueva)
                guardar_operaciones(st.session_state.operaciones)
                st.success(f"Operación de {tipo_op} registrada para **{usuario_op}** ({cantidad_op} x {ticker_op} a {precio_op:.2f} €).")

with col_sync:
    st.subheader("☁️ Copia de seguridad")
    st.caption("Descarga el historial tras registrar cambios para subirlo a GitHub si quieres conservarlo permanentemente.")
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

# --- CÁLCULO DE GANANCIAS / PÉRDIDAS POR USUARIO ---
if st.session_state.operaciones:
    df_ops = pd.DataFrame(st.session_state.operaciones)

    # Obtener precios actuales de los tickers con posición abierta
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
                        # Venta sin compra previa registrada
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
    df_resumen = pd.DataFrame(resumen_usuarios)
    st.dataframe(df_resumen, use_container_width=True, hide_index=True)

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
