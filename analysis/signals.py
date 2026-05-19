"""
SIPA - Indicadores de Estado del Mercado

Este módulo genera etiquetas (BUY/SELL/HOLD) basadas en indicadores técnicos.
Estas etiquetas describen el estado actual del mercado según patrones históricos.
NO son predicciones. El backtest mostró ~33% de accuracy — básicamente azar.

El valor real está en entender el CONTEXTO actual, no en anticipar movimientos.
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
import logging

# Importar configuración
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import SIGNAL_THRESHOLDS

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SignalGenerator:
    """Clase para generar señales de trading basadas en análisis técnico"""
    
    def __init__(self):
        self.thresholds = SIGNAL_THRESHOLDS
    
    def calculate_rsi_signal(self, rsi: float) -> float:
        """
        Calcula señal basada en RSI (sistema aditivo)
        
        Args:
            rsi: Valor del RSI
            
        Returns:
            Puntuación de señal (-30 a +30)
        """
        if pd.isna(rsi):
            return 0
        
        if rsi < 30:
            return 30.0  # Sobreventa fuerte
        elif rsi < 40:
            return 15.0  # Sobreventa leve
        elif rsi < 60:
            return 0.0   # Neutral
        elif rsi < 70:
            return -15.0 # Sobrecompra leve
        else:
            return -30.0 # Sobrecompra fuerte
    
    def calculate_macd_signal(self, macd: float, macd_signal: float, histogram: float) -> float:
        """
        Calcula señal basada en MACD (sistema aditivo)
        
        Args:
            macd: Valor actual del MACD
            macd_signal: Valor actual de la señal MACD
            histogram: Valor actual del histograma MACD
            
        Returns:
            Puntuación de señal (-30 a +30)
        """
        if pd.isna(macd) or pd.isna(macd_signal) or pd.isna(histogram):
            return 0.0
        
        # Detectar cruce reciente (comparar con valor anterior del histograma)
        # Si histograma pasó de negativo a positivo = cruce alcista
        # Si histograma pasó de positivo a negativo = cruce bajista
        
        # Cruce alcista reciente
        if histogram > 0:
            # MACD cruza por encima de señal
            return 30.0
        elif macd > macd_signal:
            # Tendencia alcista (ya cruzó)
            return 15.0
        elif macd < macd_signal:
            # Tendencia bajista
            return -15.0
        else:
            # Cruce bajista reciente
            return -30.0
    
    def calculate_bollinger_signal(self, price: float, bb_upper: float, bb_lower: float, bb_middle: float) -> float:
        """
        Calcula señal basada en Bandas de Bollinger (sistema aditivo)
        
        Args:
            price: Precio actual
            bb_upper: Banda superior
            bb_lower: Banda inferior
            bb_middle: Banda media (SMA)
            
        Returns:
            Puntuación de señal (-20 a +20)
        """
        if pd.isna(price) or pd.isna(bb_upper) or pd.isna(bb_lower) or pd.isna(bb_middle):
            return 0.0
        
        # Calcular tercios de las bandas
        bb_range = bb_upper - bb_lower
        lower_third = bb_lower + bb_range / 3
        upper_third = bb_upper - bb_range / 3
        
        # Precio por debajo de banda inferior (rebote posible)
        if price < bb_lower:
            return 20.0
        # Precio en tercio inferior
        elif price < lower_third:
            return 10.0
        # Precio en tercio superior
        elif price > upper_third:
            return -10.0
        # Precio por encima de banda superior (corrección posible)
        else:
            return -20.0
    
    def calculate_trend_signal(self, price: float, sma_short: float, sma_medium: float, sma_long: float) -> float:
        """
        Calcula señal basada en tendencia de medias móviles (sistema aditivo)
        
        Args:
            price: Precio actual
            sma_short: Media móvil corta (SMA20)
            sma_medium: Media móvil media (SMA50)
            sma_long: Media móvil larga (SMA200)
            
        Returns:
            Puntuación de señal (-20 a +20)
        """
        if pd.isna(price) or pd.isna(sma_short) or pd.isna(sma_medium) or pd.isna(sma_long):
            return 0.0
        
        # Tendencia alcista clara (precio > SMA20 > SMA50)
        if price > sma_short > sma_medium:
            return 20.0
        # Precio por encima de SMA20
        elif price > sma_short:
            return 10.0
        # Precio por debajo de SMA20
        elif price < sma_short:
            return -10.0
        # Tendencia bajista clara (precio < SMA20 < SMA50)
        else:
            return -20.0
    
    def calculate_combined_signal(self, analysis: Dict[str, any]) -> Dict[str, any]:
        """
        Calcula señal combinada para un activo
        
        Args:
            analysis: Análisis técnico completo del activo
            
        Returns:
            Diccionario con señal y componentes
        """
        if 'error' in analysis:
            return {
                'ticker': analysis.get('ticker', 'Unknown'),
                'signal': 'HOLD',
                'score': 0.0,
                'rsi_signal': 0.0,
                'macd_signal': 0.0,
                'bollinger_signal': 0.0,
                'trend_signal': 0.0,
                'reason': 'Error en análisis técnico'
            }
        
        # Extraer valores
        price = analysis.get('current_price', np.nan)
        rsi = analysis.get('rsi', np.nan)
        macd = analysis.get('macd', np.nan)
        macd_signal = analysis.get('macd_signal', np.nan)
        histogram = analysis.get('macd_histogram', np.nan)
        bb_upper = analysis.get('bb_upper', np.nan)
        bb_lower = analysis.get('bb_lower', np.nan)
        bb_middle = analysis.get('bb_middle', np.nan)
        sma_short = analysis.get('sma_20', np.nan)
        sma_medium = analysis.get('sma_50', np.nan)
        sma_long = analysis.get('sma_200', np.nan)
        
        # Calcular señales individuales
        rsi_signal = self.calculate_rsi_signal(rsi)
        macd_signal = self.calculate_macd_signal(macd, macd_signal, histogram)
        bollinger_signal = self.calculate_bollinger_signal(price, bb_upper, bb_lower, bb_middle)
        trend_signal = self.calculate_trend_signal(price, sma_short, sma_medium, sma_long)
        
        # Calcular puntuación combinada (sistema aditivo)
        score = rsi_signal + macd_signal + bollinger_signal + trend_signal
        
        # Determinar etiqueta (umbrales conservadores — recuerda: ~33% accuracy en backtest)
        if score >= 70:
            signal = 'STRONG_BUY'
        elif score >= 45:
            signal = 'BUY'
        elif score <= -70:
            signal = 'STRONG_SELL'
        elif score <= -45:
            signal = 'SELL'
        else:
            signal = 'HOLD'
        
        # FILTRO DE TENDENCIA: Solo BUY si precio > SMA200
        if 'BUY' in signal:
            if not pd.isna(sma_long) and price < sma_long:
                signal = 'HOLD'
        
        # FILTRO DE VOLUMEN: Solo BUY si volumen actual > 1.5x promedio 20 días
        if 'BUY' in signal:
            current_volume = analysis.get('current_volume', 0)
            volume_avg_20 = analysis.get('volume_avg_20', 0)
            if current_volume > 0 and volume_avg_20 > 0:
                if (current_volume / volume_avg_20) < 1.5:
                    signal = 'HOLD'
        
        # Generar razón
        reason = self._generate_signal_reason(
            signal, score, rsi_signal, macd_signal,
            bollinger_signal, trend_signal, rsi, price, bb_upper, bb_lower
        )
        
        DISCLAIMER = (
            "Indicador descriptivo basado en patrones históricos. "
            "NO es una predicción ni recomendación de inversión."
        )
        
        return {
            'ticker': analysis.get('ticker', 'Unknown'),
            'signal': signal,
            'score': round(score, 2),
            'rsi_signal': round(rsi_signal, 2),
            'macd_signal': round(macd_signal, 2),
            'bollinger_signal': round(bollinger_signal, 2),
            'trend_signal': round(trend_signal, 2),
            'reason': reason,
            'disclaimer': DISCLAIMER,
            'current_price': price,
            'rsi': rsi,
            'macd': macd,
            'bb_position': self._get_bb_position(price, bb_upper, bb_lower)
        }
    
    def _get_bb_position(self, price: float, bb_upper: float, bb_lower: float) -> str:
        """Determina posición del precio respecto a Bandas de Bollinger"""
        if pd.isna(price) or pd.isna(bb_upper) or pd.isna(bb_lower):
            return 'Unknown'
        
        if price > bb_upper:
            return 'Above Upper'
        elif price < bb_lower:
            return 'Below Lower'
        else:
            bb_range = bb_upper - bb_lower
            bb_position = (price - bb_lower) / bb_range * 100
            
            if bb_position > 80:
                return 'Upper Zone'
            elif bb_position < 20:
                return 'Lower Zone'
            else:
                return 'Middle Zone'
    
    def _generate_signal_reason(self, signal: str, score: float, rsi_sig: float, 
                             macd_sig: float, bb_sig: float, trend_sig: float,
                             rsi: float, price: float, bb_upper: float, bb_lower: float) -> str:
        """Genera razón explicativa de la señal"""
        
        reasons = []
        
        # RSI (sistema aditivo: -30 a +30)
        if rsi_sig >= 30:
            reasons.append(f"RSI sobreventa fuerte ({rsi:.1f})")
        elif rsi_sig >= 15:
            reasons.append(f"RSI sobreventa leve ({rsi:.1f})")
        elif rsi_sig <= -30:
            reasons.append(f"RSI sobrecompra fuerte ({rsi:.1f})")
        elif rsi_sig <= -15:
            reasons.append(f"RSI sobrecompra leve ({rsi:.1f})")
        
        # MACD (sistema aditivo: -30 a +30)
        if macd_sig >= 30:
            reasons.append("MACD cruce alcista reciente")
        elif macd_sig >= 15:
            reasons.append("MACD tendencia alcista")
        elif macd_sig <= -30:
            reasons.append("MACD cruce bajista reciente")
        elif macd_sig <= -15:
            reasons.append("MACD tendencia bajista")
        
        # Bollinger (sistema aditivo: -20 a +20)
        if bb_sig >= 20:
            reasons.append("Precio below banda inferior")
        elif bb_sig >= 10:
            reasons.append("Precio en tercio inferior")
        elif bb_sig <= -20:
            reasons.append("Precio above banda superior")
        elif bb_sig <= -10:
            reasons.append("Precio en tercio superior")
        
        # Tendencia (sistema aditivo: -20 a +20)
        if trend_sig >= 20:
            reasons.append("Tendencia alcista clara")
        elif trend_sig >= 10:
            reasons.append("Precio above SMA20")
        elif trend_sig <= -20:
            reasons.append("Tendencia bajista clara")
        elif trend_sig <= -10:
            reasons.append("Precio below SMA20")
        
        if not reasons:
            return f"Score {score:.0f} - Indicadores neutrales"
        
        return f"Score {score:.0f} - " + "; ".join(reasons[:3])  # Limitar a 3 razones principales
    
    def generate_portfolio_signals(self, technical_analysis: Dict[str, Dict[str, any]]) -> Dict[str, Dict[str, any]]:
        """
        Genera señales para todo el portfolio
        
        Args:
            technical_analysis: Análisis técnico de todos los activos
            
        Returns:
            Diccionario con señales por ticker
        """
        logger.info(f"🚀 Generando señales para {len(technical_analysis)} activos")
        
        signals = {}
        
        for ticker, analysis in technical_analysis.items():
            try:
                signal_data = self.calculate_combined_signal(analysis)
                signals[ticker] = signal_data
            except Exception as e:
                logger.error(f"Error generando señal para {ticker}: {e}")
                signals[ticker] = {
                    'ticker': ticker,
                    'signal': 'HOLD',
                    'score': 0.0,
                    'reason': f'Error: {str(e)}'
                }
        
        # Contar señales
        signal_counts = {
            'STRONG_BUY': 0,
            'BUY': 0,
            'HOLD': 0,
            'SELL': 0,
            'STRONG_SELL': 0
        }
        
        for signal_data in signals.values():
            signal_type = signal_data.get('signal', 'HOLD')
            signal_counts[signal_type] = signal_counts.get(signal_type, 0) + 1
        
        logger.info(f"✅ Señales generadas: {signal_counts}")
        
        return signals
    
    def print_signals_summary(self, signals: Dict[str, Dict[str, any]]):
        """
        Imprime resumen formateado de señales
        
        Args:
            signals: Diccionario con señales generadas
        """
        print("\n" + "="*80)
        print("📊 SIPA - SEÑALES DE TRADING")
        print("="*80)
        
        # Crear tabla resumen
        summary_data = []
        
        for ticker, signal_data in signals.items():
            signal = signal_data.get('signal', 'HOLD')
            score = signal_data.get('score', 0.0)
            price = signal_data.get('current_price', 0.0)
            rsi = signal_data.get('rsi', 0.0)
            
            # Color según señal
            if signal in ['STRONG_BUY', 'BUY']:
                signal_emoji = '🟢'
            elif signal in ['STRONG_SELL', 'SELL']:
                signal_emoji = '🔴'
            else:
                signal_emoji = '🟡'
            
            summary_data.append({
                'Ticker': ticker,
                'Señal': f"{signal_emoji} {signal}",
                'Score': f"{score:+.1f}",
                'Precio': f"{price:.4f}",
                'RSI': f"{rsi:.1f}",
                'Razón': signal_data.get('reason', 'N/A')[:50] + '...' if len(signal_data.get('reason', '')) > 50 else signal_data.get('reason', 'N/A')
            })
        
        # Ordenar por score (mayor a menor)
        df_summary = pd.DataFrame(summary_data)
        df_summary = df_summary.sort_values('Score', ascending=False)
        
        print(df_summary.to_string(index=False))
        
        # Resumen por tipo de señal
        print(f"\n📈 RESUMEN POR TIPO DE SEÑAL:")
        print("-" * 40)
        
        signal_counts = {}
        for signal_data in signals.values():
            signal = signal_data.get('signal', 'HOLD')
            signal_counts[signal] = signal_counts.get(signal, 0) + 1
        
        # Ordenar por cantidad (mayor a menor)
        for signal, count in sorted(signal_counts.items(), key=lambda x: x[1], reverse=True):
            emoji = {'STRONG_BUY': '🟢', 'BUY': '🟢', 'HOLD': '🟡', 'SELL': '🔴', 'STRONG_SELL': '🔴'}.get(signal, '⚪')
            print(f"{emoji} {signal:12}: {count:2d} activos")
        
        # Top recomendaciones
        print(f"\n🎯 TOP RECOMENDACIONES:")
        print("-" * 40)
        
        top_buy = df_summary[df_summary['Señal'].str.contains('BUY')].head(3)
        if not top_buy.empty:
            for _, row in top_buy.iterrows():
                print(f"🟢 {row['Ticker']:12}: {row['Señal']} (Score: {row['Score']})")
        
        top_sell = df_summary[df_summary['Señal'].str.contains('SELL')].head(2)
        if not top_sell.empty:
            for _, row in top_sell.iterrows():
                print(f"🔴 {row['Ticker']:12}: {row['Señal']} (Score: {row['Score']})")
        
        print("="*80)

# Función de conveniencia
def generate_portfolio_signals(technical_analysis: Dict[str, Dict[str, any]]) -> Dict[str, Dict[str, any]]:
    """
    Función wrapper para generar señales del portfolio
    
    Args:
        technical_analysis: Análisis técnico completo
        
    Returns:
        Señales generadas
    """
    generator = SignalGenerator()
    signals = generator.generate_portfolio_signals(technical_analysis)
    generator.print_signals_summary(signals)
    return signals

if __name__ == "__main__":
    # Test del generador de señales
    from analysis.technical import analyze_portfolio_technical
    from data.ingestion import DataIngestion
    from config import get_all_tickers
    
    # Analizar portfolio técnico
    tickers = get_all_tickers()[:5]  # Limitar para prueba
    ingestion = DataIngestion()
    data = ingestion.download_portfolio_data(tickers, period="2y")
    technical_results = analyze_portfolio_technical(data)
    
    # Generar señales
    signals = generate_portfolio_signals(technical_results)
