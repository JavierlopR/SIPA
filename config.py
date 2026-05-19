"""
SIPA - Sistema Inteligente de Portfolio y Alertas
Configuración global y definición del portfolio
"""

import pandas as pd
from datetime import datetime, timedelta

# Portfolio actual del usuario
PORTFOLIO = {
    "GBM_Mexico": {
        "GBMGUBLBF.MX": {"name": "Fondo Gubernamental CP", "qty": 1724, "currency": "MXN", "note": "⚠️ Datos limitados en yfinance, puede fallar", "type": "fixed_income"},
        "GBMALFABM.MX": {"name": "Fondo RV Mexico", "qty": 3058, "currency": "MXN", "note": "⚠️ Datos limitados en yfinance, puede fallar", "type": "equity"},
        "BIL.MX": {"name": "SPDR Bloomberg 1-3M T-Bill", "qty": 0.997, "currency": "MXN", "type": "fixed_income"},
        "_cash_usd": 85.99
    },
    "Trade_Republic": {
        "FB2A.DE": {"name": "Meta Platforms", "qty": 0.0177, "currency": "EUR"},
        "SON1.F": {"name": "Sony Group", "qty": 1.042138, "currency": "EUR"},
        "PPFB.DE": {"name": "iShares Physical Gold ETC", "qty": 0.294067, "currency": "EUR"},
        "PPFD.DE": {"name": "iShares Physical Silver ETC", "qty": 0.518143, "currency": "EUR", "note": "Ticker correcto de plata"},
        "SXR8.DE": {"name": "iShares Core S&P 500 Acc", "qty": 0.063562, "currency": "EUR"},
        "Y7L.F": {"name": "RoboSense Technology (LiDAR)", "qty": 12.094823, "currency": "EUR"},
        "NTO.DE": {"name": "Nintendo", "qty": 4.627682, "currency": "EUR", "note": "Ticker Frankfurt - hardcode €41.64 si yfinance falla"},
    },
    "Revolut": {
        "AAPL": {"name": "Apple", "qty": 0.39861283, "currency": "USD"},
        "SEC0.DE": {"name": "iShares MSCI Global Semiconductors", "qty": 1.74504041, "currency": "EUR"},
        "EXX7.DE": {"name": "iShares Nikkei 225", "qty": 0.68917987, "currency": "EUR"},
        "GC=F": {"name": "Oro (proxy Revolut XAU)", "qty": 0.089, "currency": "USD", "note": "Proxy: Revolut vende oro físico como XAU, usamos futuros como aproximación"}
    }
}

# Parámetros globales
GLOBAL_CONFIG = {
    "base_currency": "EUR",  # Moneda base para valoración
    "historical_years": 2,   # Años de datos históricos a descargar
    "risk_free_rate": 0.03,  # Tasa libre de riesgo (3% anual)
    "rebalance_threshold": 0.05,  # Umbral para rebalanceo (5%)
}

# Tickers para tipos de cambio
FX_TICKERS = {
    "EURMXN=X": "EURMXN=X",
    "EURUSD=X": "EURUSD=X"
}

# Lista de ETFs populares para screener (Fase 5)
SCREENING_ETFS = [
    "EQQQ.DE",  # Invesco EQQQ NASDAQ-100
    "IWDA.AS",  # iShares Core MSCI World
    "VWCE.DE",  # Vanguard FTSE All-World
    "IS3N.DE",  # iShares Core MSCI EM IMI
    "VUAA.DE",  # Vanguard S&P 500 UCITS
    "EUNL.DE",  # iShares Core MSCI World
    "ZPRX.DE",  # SPDR MSCI World
    "A1JX52.DE", # Xtrackers MSCI World
    "LYX0M7.DE", # Lyxor Core MSCI World
    "IE00B4L5Y983.IR", # SPDR S&P 500
]

# Parámetros para análisis técnico
TECHNICAL_PARAMS = {
    "rsi_period": 14,
    "macd_fast": 12,
    "macd_slow": 26,
    "macd_signal": 9,
    "sma_short": 20,
    "sma_medium": 50,
    "sma_long": 200,
    "bollinger_period": 20,
    "bollinger_std": 2
}

# Umbrales para señales
SIGNAL_THRESHOLDS = {
    "rsi_overbought": 70,
    "rsi_oversold": 30,
    "strong_buy_score": 60,
    "strong_sell_score": -60,
    "buy_threshold": 30,
    "sell_threshold": -30
}

def get_all_tickers():
    """Extrae todos los tickers del portfolio (excluye cash)"""
    tickers = []
    for broker, assets in PORTFOLIO.items():
        for ticker, info in assets.items():
            if not ticker.startswith('_cash'):
                tickers.append(ticker)
    return tickers

def get_portfolio_value_date():
    """Fecha de valoración del portfolio"""
    return datetime.now().strftime('%Y-%m-%d')

def get_historical_start_date():
    """Fecha inicial para datos históricos"""
    return (datetime.now() - timedelta(days=GLOBAL_CONFIG["historical_years"]*365)).strftime('%Y-%m-%d')
