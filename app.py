Python 3.14.3 (tags/v3.14.3:323c59a, Feb  3 2026, 16:04:56) [MSC v.1944 64 bit (AMD64)] on win32
Enter "help" below or click "Help" above for more information.
import streamlit as st
import requests
import pandas as pd
from datetime import datetime
import plotly.express as px

# ============================================================
# CONFIGURACIÓN DE LA PÁGINA
# ============================================================
st.set_page_config(
    page_title="KITE/USDT - Volumen Histórico",
    page_icon="📊",
    layout="wide"
)

st.title("📊 KITE/USDT - Análisis de Volumen Histórico")
st.markdown("Datos en tiempo real desde Bitunix Futures")

# ============================================================
# FUNCIONES PARA OBTENER DATOS
# ============================================================

@st.cache_data(ttl=60)  # Actualizar cada 60 segundos
def get_klines(symbol="KITEUSDT", interval="1m", limit=100):
    """
    Obtiene velas históricas (OHLCV) de Bitunix
    """
    url = "https://fapi.bitunix.com/api/v1/market/klines"
    params = {
        "symbol": symbol,
        "interval": interval,
        "limit": limit
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        
        if data.get("code") == 0:
            return data.get("data", [])
        else:
            st.error(f"Error de API: {data.get('msg', 'Error desconocido')}")
            return []
            
    except Exception as e:
        st.error(f"Error de conexión: {e}")
        return []

def procesar_datos(klines):
    """Convierte los datos en DataFrame"""
    if not klines:
        return None
    
    df = pd.DataFrame(klines, columns=[
        "timestamp", "open", "high", "low", "close", "volume", 
        "close_time", "quote_volume", "trades", "buy_volume", 
        "buy_quote_volume", "ignore"
    ])
    
    df["timestamp"] = pd.to_datetime(df["timestamp"].astype(float), unit='ms')
    df["open"] = df["open"].astype(float)
    df["high"] = df["high"].astype(float)
    df["low"] = df["low"].astype(float)
    df["close"] = df["close"].astype(float)
    df["volume"] = df["volume"].astype(float)
    
    return df

# ============================================================
# SIDEBAR - CONFIGURACIÓN
# ============================================================
with st.sidebar:
    st.header("⚙️ Configuración")
    
    symbol = st.text_input("Símbolo", value="KITEUSDT", help="Ej: BTCUSDT, ETHUSDT, KITEUSDT")
    
    interval = st.selectbox(
        "Intervalo",
        options=["1m", "5m", "15m", "30m", "1h", "4h", "1d"],
        index=0,
        help="Periodo de cada vela"
    )
    
    limit = st.slider(
        "Número de velas",
        min_value=20,
        max_value=500,
        value=100,
        step=20
    )
    
    st.markdown("---")
    st.caption("Datos obtenidos de Bitunix Futures API")
    st.caption("Actualización automática cada 60 segundos")

# ============================================================
# OBTENER Y PROCESAR DATOS
# ============================================================
with st.spinner("Cargando datos de KITE/USDT..."):
    klines = get_klines(symbol, interval, limit)
    df = procesar_datos(klines)

# ============================================================
# MOSTRAR INFORMACIÓN
# ============================================================
if df is not None:
    # Métricas principales
    col1, col2, col3, col4 = st.columns(4)
    
    precio_actual = df["close"].iloc[-1]
    precio_anterior = df["close"].iloc[-2] if len(df) > 1 else precio_actual
    cambio = ((precio_actual - precio_anterior) / precio_anterior) * 100
    
    volumen_promedio = df["volume"].mean()
    volumen_ultimo = df["volume"].iloc[-1]
    volumen_maximo = df["volume"].max()
    
    with col1:
        st.metric(
            label="💰 Precio Actual",
            value=f"${precio_actual:.8f}",
            delta=f"{cambio:+.2f}%"
        )
    
    with col2:
        st.metric(
            label="📊 Volumen Última Vela",
            value=f"{volumen_ultimo:,.0f}",
            delta=f"vs promedio: {(volumen_ultimo/volumen_promedio-1)*100:+.1f}%"
        )
    
    with col3:
        st.metric(
            label="📈 Volumen Promedio",
            value=f"{volumen_promedio:,.0f}"
        )
    
    with col4:
        st.metric(
            label="🔥 Volumen Máximo",
            value=f"{volumen_maximo:,.0f}"
        )
    
    # ============================================================
    # GRÁFICO DE VOLUMEN
    # ============================================================
    st.subheader("📊 Historial de Volumen")
    
    # Crear gráfico de barras
    fig = px.bar(
        df.tail(50),
        x="timestamp",
        y="volume",
        title=f"Volumen - {symbol} ({interval}) - Últimas 50 velas",
        labels={"timestamp": "Hora", "volume": "Volumen"},
        color="volume",
        color_continuous_scale="Viridis"
    )
    
    fig.add_hline(
        y=volumen_promedio,
        line_dash="dash",
        line_color="red",
        annotation_text=f"Promedio: {volumen_promedio:.0f}"
    )
    
    st.plotly_chart(fig, use_container_width=True)
    
    # ============================================================
    # GRÁFICO DE PRECIO CON VOLUMEN
    # ============================================================
    st.subheader("📈 Precio + Volumen")
    
    col1, col2 = st.columns([2, 1])
    
    with col1:
        fig_precio = px.line(
            df.tail(50),
            x="timestamp",
            y="close",
            title="Precio",
            labels={"timestamp": "Hora", "close": "Precio"}
        )
        st.plotly_chart(fig_precio, use_container_width=True)
    
    with col2:
        # Detectar momentos de alto volumen
        df["volumen_alto"] = df["volume"] > volumen_promedio * 1.5
        
        volumen_alto = df[df["volumen_alto"]].tail(10)
        
        if len(volumen_alto) > 0:
            st.subheader("⚡ Momentos de Alto Volumen")
            for idx, row in volumen_alto.iterrows():
                st.write(f"**{row['timestamp'].strftime('%H:%M:%S')}**")
...                 st.write(f"Volumen: {row['volume']:.0f}")
...                 st.write(f"Precio: ${row['close']:.8f}")
...                 st.markdown("---")
...     
...     # ============================================================
...     # TABLA DE DATOS RECIENTES
...     # ============================================================
...     st.subheader("📋 Datos Recientes")
...     
...     # Crear tabla con los últimos 20 registros
...     tabla = df.tail(20)[["timestamp", "close", "volume", "high", "low"]].copy()
...     tabla.columns = ["Hora", "Precio", "Volumen", "Máximo", "Mínimo"]
...     tabla["Precio"] = tabla["Precio"].apply(lambda x: f"${x:.8f}")
...     tabla["Máximo"] = tabla["Máximo"].apply(lambda x: f"${x:.8f}")
...     tabla["Mínimo"] = tabla["Mínimo"].apply(lambda x: f"${x:.8f}")
...     tabla["Volumen"] = tabla["Volumen"].apply(lambda x: f"{x:.0f}")
...     
...     st.dataframe(tabla, use_container_width=True)
...     
...     # ============================================================
...     # ESTADÍSTICAS
...     # ============================================================
...     with st.expander("📊 Estadísticas detalladas"):
...         col1, col2 = st.columns(2)
...         
...         with col1:
...             st.write("**Volumen**")
...             st.write(f"- Promedio: {volumen_promedio:.0f}")
...             st.write(f"- Mediana: {df['volume'].median():.0f}")
...             st.write(f"- Máximo: {df['volume'].max():.0f}")
...             st.write(f"- Mínimo: {df['volume'].min():.0f}")
...             st.write(f"- Desviación: {df['volume'].std():.0f}")
        
        with col2:
            st.write("**Precio**")
            st.write(f"- Máximo: ${df['high'].max():.8f}")
            st.write(f"- Mínimo: ${df['low'].min():.8f}")
            cambio_total = ((df['close'].iloc[-1] - df['close'].iloc[0]) / df['close'].iloc[0]) * 100
            st.write(f"- Variación total: {cambio_total:+.2f}%")
            st.write(f"- Volatilidad: {df['close'].pct_change().std() * 100:.2f}%")
    
    # ============================================================
    # FOOTER
    # ============================================================
    st.markdown("---")
    st.caption(f"Última actualización: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    st.caption("Datos obtenidos de Bitunix Futures API")

else:
    st.error(f"No se pudieron obtener datos para {symbol}")
