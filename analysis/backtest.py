"""
Módulo de Backtesting para validar el sistema de señales
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import yfinance as yf
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from analysis.technical import TechnicalAnalysis
from analysis.signals import SignalGenerator
import logging

logger = logging.getLogger(__name__)

class BacktestValidator:
    """Clase para validar el sistema de señales mediante backtesting"""
    
    def __init__(self):
        self.results = {}
    
    def run_simple_backtest(self, ticker: str, months: int = 12) -> dict:
        """
        Ejecuta un backtest simple para un ticker
        
        Args:
            ticker: Símbolo del activo
            months: Número de meses hacia atrás para el análisis
            
        Returns:
            Diccionario con resultados del backtest
        """
        try:
            logger.info(f"🔄 Iniciando backtest para {ticker} - últimos {months} meses")
            
            # Descargar datos históricos (usar más de 2 años para evaluación completa)
            # Necesitamos datos hasta hoy para evaluar BUY signals con 30 días futuros
            end_date = datetime.now()
            start_date = end_date - timedelta(days=800)  # Más de 2 años para evaluación
            
            data = yf.download(ticker, start=start_date, end=end_date, progress=False)
            
            if data.empty:
                logger.warning(f"⚠️ No hay datos para {ticker}")
                return {'error': f'No hay datos para {ticker}'}
            
            logger.info(f"📊 Datos descargados: {len(data)} días para {ticker}")
            
            # Verificar que los datos son únicos para este ticker
            try:
                close_values = data['Close'].squeeze()  # Convertir a Series si es DataFrame
                first_price = float(close_values.iloc[0])
                last_price = float(close_values.iloc[-1])
                min_price = float(close_values.min())
                max_price = float(close_values.max())
                
                logger.info(f"🔍 Verificando datos únicos para {ticker}:")
                logger.info(f"   - Primer precio: {first_price:.4f}")
                logger.info(f"   - Último precio: {last_price:.4f}")
                logger.info(f"   - Rango de precios: ${min_price:.4f} - ${max_price:.4f}")
            except Exception as e:
                logger.info(f"🔍 Datos para {ticker}: {len(data)} días (error en verificación: {e})")
            
            # Generar señales diarias
            buy_signals = []
            sell_signals = []
            hold_signals = []
            
            # Analizar cada día (excepto los últimos 30 para dejar espacio de validación)
            ta_analyzer = TechnicalAnalysis()
            # Empezar después de tener suficientes datos para indicadores (200+ días)
            # Terminar 30 días antes del final para poder evaluar señales BUY
            for i in range(200, len(data) - 30):
                try:
                    # Tomar ventana de datos hasta este día
                    window_data = {ticker: data.iloc[:i+1]}
                    
                    # Analizar indicadores técnicos
                    analysis = ta_analyzer.analyze_portfolio(window_data)
                    
                    if ticker in analysis and 'error' not in analysis[ticker]:
                        # Generar señal para este día
                        signal_generator = SignalGenerator()
                        signal_data = signal_generator.generate_portfolio_signals({ticker: analysis[ticker]})
                        
                        if ticker in signal_data:
                            signal = signal_data[ticker]['signal']
                            current_price = analysis[ticker].get('current_price', 0)
                            
                            # Registrar señal
                            signal_date = data.index[i]
                            
                            if 'BUY' in str(signal):
                                # Guardar detalles completos del análisis para BUY signals
                                buy_signals.append({
                                    'date': signal_date,
                                    'price': current_price,
                                    'signal': signal,
                                    'score': signal_data[ticker]['score'],
                                    'rsi': analysis[ticker].get('rsi', 0),
                                    'macd': analysis[ticker].get('macd', 0),
                                    'macd_signal': analysis[ticker].get('macd_signal', 0),
                                    'macd_histogram': analysis[ticker].get('macd_histogram', 0),
                                    'sma_20': analysis[ticker].get('sma_20', 0),
                                    'sma_50': analysis[ticker].get('sma_50', 0),
                                    'sma_200': analysis[ticker].get('sma_200', 0),
                                    'bb_upper': analysis[ticker].get('bb_upper', 0),
                                    'bb_lower': analysis[ticker].get('bb_lower', 0),
                                    'reason': signal_data[ticker]['reason']
                                })
                            elif 'SELL' in str(signal):
                                sell_signals.append({
                                    'date': signal_date,
                                    'price': current_price,
                                    'signal': signal
                                })
                            else:
                                hold_signals.append({
                                    'date': signal_date,
                                    'price': current_price,
                                    'signal': signal
                                })
                
                except Exception as e:
                    continue  # Saltar días con error
            
            # Evaluar señales BUY (las más importantes)
            buy_results = []
            for buy_signal in buy_signals:
                try:
                    buy_date = buy_signal['date']
                    buy_price = buy_signal['price']
                    
                    # Buscar precio 30 días después
                    future_date = buy_date + timedelta(days=30)
                    
                    # Buscar en los mismos datos (que incluyen hasta hoy)
                    future_data = data[data.index >= future_date]
                    if not future_data.empty:
                        # Obtener precio futuro (primer día disponible después de 30 días)
                        close_series = future_data['Close'].squeeze()
                        future_price = float(close_series.iloc[0])
                        buy_price_float = float(buy_price)
                        price_change = ((future_price - buy_price_float) / buy_price_float) * 100
                        
                        buy_results.append({
                            'buy_date': buy_date,
                            'buy_price': buy_price_float,
                            'future_date': future_data.index[0],
                            'future_price': future_price,
                            'price_change_pct': price_change,
                            'profitable': price_change > 0,
                            'days_held': (future_data.index[0] - buy_date).days
                        })
                    else:
                        logger.warning(f"⚠️ No hay datos futuros para BUY signal del {buy_date}")
                
                except Exception as e:
                    logger.warning(f"⚠️ Error evaluando BUY signal: {e}")
                    continue
            
            # Calcular estadísticas
            total_signals = len(buy_signals) + len(sell_signals) + len(hold_signals)
            buy_accuracy = 0
            avg_return = 0
            
            if buy_results:
                profitable_trades = sum(1 for r in buy_results if r['profitable'])
                buy_accuracy = (profitable_trades / len(buy_results)) * 100
                avg_return = sum(r['price_change_pct'] for r in buy_results) / len(buy_results)
            
            results = {
                'ticker': ticker,
                'period_days': len(data),
                'total_signals': total_signals,
                'buy_signals': len(buy_signals),
                'sell_signals': len(sell_signals),
                'hold_signals': len(hold_signals),
                'buy_trades_evaluated': len(buy_results),
                'buy_accuracy_pct': buy_accuracy,
                'buy_signals_detailed': buy_signals,  # Añadir detalles completos
                'buy_results': buy_results,
                'avg_buy_return_pct': avg_return,
                'buy_signals_detail': buy_signals[:5],  # Primeras 5 señales
                'buy_results_detail': buy_results[:5]   # Primeras 5 evaluaciones
            }
            
            logger.info(f"✅ Backtest completado para {ticker}:")
            logger.info(f"   - Señales totales: {total_signals}")
            logger.info(f"   - Señales BUY: {len(buy_signals)}")
            logger.info(f"   - Precisión BUY: {buy_accuracy:.1f}%")
            logger.info(f"   - Retorno promedio BUY: {avg_return:.2f}%")
            
            return results
            
        except Exception as e:
            logger.error(f"❌ Error en backtest para {ticker}: {e}")
            return {'error': str(e)}
    
    def run_portfolio_backtest(self, tickers: list) -> dict:
        """
        Ejecuta backtest para múltiples tickers
        
        Args:
            tickers: Lista de símbolos a analizar
            
        Returns:
            Diccionario con resultados agregados
        """
        logger.info(f"🚀 Iniciando backtest de portafolio para {len(tickers)} tickers")
        
        all_results = {}
        total_buy_signals = 0
        total_buy_trades = 0
        profitable_trades = 0
        all_returns = []
        
        for ticker in tickers:
            result = self.run_simple_backtest(ticker)
            all_results[ticker] = result
            
            if 'error' not in result:
                total_buy_signals += result['buy_signals']
                total_buy_trades += result['buy_trades_evaluated']
                
                # Sumar trades rentables
                if result['buy_results_detail']:
                    profitable_count = sum(1 for r in result['buy_results_detail'] if r['profitable'])
                    profitable_trades += profitable_count
                    
                    # Recolectar todos los retornos
                    returns = [r['price_change_pct'] for r in result['buy_results_detail']]
                    all_returns.extend(returns)
        
        # Calcular estadísticas globales
        overall_accuracy = (profitable_trades / total_buy_trades * 100) if total_buy_trades > 0 else 0
        overall_avg_return = np.mean(all_returns) if all_returns else 0
        
        summary = {
            'tickers_analyzed': len(tickers),
            'total_buy_signals': total_buy_signals,
            'total_buy_trades_evaluated': total_buy_trades,
            'overall_buy_accuracy_pct': overall_accuracy,
            'overall_avg_return_pct': overall_avg_return,
            'individual_results': all_results
        }
        
        logger.info(f"📈 RESUMEN BACKTEST PORTAFOLIO:")
        logger.info(f"   - Tickers analizados: {len(tickers)}")
        logger.info(f"   - Señales BUY totales: {total_buy_signals}")
        logger.info(f"   - Trades evaluados: {total_buy_trades}")
        logger.info(f"   - Precisión global: {overall_accuracy:.1f}%")
        logger.info(f"   - Retorno promedio: {overall_avg_return:.2f}%")
        
        return summary

def print_backtest_results(results: dict):
    """Imprime resultados de backtest de forma legible"""
    
    print("\n" + "="*80)
    print("📊 RESULTADOS DEL BACKTEST")
    print("="*80)
    
    if 'error' in results:
        print(f"❌ Error: {results['error']}")
        return
    
    print(f"📈 Período analizado: {results['period_days']} días")
    print(f"📊 Señales totales: {results['total_signals']}")
    print(f"🟢 Señales BUY: {results['buy_signals']}")
    print(f"🔴 Señales SELL: {results['sell_signals']}")
    print(f"🟡 Señales HOLD: {results['hold_signals']}")
    
    if results['buy_trades_evaluated'] > 0:
        print(f"\n📈 EVALUACIÓN DE SEÑALES BUY:")
        print(f"   - Trades evaluados: {results['buy_trades_evaluated']}")
        print(f"   - Precisión: {results['buy_accuracy_pct']:.1f}%")
        print(f"   - Retorno promedio: {results['avg_buy_return_pct']:.2f}%")
        
        print(f"\n📋 DETALLE DE PRIMERAS SEÑALES BUY:")
        for i, signal in enumerate(results['buy_signals_detail'][:3], 1):
            print(f"   {i}. {signal['date'].strftime('%Y-%m-%d')} - {signal['signal']} @ ${signal['price']:.2f}")
        
        print(f"\n📋 DETALLE DE PRIMEROS RESULTADOS:")
        for i, result in enumerate(results['buy_results_detail'][:3], 1):
            status = "✅" if result['profitable'] else "❌"
            print(f"   {i}. {status} {result['buy_date'].strftime('%Y-%m-%d')} → {result['future_date'].strftime('%Y-%m-%d')}")
            print(f"      ${result['buy_price']:.2f} → ${result['future_price']:.2f} ({result['price_change_pct']:+.2f}%)")
    else:
        print(f"\n⚠️ No se pudieron evaluar señales BUY (insuficientes datos)")
    
    print("="*80)

if __name__ == "__main__":
    # Prueba del backtest
    validator = BacktestValidator()
    
    # Probar con AAPL y SXR8.DE
    tickers = ["AAPL", "SXR8.DE"]
    
    for ticker in tickers:
        result = validator.run_simple_backtest(ticker, months=6)
        print_backtest_results(result)
        print("\n" + "-"*80 + "\n")
