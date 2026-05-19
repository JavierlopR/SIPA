"""
SIPA - Análisis Técnico
Calcula indicadores técnicos: RSI, MACD, SMA, Bandas de Bollinger.

NOTA IMPORTANTE sobre las señales generadas:
Los indicadores técnicos describen el estado actual del mercado basándose en
precios históricos. NO predicen el futuro. El backtest del sistema mostró ~33%
de accuracy en señales BUY — esencialmente azar. Úsalos para entender contexto,
no para tomar decisiones de inversión.
"""

import pandas as pd
import numpy as np
import ta
from typing import Dict, List, Optional
import logging

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import TECHNICAL_PARAMS

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class TechnicalAnalysis:
    """
    Clase para análisis técnico de activos financieros.
    
    Todos los DataFrames de entrada deben tener columnas simples
    [Open, High, Low, Close, Volume] — normalizados por DataIngestion.
    """
    
    def __init__(self):
        self.params = TECHNICAL_PARAMS
    
    # ─── Helpers de extracción (columnas simples) ───────────────────────────
    
    def _get_close(self, data: pd.DataFrame) -> pd.Series:
        """Extrae precios de cierre. Espera columnas simples."""
        if 'Close' in data.columns:
            return data['Close'].squeeze()
        raise ValueError(f"Columna 'Close' no encontrada. Columnas: {data.columns.tolist()}")
    
    def _get_high(self, data: pd.DataFrame) -> pd.Series:
        if 'High' in data.columns:
            return data['High'].squeeze()
        raise ValueError("Columna 'High' no encontrada")
    
    def _get_low(self, data: pd.DataFrame) -> pd.Series:
        if 'Low' in data.columns:
            return data['Low'].squeeze()
        raise ValueError("Columna 'Low' no encontrada")
    
    def _get_volume(self, data: pd.DataFrame) -> pd.Series:
        if 'Volume' in data.columns:
            return data['Volume'].squeeze()
        return pd.Series(index=data.index, dtype=float)
    
    # ─── Indicadores individuales ────────────────────────────────────────────

    def calculate_rsi(self, prices: pd.Series, period: int = None) -> pd.Series:
        """Calcula RSI (Relative Strength Index)"""
        if period is None:
            period = self.params['rsi_period']
        try:
            return ta.momentum.RSIIndicator(close=prices, window=period).rsi()
        except Exception as e:
            logger.error(f"Error calculando RSI: {e}")
            return pd.Series(index=prices.index, dtype=float)
    
    def calculate_macd(self, prices: pd.Series, fast=None, slow=None, signal=None) -> Dict[str, pd.Series]:
        """Calcula MACD y sus componentes"""
        fast = fast or self.params['macd_fast']
        slow = slow or self.params['macd_slow']
        signal = signal or self.params['macd_signal']
        try:
            ind = ta.trend.MACD(close=prices, window_fast=fast, window_slow=slow, window_sign=signal)
            return {
                'macd': ind.macd(),
                'signal': ind.macd_signal(),
                'histogram': ind.macd_diff()
            }
        except Exception as e:
            logger.error(f"Error calculando MACD: {e}")
            empty = pd.Series(index=prices.index, dtype=float)
            return {'macd': empty, 'signal': empty, 'histogram': empty}
    
    def calculate_sma(self, prices: pd.Series, period: int) -> pd.Series:
        """Calcula SMA (Simple Moving Average)"""
        try:
            return ta.trend.SMAIndicator(close=prices, window=period).sma_indicator()
        except Exception as e:
            logger.error(f"Error calculando SMA({period}): {e}")
            return pd.Series(index=prices.index, dtype=float)
    
    def calculate_bollinger_bands(self, prices: pd.Series, period=None, std=None) -> Dict[str, pd.Series]:
        """Calcula Bandas de Bollinger"""
        period = period or self.params['bollinger_period']
        std = std or self.params['bollinger_std']
        try:
            bb = ta.volatility.BollingerBands(close=prices, window=period, window_dev=std)
            return {
                'upper': bb.bollinger_hband(),
                'middle': bb.bollinger_mavg(),
                'lower': bb.bollinger_lband()
            }
        except Exception as e:
            logger.error(f"Error calculando Bandas de Bollinger: {e}")
            empty = pd.Series(index=prices.index, dtype=float)
            return {'upper': empty, 'middle': empty, 'lower': empty}
    
    # ─── Análisis completo ───────────────────────────────────────────────────

    def calculate_all_indicators(self, data: pd.DataFrame, ticker: str) -> Dict:
        """
        Calcula todos los indicadores técnicos para un ticker.
        
        Returns:
            Diccionario con series históricas completas de cada indicador.
        """
        min_periods = max(self.params['rsi_period'], self.params['macd_slow'],
                         self.params['sma_long'], self.params['bollinger_period'])
        
        try:
            close = self._get_close(data)
            volume = self._get_volume(data)
        except ValueError as e:
            logger.warning(f"⚠️ {ticker}: {e}")
            return {}
        
        if len(close) < min_periods:
            logger.warning(f"Datos insuficientes para {ticker}: {len(close)} < {min_periods} registros")
            return {}
        
        indicators = {}
        
        # RSI (serie histórica completa)
        indicators['rsi'] = self.calculate_rsi(close)
        
        # MACD (series históricas)
        macd_data = self.calculate_macd(close)
        indicators.update(macd_data)
        
        # Medias móviles (series históricas)
        indicators['sma_short'] = self.calculate_sma(close, self.params['sma_short'])
        indicators['sma_medium'] = self.calculate_sma(close, self.params['sma_medium'])
        indicators['sma_long'] = self.calculate_sma(close, self.params['sma_long'])
        
        # Bandas de Bollinger (series históricas)
        bb_data = self.calculate_bollinger_bands(close)
        indicators.update(bb_data)
        
        # Precio de cierre (serie completa)
        indicators['close_prices'] = close
        
        # Volumen
        indicators['volume'] = volume
        indicators['volume_sma20'] = volume.rolling(window=20).mean()
        
        return indicators
    
    def get_latest_indicator_values(self, indicators: Dict) -> Dict[str, float]:
        """Obtiene el último valor numérico de cada indicador."""
        latest = {}
        for key, series in indicators.items():
            if isinstance(series, pd.Series) and len(series) > 0:
                clean = series.dropna()
                latest[key] = float(clean.iloc[-1]) if len(clean) > 0 else np.nan
            else:
                latest[key] = np.nan
        return latest
    
    def analyze_single_asset(self, data: pd.DataFrame, ticker: str) -> Dict:
        """
        Análisis técnico completo para un activo.
        
        Returns:
            Diccionario con valores actuales de indicadores Y series históricas completas.
        """
        logger.info(f"📈 Analizando {ticker}")
        
        indicators = self.calculate_all_indicators(data, ticker)
        
        if not indicators:
            return {'ticker': ticker, 'error': 'Datos insuficientes para calcular indicadores'}
        
        latest = self.get_latest_indicator_values(indicators)
        
        return {
            'ticker': ticker,
            # Valores actuales (escalares)
            'current_price': latest.get('close_prices', np.nan),
            'rsi': latest.get('rsi', np.nan),
            'macd': latest.get('macd', np.nan),
            'macd_signal': latest.get('signal', np.nan),
            'macd_histogram': latest.get('histogram', np.nan),
            'sma_20': latest.get('sma_short', np.nan),
            'sma_50': latest.get('sma_medium', np.nan),
            'sma_200': latest.get('sma_long', np.nan),
            'bb_upper': latest.get('upper', np.nan),
            'bb_middle': latest.get('middle', np.nan),
            'bb_lower': latest.get('lower', np.nan),
            'current_volume': latest.get('volume', np.nan),
            'volume_avg_20': latest.get('volume_sma20', np.nan),
            # Series históricas completas (para gráficos)
            'indicators_data': indicators
        }
    
    def analyze_portfolio(self, portfolio_data: Dict[str, pd.DataFrame]) -> Dict[str, Dict]:
        """Analiza todos los activos del portfolio."""
        logger.info(f"🚀 Análisis técnico de {len(portfolio_data)} activos")
        
        results = {}
        for ticker, data in portfolio_data.items():
            try:
                if self._is_fixed_income(ticker):
                    results[ticker] = {
                        'ticker': ticker,
                        'error': 'Renta fija — análisis técnico no aplicable',
                        'fixed_income': True
                    }
                else:
                    results[ticker] = self.analyze_single_asset(data, ticker)
            except Exception as e:
                logger.error(f"Error analizando {ticker}: {e}")
                results[ticker] = {'ticker': ticker, 'error': str(e)}
        
        ok = len([r for r in results.values() if 'error' not in r])
        logger.info(f"✅ Análisis completado: {ok}/{len(portfolio_data)} activos")
        return results
    
    def _is_fixed_income(self, ticker: str) -> bool:
        """Verifica si un ticker es de renta fija."""
        from config import PORTFOLIO
        for broker, assets in PORTFOLIO.items():
            if ticker in assets:
                return assets[ticker].get('type') == 'fixed_income'
        fixed_income_patterns = ['BIL.MX', 'GBMGUBLBF.MX']
        return any(p in ticker for p in fixed_income_patterns)
    
    def print_technical_summary(self, results: Dict[str, Dict]):
        """Imprime resumen del análisis técnico."""
        print("\n" + "="*80)
        print("📈 SIPA - INDICADORES TÉCNICOS (descripción del estado actual)")
        print("⚠️  Los indicadores NO predicen el futuro. Backtest: ~33% accuracy.")
        print("="*80)
        
        rows = []
        for ticker, analysis in results.items():
            if 'error' not in analysis:
                rows.append({
                    'Ticker': ticker,
                    'Precio': f"{analysis.get('current_price', 0):.4f}",
                    'RSI': f"{analysis.get('rsi', 0):.1f}",
                    'SMA20': f"{analysis.get('sma_20', 0):.4f}",
                    'SMA50': f"{analysis.get('sma_50', 0):.4f}",
                })
        
        if rows:
            import pandas as pd
            print(pd.DataFrame(rows).to_string(index=False))
        print("="*80)


# Función de conveniencia
def analyze_portfolio_technical(portfolio_data: Dict[str, pd.DataFrame]) -> Dict[str, Dict]:
    """Wrapper para análisis técnico completo del portfolio."""
    analyzer = TechnicalAnalysis()
    results = analyzer.analyze_portfolio(portfolio_data)
    analyzer.print_technical_summary(results)
    return results
