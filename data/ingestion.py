"""
SIPA - Módulo de Ingestión de Datos
Descarga datos históricos de activos financieros usando yfinance.

Nota: yfinance >= 1.0 siempre retorna MultiIndex con niveles (Price, Ticker).
Este módulo normaliza todo a columnas simples (Open, High, Low, Close, Volume)
por ticker para simplificar el resto del código.
"""

import yfinance as yf
import pandas as pd
import numpy as np
import warnings
from datetime import datetime, timedelta
import logging
from typing import Dict, List, Tuple, Optional

# Suprimir warnings de yfinance
warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=DeprecationWarning)

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def _normalize_ticker_df(raw_data: pd.DataFrame, ticker: str) -> Optional[pd.DataFrame]:
    """
    Normaliza un DataFrame de yfinance (MultiIndex) a columnas simples.
    
    yfinance >= 1.0 retorna siempre MultiIndex: (Price, Ticker)
    Esta función extrae las columnas del ticker y las aplana.
    
    Returns:
        DataFrame con columnas simples [Open, High, Low, Close, Volume] o None si falla.
    """
    if raw_data is None or raw_data.empty:
        return None
    
    try:
        # yfinance 1.x siempre retorna MultiIndex
        if isinstance(raw_data.columns, pd.MultiIndex):
            # Verificar si el ticker está presente
            # El MultiIndex tiene niveles: (Price, Ticker) o (col, ticker)
            available_tickers = raw_data.columns.get_level_values(-1).unique().tolist()
            
            if ticker in available_tickers:
                # Extraer columnas de este ticker y aplanar
                df = raw_data.xs(ticker, axis=1, level=-1)
            elif len(available_tickers) == 1:
                # Solo un ticker, tomar el que hay
                df = raw_data.xs(available_tickers[0], axis=1, level=-1)
            else:
                logger.warning(f"⚠️ Ticker {ticker} no encontrado en MultiIndex. Disponibles: {available_tickers}")
                return None
        else:
            # Columnas simples (raro en yfinance 1.x pero por si acaso)
            df = raw_data.copy()
        
        # Verificar columnas necesarias
        required = ['Open', 'High', 'Low', 'Close', 'Volume']
        df.columns = [c.strip() for c in df.columns]
        missing = [c for c in required if c not in df.columns]
        if missing:
            logger.warning(f"⚠️ Columnas faltantes para {ticker}: {missing}")
            return None
        
        # Seleccionar solo las columnas necesarias y limpiar
        df = df[required].copy()
        df = df.dropna(subset=['Close'])  # Solo eliminar si Close es NaN
        
        if df.empty:
            logger.warning(f"⚠️ DataFrame vacío después de limpiar para {ticker}")
            return None
        
        return df
        
    except Exception as e:
        logger.warning(f"⚠️ Error normalizando datos de {ticker}: {e}")
        return None


class DataIngestion:
    """Clase para manejar la descarga y almacenamiento de datos financieros"""
    
    def __init__(self):
        self.data_cache = {}       # Almacena DataFrames normalizados por ticker
        self.failed_tickers = []
        self.successful_tickers = []
        
    def download_ticker_data(self, ticker: str, period: str = "2y") -> Optional[pd.DataFrame]:
        """
        Descarga datos históricos para un ticker específico.
        
        Returns:
            DataFrame con columnas simples [Open, High, Low, Close, Volume] o None.
        """
        try:
            raw_data = yf.download(ticker, period=period, progress=False, auto_adjust=True)
            
            if raw_data is None or raw_data.empty:
                logger.warning(f"⚠️ No se encontraron datos para {ticker}")
                self.failed_tickers.append(ticker)
                return None
            
            # Normalizar a columnas simples
            df = _normalize_ticker_df(raw_data, ticker)
            
            if df is None or df.empty:
                logger.warning(f"⚠️ No se pudo normalizar datos para {ticker}")
                self.failed_tickers.append(ticker)
                return None
            
            logger.info(f"✅ {ticker}: {len(df)} registros ({df.index[0].strftime('%Y-%m-%d')} → {df.index[-1].strftime('%Y-%m-%d')})")
            self.successful_tickers.append(ticker)
            return df
            
        except Exception as e:
            logger.warning(f"⚠️ Error descargando {ticker}: {str(e)}")
            self.failed_tickers.append(ticker)
            return None
    
    def download_portfolio_data(self, tickers: List[str], period: str = "2y") -> Dict[str, pd.DataFrame]:
        """
        Descarga y normaliza datos para múltiples tickers del portfolio.
        
        Returns:
            Diccionario {ticker: DataFrame con columnas simples}
        """
        logger.info(f"🚀 Iniciando descarga de {len(tickers)} tickers...")
        
        # Resetear listas
        self.failed_tickers = []
        self.successful_tickers = []
        
        for ticker in tickers:
            data = self.download_ticker_data(ticker, period)
            if data is not None:
                self.data_cache[ticker] = data
        
        self._print_download_summary()
        return self.data_cache
    
    def download_fx_rates(self, fx_pairs: List[str], period: str = "2y") -> Dict[str, pd.DataFrame]:
        """
        Descarga tasas de cambio para pares de divisas.
        
        Returns:
            Diccionario {par: DataFrame con columnas simples}
        """
        logger.info(f"💱 Descargando tasas de cambio para {len(fx_pairs)} pares...")
        
        fx_data = {}
        for pair in fx_pairs:
            data = self.download_ticker_data(pair, period)
            if data is not None:
                fx_data[pair] = data
                
        return fx_data
    
    def get_latest_prices(self) -> Dict[str, float]:
        """
        Obtiene los precios más recientes para todos los tickers descargados.
        
        Returns:
            Diccionario {ticker: último precio de cierre}
        """
        latest_prices = {}
        
        for ticker, data in self.data_cache.items():
            if not data.empty and 'Close' in data.columns:
                try:
                    latest_price = float(data['Close'].iloc[-1])
                    if not np.isnan(latest_price) and latest_price > 0:
                        latest_prices[ticker] = latest_price
                except Exception as e:
                    logger.warning(f"⚠️ Error obteniendo precio para {ticker}: {e}")
                
        return latest_prices
    
    def _print_download_summary(self):
        """Imprime un resumen de la descarga de datos"""
        total = len(self.successful_tickers) + len(self.failed_tickers)
        success_rate = len(self.successful_tickers) / total * 100 if total > 0 else 0
        
        print("\n" + "="*60)
        print("📊 RESUMEN DE DESCARGA DE DATOS")
        print("="*60)
        print(f"Total tickers procesados: {total}")
        print(f"✅ Exitosos: {len(self.successful_tickers)} ({success_rate:.1f}%)")
        print(f"❌ Fallidos: {len(self.failed_tickers)}")
        
        if self.failed_tickers:
            print(f"\n❌ Tickers fallidos:")
            for ticker in sorted(self.failed_tickers):
                print(f"   • {ticker}")
        
        print("="*60 + "\n")
    
    def validate_data_quality(self, ticker: str, data: pd.DataFrame) -> bool:
        """Valida la calidad de los datos descargados (columnas simples)"""
        if data.empty:
            return False
        
        price_columns = ['Open', 'High', 'Low', 'Close']
        for col in price_columns:
            if col not in data.columns:
                return False
            if (data[col] < 0).any():
                logger.warning(f"Valores negativos en {col} para {ticker}")
                return False
        
        if (data['High'] < data['Low']).any():
            logger.warning(f"Datos OHLC inválidos para {ticker}")
            return False
            
        return True
    
    def get_data_summary(self) -> pd.DataFrame:
        """Genera un resumen estadístico de los datos descargados"""
        summary_data = []
        
        for ticker, data in self.data_cache.items():
            if not data.empty and 'Close' in data.columns:
                summary = {
                    'Ticker': ticker,
                    'Registros': len(data),
                    'Fecha_Inicio': data.index[0].strftime('%Y-%m-%d'),
                    'Fecha_Fin': data.index[-1].strftime('%Y-%m-%d'),
                    'Precio_Min': float(data['Close'].min()),
                    'Precio_Max': float(data['Close'].max()),
                    'Precio_Ultimo': float(data['Close'].iloc[-1]),
                    'Volumen_Promedio': float(data['Volume'].mean()) if 'Volume' in data.columns else 0
                }
                summary_data.append(summary)
        
        return pd.DataFrame(summary_data)


# Función de conveniencia para uso directo
def download_portfolio_data(tickers: List[str], period: str = "2y") -> Tuple[Dict[str, pd.DataFrame], List[str], List[str]]:
    """Función wrapper para descargar datos del portfolio"""
    ingestion = DataIngestion()
    data = ingestion.download_portfolio_data(tickers, period)
    return data, ingestion.successful_tickers, ingestion.failed_tickers
