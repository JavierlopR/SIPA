"""Script para generar el notebook SIPA_Portfolio_Tracker.ipynb"""
import nbformat as nbf

nb = nbf.v4.new_notebook()
nb.metadata = {"kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
               "language_info": {"name": "python", "version": "3.10"}}

def md(src): return nbf.v4.new_markdown_cell(src)
def code(src): return nbf.v4.new_code_cell(src)

cells = []

# ── 1. Título ────────────────────────────────────────────────────────────────
cells.append(md("""# 📊 SIPA — Portfolio Tracker & Experimento de Análisis Técnico

**Un proyecto de aprendizaje sobre finanzas personales y los límites del análisis técnico.**

## ¿Qué es esto?
SIPA nació como un intento de predecir movimientos del mercado usando indicadores técnicos (RSI, MACD, Bollinger).
Tras un backtest riguroso, llegamos a una conclusión importante:

> **No es posible predecir el futuro de una inversión de forma consistente.**

El análisis técnico describe el pasado. Los mercados eficientes ya incorporan toda la información disponible en el precio actual.
El **backtest demostró ~33% de accuracy** en señales BUY — básicamente azar.

## ¿Qué sí funciona?
- Ver todo tu portfolio en un solo lugar, valorado en EUR
- Entender el contexto actual del precio (¿está sobrecomprado? ¿en tendencia?)
- Aprender por qué ciertos enfoques populares no funcionan

## Compatibilidad
- ✅ Google Colab
- ✅ Jupyter Notebook / JupyterLab
- ✅ GitHub (visualización estática)
"""))

# ── 2. Instalación ───────────────────────────────────────────────────────────
cells.append(md("## ⚙️ 1. Instalación de dependencias"))
cells.append(code("""# Instala las dependencias (necesario en Google Colab)
import subprocess, sys
pkgs = ["yfinance>=1.0.0", "pandas>=2.0.0", "numpy>=1.24.0",
        "ta>=0.10.0", "plotly>=5.15.0", "scipy>=1.10.0"]
for pkg in pkgs:
    subprocess.run([sys.executable, "-m", "pip", "install", pkg, "-q"], check=False)
print("Dependencias instaladas.")
"""))

# ── 3. Configuración del portfolio ───────────────────────────────────────────
cells.append(md("""## 🗂️ 2. Configuración del Portfolio

Edita este diccionario con tus posiciones reales antes de ejecutar.
"""))
cells.append(code("""# ============================================================
# EDITA AQUI TUS POSICIONES
# ============================================================
PORTFOLIO = {
    "GBM_Mexico": {
        "GBMGUBLBF.MX": {"name": "Fondo Gubernamental CP",   "qty": 1724,       "currency": "MXN", "type": "fixed_income"},
        "GBMALFABM.MX": {"name": "Fondo RV Mexico",          "qty": 3058,       "currency": "MXN"},
        "BIL.MX":       {"name": "SPDR 1-3M T-Bill",         "qty": 0.997,      "currency": "MXN", "type": "fixed_income"},
        "_cash_usd":    85.99,
    },
    "Trade_Republic": {
        "FB2A.DE":  {"name": "Meta Platforms",          "qty": 0.0177,      "currency": "EUR"},
        "SON1.F":   {"name": "Sony Group",              "qty": 1.042138,    "currency": "EUR"},
        "PPFB.DE":  {"name": "iShares Physical Gold",   "qty": 0.294067,    "currency": "EUR"},
        "PPFD.DE":  {"name": "iShares Physical Silver", "qty": 0.518143,    "currency": "EUR"},
        "SXR8.DE":  {"name": "iShares Core S&P 500",    "qty": 0.063562,    "currency": "EUR"},
        "Y7L.F":    {"name": "RoboSense (LiDAR)",       "qty": 12.094823,   "currency": "EUR"},
        "NTO.DE":   {"name": "Nintendo",                "qty": 4.627682,    "currency": "EUR"},
    },
    "Revolut": {
        "AAPL":    {"name": "Apple",                       "qty": 0.39861283,  "currency": "USD"},
        "SEC0.DE": {"name": "iShares MSCI Semiconductors", "qty": 1.74504041,  "currency": "EUR"},
        "EXX7.DE": {"name": "iShares Nikkei 225",          "qty": 0.68917987,  "currency": "EUR"},
        "GC=F":    {"name": "Oro (proxy XAU)",             "qty": 0.089,       "currency": "USD"},
    }
}

FX_TICKERS = {"EURMXN=X": "EURMXN=X", "EURUSD=X": "EURUSD=X"}
PERIOD = "2y"  # Período de datos históricos

def get_all_tickers():
    return [t for b in PORTFOLIO.values() for t in b if not t.startswith("_cash")]

print(f"Portfolio configurado: {len(get_all_tickers())} activos en {len(PORTFOLIO)} brokers")
print("Tickers:", get_all_tickers())
"""))

# ── 4. Descarga de datos ─────────────────────────────────────────────────────
cells.append(md("## 📥 3. Descarga de Datos de Mercado"))
cells.append(code("""import yfinance as yf
import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings('ignore')

def download_and_normalize(tickers, period="2y"):
    \"\"\"Descarga datos de yfinance y normaliza a columnas simples por ticker.\"\"\"
    data = {}
    failed = []
    for ticker in tickers:
        try:
            raw = yf.download(ticker, period=period, progress=False, auto_adjust=True)
            if raw is None or raw.empty:
                failed.append(ticker); continue
            # yfinance 1.x siempre retorna MultiIndex
            if isinstance(raw.columns, pd.MultiIndex):
                available = raw.columns.get_level_values(-1).unique().tolist()
                t = ticker if ticker in available else available[0]
                df = raw.xs(t, axis=1, level=-1)
            else:
                df = raw.copy()
            required = ['Open','High','Low','Close','Volume']
            if not all(c in df.columns for c in required):
                failed.append(ticker); continue
            df = df[required].dropna(subset=['Close'])
            if df.empty:
                failed.append(ticker); continue
            data[ticker] = df
            print(f"  OK  {ticker}: {len(df)} dias")
        except Exception as e:
            failed.append(ticker)
            print(f"  FAIL {ticker}: {e}")
    if failed:
        print(f"\\nFallidos: {failed}")
    return data

print("Descargando datos del portfolio...")
portfolio_data = download_and_normalize(get_all_tickers(), PERIOD)

print("\\nDescargando tipos de cambio...")
fx_raw = download_and_normalize(list(FX_TICKERS.values()), PERIOD)
fx_rates = {}
for pair, df in fx_raw.items():
    if not df.empty:
        fx_rates[pair] = float(df['Close'].iloc[-1])
print(f"EUR/USD = {fx_rates.get('EURUSD=X', 'N/A'):.4f}")
print(f"EUR/MXN = {fx_rates.get('EURMXN=X', 'N/A'):.4f}")
"""))

# ── 5. Valoración del portfolio ──────────────────────────────────────────────
cells.append(md("## 💰 4. Valoración del Portfolio"))
cells.append(code("""def convert_to_eur(amount, currency, fx_rates):
    if currency == "EUR": return amount
    elif currency == "USD":
        rate = fx_rates.get("EURUSD=X", 1.0)
        return amount / rate if rate > 0 else amount
    elif currency == "MXN":
        rate = fx_rates.get("EURMXN=X", 1.0)
        return amount / rate if rate > 0 else amount
    return amount

# Precios más recientes
latest_prices = {}
for t, df in portfolio_data.items():
    if not df.empty:
        p = float(df['Close'].iloc[-1])
        if p > 0: latest_prices[t] = p

# Fallbacks para tickers problemáticos
if 'PPFD.DE' not in latest_prices: latest_prices['PPFD.DE'] = 59.25
if 'NTO.DE'  not in latest_prices: latest_prices['NTO.DE']  = 41.64

# Construir tabla
rows = []
total_eur = 0.0
for broker, assets in PORTFOLIO.items():
    for ticker, info in assets.items():
        if ticker.startswith('_cash'):
            currency = ticker.replace('_cash_','').upper()
            amount = info
            val_eur = convert_to_eur(amount, currency, fx_rates)
            rows.append({'Broker': broker, 'Activo': f'CASH {currency}', 'Ticker': ticker,
                         'Moneda': currency, 'Qty': amount, 'Precio': 1.0,
                         'Valor_orig': amount, 'Valor_EUR': val_eur})
            total_eur += val_eur
        else:
            price = latest_prices.get(ticker, 0.0)
            if price <= 0: continue
            currency = info['currency']
            val_orig = info['qty'] * price
            val_eur = convert_to_eur(val_orig, currency, fx_rates)
            rows.append({'Broker': broker, 'Activo': info['name'], 'Ticker': ticker,
                         'Moneda': currency, 'Qty': info['qty'], 'Precio': price,
                         'Valor_orig': val_orig, 'Valor_EUR': val_eur})
            total_eur += val_eur

df_portfolio = pd.DataFrame(rows)
df_portfolio['Pct'] = df_portfolio['Valor_EUR'] / total_eur * 100
df_portfolio = df_portfolio.sort_values('Valor_EUR', ascending=False)

print(f"\\nVALOR TOTAL DEL PORTFOLIO: EUR {total_eur:,.2f}")
print(f"Fecha: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M')}")
print()

display_df = df_portfolio[['Broker','Activo','Ticker','Moneda','Precio','Valor_EUR','Pct']].copy()
display_df['Precio'] = display_df['Precio'].map('{:.4f}'.format)
display_df['Valor_EUR'] = display_df['Valor_EUR'].map('€{:,.2f}'.format)
display_df['Pct'] = display_df['Pct'].map('{:.1f}%'.format)
display_df
"""))

# ── 6. Gráfico de distribución ───────────────────────────────────────────────
cells.append(md("## 📊 5. Distribución del Portfolio"))
cells.append(code("""import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots

# Pie por broker
by_broker = df_portfolio.groupby('Broker')['Valor_EUR'].sum().reset_index()

# Pie por activo (top 10)
top10 = df_portfolio.nlargest(10, 'Valor_EUR')

fig = make_subplots(rows=1, cols=2,
    specs=[[{'type':'pie'},{'type':'pie'}]],
    subplot_titles=('Por Broker','Top 10 Activos'))

fig.add_trace(go.Pie(
    labels=by_broker['Broker'], values=by_broker['Valor_EUR'],
    hole=0.4, textinfo='label+percent',
    marker=dict(colors=['#60a5fa','#4ade80','#f59e0b'])
), row=1, col=1)

fig.add_trace(go.Pie(
    labels=top10['Activo'], values=top10['Valor_EUR'],
    hole=0.4, textinfo='label+percent'
), row=1, col=2)

fig.update_layout(
    title=f'Portfolio EUR {total_eur:,.2f} — {pd.Timestamp.now().strftime("%Y-%m-%d")}',
    template='plotly_dark', height=450,
    showlegend=False
)
fig.show()
"""))

# ── 7. Análisis técnico ──────────────────────────────────────────────────────
cells.append(md("""## 📈 6. Análisis Técnico de Indicadores

> ⚠️ **Recordatorio**: Estos indicadores describen el estado actual basado en precios pasados.
> **No predicen el futuro.** Nuestro backtest demostró ~33% de accuracy — básicamente azar.
"""))
cells.append(code("""import ta

def calculate_indicators(df):
    \"\"\"Calcula RSI, MACD, SMAs y Bandas de Bollinger para un DataFrame.\"\"\"
    close = df['Close'].squeeze()
    if len(close) < 200:
        return None
    result = {
        'close': close,
        'rsi': ta.momentum.RSIIndicator(close, window=14).rsi(),
        'sma20': ta.trend.SMAIndicator(close, window=20).sma_indicator(),
        'sma50': ta.trend.SMAIndicator(close, window=50).sma_indicator(),
        'sma200': ta.trend.SMAIndicator(close, window=200).sma_indicator(),
        'bb_upper': ta.volatility.BollingerBands(close, window=20, window_dev=2).bollinger_hband(),
        'bb_lower': ta.volatility.BollingerBands(close, window=20, window_dev=2).bollinger_lband(),
        'macd': ta.trend.MACD(close).macd(),
        'macd_signal': ta.trend.MACD(close).macd_signal(),
        'volume': df['Volume'].squeeze(),
    }
    return result

# Calcular para todos los tickers con suficientes datos
indicators = {}
for ticker, df in portfolio_data.items():
    ind = calculate_indicators(df)
    if ind: indicators[ticker] = ind

print(f"Indicadores calculados para {len(indicators)} activos:")
for t in indicators:
    rsi = float(indicators[t]['rsi'].dropna().iloc[-1])
    sma20 = float(indicators[t]['sma20'].dropna().iloc[-1])
    price = float(indicators[t]['close'].iloc[-1])
    estado = "Sobrecompra" if rsi>70 else "Sobreventa" if rsi<30 else "Neutral"
    print(f"  {t:12} precio={price:.2f}  RSI={rsi:.1f} ({estado})  SMA20={sma20:.2f}")
"""))

# ── 8. Gráfico técnico interactivo ───────────────────────────────────────────
cells.append(md("### Gráfico técnico — elige el ticker que quieras analizar"))
cells.append(code("""# Cambia este valor por cualquier ticker de tu portfolio
TICKER_A_ANALIZAR = "AAPL"   # <-- edita aqui

if TICKER_A_ANALIZAR not in indicators:
    print(f"No hay suficientes datos para {TICKER_A_ANALIZAR}")
else:
    ind = indicators[TICKER_A_ANALIZAR]
    df  = portfolio_data[TICKER_A_ANALIZAR]

    fig = make_subplots(rows=3, cols=1, shared_xaxes=True,
        vertical_spacing=0.04, row_heights=[0.55, 0.25, 0.20],
        subplot_titles=(
            f"{TICKER_A_ANALIZAR} — Precio + Indicadores",
            "RSI(14)  [≥70 sobrecompra | ≤30 sobreventa]",
            "Volumen"
        ))

    # Velas
    fig.add_trace(go.Candlestick(
        x=df.index, open=df['Open'], high=df['High'], low=df['Low'], close=df['Close'],
        name="Precio", showlegend=False,
        increasing_line_color='#4ade80', decreasing_line_color='#f87171'
    ), row=1, col=1)

    for series, name, color, dash in [
        (ind['sma20'],  'SMA20',  '#fbbf24', 'solid'),
        (ind['sma50'],  'SMA50',  '#60a5fa', 'solid'),
        (ind['sma200'], 'SMA200', '#c084fc', 'dash'),
    ]:
        s = series.dropna()
        fig.add_trace(go.Scatter(x=s.index, y=s, name=name,
            line=dict(color=color, width=1.5, dash=dash)), row=1, col=1)

    # Bollinger
    bu, bl = ind['bb_upper'].dropna(), ind['bb_lower'].dropna()
    fig.add_trace(go.Scatter(x=bu.index, y=bu, name='BB Upper',
        line=dict(color='rgba(156,163,175,0.4)', width=1, dash='dot')), row=1, col=1)
    fig.add_trace(go.Scatter(x=bl.index, y=bl, name='BB Lower',
        fill='tonexty', fillcolor='rgba(156,163,175,0.07)',
        line=dict(color='rgba(156,163,175,0.4)', width=1, dash='dot')), row=1, col=1)

    # RSI
    rsi = ind['rsi'].dropna()
    fig.add_trace(go.Scatter(x=rsi.index, y=rsi, name='RSI(14)',
        line=dict(color='#a78bfa', width=1.5)), row=2, col=1)
    for level, color in [(70,'rgba(248,113,113,0.4)'),(30,'rgba(74,222,128,0.4)'),(50,'rgba(148,163,184,0.2)')]:
        fig.add_hline(y=level, line_dash='dash', line_color=color, row=2, col=1)

    # Volumen
    vol = ind['volume']
    fig.add_trace(go.Bar(x=vol.index, y=vol, name='Vol',
        marker_color='rgba(148,163,184,0.4)', showlegend=False), row=3, col=1)

    fig.update_layout(template='plotly_dark', height=650, showlegend=True,
        legend=dict(orientation='h', y=1.02, x=1, xanchor='right'),
        xaxis_rangeslider_visible=False,
        margin=dict(l=10, r=10, t=60, b=10))
    fig.show()
"""))

# ── 9. Tabla de indicadores actuales ────────────────────────────────────────
cells.append(md("## 🔍 7. Estado Actual de los Indicadores"))
cells.append(code("""rows_ind = []
for ticker, ind in indicators.items():
    rsi_val = float(ind['rsi'].dropna().iloc[-1])
    price   = float(ind['close'].iloc[-1])
    sma20   = float(ind['sma20'].dropna().iloc[-1])
    sma200  = float(ind['sma200'].dropna().iloc[-1])
    bb_u    = float(ind['bb_upper'].dropna().iloc[-1])
    bb_l    = float(ind['bb_lower'].dropna().iloc[-1])
    macd_v  = float(ind['macd'].dropna().iloc[-1])
    macd_s  = float(ind['macd_signal'].dropna().iloc[-1])

    rsi_status = "Sobrecompra" if rsi_val>70 else "Sobreventa" if rsi_val<30 else "Neutral"
    trend = "Alcista" if price>sma200 else "Bajista"

    rows_ind.append({
        'Ticker': ticker,
        'Precio': round(price, 4),
        'RSI(14)': round(rsi_val, 1),
        'RSI Estado': rsi_status,
        'Tendencia SMA200': trend,
        'MACD > Señal': "Si" if macd_v > macd_s else "No",
        'En Bollinger': "Si" if bb_l <= price <= bb_u else "Fuera",
    })

df_ind = pd.DataFrame(rows_ind).sort_values('RSI(14)', ascending=False)
print("INDICADORES ACTUALES (no son predicciones):")
display(df_ind)
"""))

# ── 10. Backtest ─────────────────────────────────────────────────────────────
cells.append(md("""## 🔬 8. Backtest — ¿Funcionan las señales?

Aquí validamos empíricamente si las señales técnicas tienen algún poder predictivo.
Metodología: para cada señal BUY generada, ¿subió el precio 30 días después?
"""))
cells.append(code("""def simple_signal(ind_snapshot, price):
    \"\"\"Genera señal simple basada en RSI y MACD.\"\"\"
    rsi  = float(ind_snapshot['rsi'].dropna().iloc[-1]) if len(ind_snapshot['rsi'].dropna()) > 0 else 50
    macd = float(ind_snapshot['macd'].dropna().iloc[-1]) if len(ind_snapshot['macd'].dropna()) > 0 else 0
    macd_s = float(ind_snapshot['macd_signal'].dropna().iloc[-1]) if len(ind_snapshot['macd_signal'].dropna()) > 0 else 0
    sma200 = float(ind_snapshot['sma200'].dropna().iloc[-1]) if len(ind_snapshot['sma200'].dropna()) > 0 else 0

    score = 0
    if rsi < 30: score += 30
    elif rsi < 40: score += 15
    elif rsi > 70: score -= 30
    elif rsi > 60: score -= 15
    if macd > macd_s: score += 20
    else: score -= 20
    if price > sma200: score += 10
    else: score -= 10

    if score >= 40: return 'BUY'
    elif score <= -40: return 'SELL'
    return 'HOLD'

# Backtest en AAPL (2 años disponibles)
BT_TICKER = "AAPL"
if BT_TICKER in portfolio_data:
    df_bt = portfolio_data[BT_TICKER]
    buy_results = []

    for i in range(200, len(df_bt) - 30):
        window = df_bt.iloc[:i+1]
        close_w = window['Close'].squeeze()
        try:
            ind_w = {
                'rsi':        ta.momentum.RSIIndicator(close_w, window=14).rsi(),
                'macd':       ta.trend.MACD(close_w).macd(),
                'macd_signal':ta.trend.MACD(close_w).macd_signal(),
                'sma200':     ta.trend.SMAIndicator(close_w, window=200).sma_indicator(),
            }
            price_now = float(close_w.iloc[-1])
            signal = simple_signal(ind_w, price_now)
            if signal == 'BUY':
                price_30d = float(df_bt['Close'].iloc[i+30])
                ret = (price_30d - price_now) / price_now * 100
                buy_results.append({'date': df_bt.index[i], 'buy_price': price_now,
                                    'price_30d': price_30d, 'return_pct': ret,
                                    'profitable': ret > 0})
        except: continue

    if buy_results:
        df_bt_res = pd.DataFrame(buy_results)
        accuracy = df_bt_res['profitable'].mean() * 100
        avg_ret  = df_bt_res['return_pct'].mean()
        print(f"BACKTEST {BT_TICKER} — Señales BUY evaluadas: {len(df_bt_res)}")
        print(f"  Accuracy (% de trades rentables): {accuracy:.1f}%")
        print(f"  Retorno promedio a 30 dias:        {avg_ret:+.2f}%")
        print(f"  Azar esperado:                      ~50%")
        print()
        if accuracy < 50:
            print("  CONCLUSION: Las señales NO superan al azar.")
        print()
        display(df_bt_res.tail(10))
    else:
        print("Sin suficientes señales BUY para evaluar.")
"""))

# ── 11. Visualización del backtest ───────────────────────────────────────────
cells.append(code("""if buy_results and len(df_bt_res) > 0:
    fig = make_subplots(rows=1, cols=2,
        subplot_titles=(f'Retornos por señal BUY ({BT_TICKER})',
                        'Distribución de retornos'))

    colors = ['#4ade80' if p else '#f87171' for p in df_bt_res['profitable']]
    fig.add_trace(go.Bar(
        x=df_bt_res['date'], y=df_bt_res['return_pct'],
        marker_color=colors, name='Retorno 30d'
    ), row=1, col=1)
    fig.add_hline(y=0, line_dash='dash', line_color='white', row=1, col=1)

    fig.add_trace(go.Histogram(
        x=df_bt_res['return_pct'], nbinsx=20,
        marker_color='#60a5fa', name='Distribución'
    ), row=1, col=2)
    fig.add_vline(x=0, line_dash='dash', line_color='white', row=1, col=2)

    fig.update_layout(
        template='plotly_dark', height=400,
        title=f'Backtest {BT_TICKER}: {accuracy:.0f}% accuracy, {avg_ret:+.1f}% retorno promedio',
        showlegend=False
    )
    fig.show()
"""))

# ── 12. Conclusiones ─────────────────────────────────────────────────────────
cells.append(md("""## 🎓 9. Conclusiones del Experimento

### Lo que aprendimos

**1. Los mercados son eficientes (en la práctica)**
El precio actual ya incorpora toda la información pública disponible.
Los indicadores técnicos, al estar basados en precios pasados, no aportan ventaja predictiva.

**2. El backtest fue la prueba empírica**
- ~33-50% accuracy en señales BUY (rango del azar)
- Retorno promedio negativo o marginal
- No hay evidencia de que RSI + MACD + Bollinger predigan el futuro

**3. ¿Para qué sí sirve el análisis técnico?**
- **Contexto**: Saber si un activo está "caro" o "barato" respecto a su historia reciente
- **Gestión de riesgo**: Evitar comprar en picos de sobrecompra extrema
- **Comunicación**: Lenguaje común en comunidades de inversión

**4. ¿Qué sí funciona para inversores individuales?**
- Inversión pasiva en índices globales (MSCI World, S&P 500)
- Dollar-cost averaging (DCA) — invertir cantidades fijas periódicamente
- Horizonte largo plazo (10+ años)
- Diversificación geográfica y de activos

### Recursos recomendados
- 📚 *A Random Walk Down Wall Street* — Burton Malkiel
- 📚 *The Little Book of Common Sense Investing* — John Bogle
- 📚 *Thinking, Fast and Slow* — Daniel Kahneman (sesgos cognitivos en inversión)

---
*SIPA v2.0 — Portfolio Tracker & Experimento de Análisis Técnico*
"""))

# ── Ensamblar y guardar ──────────────────────────────────────────────────────
nb.cells = cells

output_path = r"C:\Users\javie\CascadeProjects\sipa\SIPA_Portfolio_Tracker.ipynb"
with open(output_path, 'w', encoding='utf-8') as f:
    nbf.write(nb, f)

print(f"Notebook creado: {output_path}")
