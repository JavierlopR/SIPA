"""
SIPA - Portfolio Tracker
Calcula valores actuales, P&L y conversión de divisas del portfolio
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple, Optional
from datetime import datetime
import logging

# Importar configuración y módulos
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import PORTFOLIO, GLOBAL_CONFIG, FX_TICKERS
from data.ingestion import DataIngestion

# Configurar logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class PortfolioTracker:
    """Clase para tracking y valoración del portfolio"""
    
    def __init__(self):
        self.portfolio_data = {}
        self.fx_rates = {}
        self.latest_prices = {}
        self.portfolio_value = {}
        self.total_portfolio_eur = 0.0
        
    def load_portfolio_data(self, period: str = "2y") -> bool:
        """
        Carga datos históricos de todos los activos del portfolio
        
        Args:
            period: Período de datos históricos
            
        Returns:
            True si la carga fue exitosa
        """
        logger.info("📊 Cargando datos del portfolio...")
        
        # Obtener todos los tickers del portfolio (excluyendo cash)
        tickers = []
        for broker, assets in PORTFOLIO.items():
            for ticker, info in assets.items():
                if not ticker.startswith('_cash'):
                    tickers.append(ticker)
        
        # Descargar datos
        ingestion = DataIngestion()
        self.portfolio_data = ingestion.download_portfolio_data(tickers, period)
        self.latest_prices = ingestion.get_latest_prices()
        
        # Fallback para Physical Silver (PPFD.DE) - hardcode directo
        if 'PPFD.DE' in tickers and ('PPFD.DE' not in self.latest_prices or self.latest_prices['PPFD.DE'] == 0):
            fallback_price = 59.25  # EUR
            self.latest_prices['PPFD.DE'] = fallback_price
            logger.warning(f"⚠️ PPFD.DE usando precio hardcodeado: €{fallback_price:.2f}")
        
        # Fallback para Nintendo (NTO.DE) - hardcode directo
        if 'NTO.DE' in tickers and ('NTO.DE' not in self.latest_prices or self.latest_prices['NTO.DE'] == 0):
            fallback_price = 41.64  # EUR (precio correcto de Frankfurt)
            self.latest_prices['NTO.DE'] = fallback_price
            logger.warning(f"⚠️ NTO.DE usando precio hardcodeado: €{fallback_price:.2f}")
        
        # Descargar tasas de cambio
        fx_pairs = list(FX_TICKERS.values())
        fx_data = ingestion.download_fx_rates(fx_pairs, period)
        
        # Extraer tasas de cambio más recientes
        # ingestion.py ya normaliza a columnas simples, Close es directo
        self.fx_rates = {}
        for pair, data in fx_data.items():
            if not data.empty and 'Close' in data.columns:
                try:
                    rate = float(data['Close'].iloc[-1])
                    if rate > 0:
                        self.fx_rates[pair] = rate
                except Exception as e:
                    logger.warning(f"⚠️ Error extrayendo tasa {pair}: {e}")
        
        logger.info(f"✅ Portfolio cargado: {len(self.portfolio_data)} activos")
        logger.info(f"💱 Tasas de cambio cargadas: {len(self.fx_rates)} pares")
        
        return len(self.portfolio_data) > 0
    
    def convert_to_eur(self, amount: float, from_currency: str) -> float:
        """
        Convierte un monto a EUR usando una sola lógica.
        Esta es la ÚNICA función del proyecto que convierte divisas.
        
        Args:
            amount: Monto a convertir
            from_currency: Moneda de origen (USD, MXN, EUR)
            
        Returns:
            Monto en EUR
        """
        if from_currency == "EUR":
            return amount
        elif from_currency == "USD":
            rate = self.fx_rates.get("EURUSD=X", 1.0)  # EUR/USD da cuántos USD = 1 EUR
            if rate > 0:
                result = amount / rate
                logger.info(f"💱 Conversión USD→EUR: {amount:.2f} USD ÷ {rate:.6f} = {result:.2f} EUR")
                return result
            else:
                logger.warning(f"Tasa EUR/USD inválida: {rate}")
                return amount
        elif from_currency == "MXN":
            rate = self.fx_rates.get("EURMXN=X", 1.0)
            if rate > 0:
                result = amount / rate
                logger.info(f"💱 Conversión MXN→EUR: {amount:.2f} MXN ÷ {rate:.6f} = {result:.2f} EUR")
                return result
            else:
                logger.warning(f"Tasa EUR/MXN inválida: {rate}")
                return amount
        else:
            raise ValueError(f"Moneda no soportada: {from_currency}")
    
    def calculate_position_value(self, ticker: str, quantity: float, currency: str) -> Dict[str, float]:
        """
        Calcula el valor de una posición en su moneda original y en EUR
        
        Args:
            ticker: Símbolo del activo
            quantity: Cantidad de activos
            currency: Moneda del activo
            
        Returns:
            Diccionario con valores calculados
        """
        # Obtener precio actual
        current_price = self.latest_prices.get(ticker, 0.0)
        
        # Si no hay precio, registrar y retornar valores nulos
        if current_price == 0.0:
            logger.warning(f"⚠️ {ticker}: Sin precio actual, excluyendo del cálculo")
            return {
                'ticker': ticker,
                'quantity': quantity,
                'current_price': 0.0,
                'value_original': 0.0,
                'currency': currency,
                'value_eur': 0.0
            }
        
        # Calcular valor en moneda original
        value_original = quantity * current_price
        
        # Convertir a EUR
        value_eur = self.convert_to_eur(value_original, currency)
        
        return {
            'ticker': ticker,
            'quantity': quantity,
            'current_price': current_price,
            'value_original': value_original,
            'currency': currency,
            'value_eur': value_eur
        }
    
    def calculate_portfolio_summary(self) -> pd.DataFrame:
        """
        Calcula el resumen completo del portfolio
        
        Returns:
            DataFrame con resumen de todas las posiciones
        """
        logger.info("📈 Calculando resumen del portfolio...")
        
        summary_data = []
        total_eur = 0.0
        
        # Procesar cada broker
        for broker, assets in PORTFOLIO.items():
            for ticker, info in assets.items():
                
                # Procesar cash
                if ticker.startswith('_cash'):
                    currency = ticker.replace('_cash_', '').upper()
                    cash_amount = info
                    cash_eur = self.convert_to_eur(cash_amount, currency)
                    
                    summary_data.append({
                        'Broker': broker,
                        'Activo': f"CASH {currency}",
                        'Ticker': ticker,
                        'Cantidad': cash_amount,
                        'Moneda': currency,
                        'Precio Actual': 1.0,
                        'Valor Original': cash_amount,
                        'Valor EUR': cash_eur,
                        '% Portfolio': 0.0,  # Se calculará después
                        'Nota': 'Efectivo'
                    })
                    
                    total_eur += cash_eur
                
                # Procesar activos
                else:
                    position_data = self.calculate_position_value(
                        ticker, info['qty'], info['currency']
                    )
                    
                    # Solo incluir si tiene precio válido
                    if position_data['current_price'] > 0:
                        note = info.get('note', '')
                        
                        summary_data.append({
                            'Broker': broker,
                            'Activo': info['name'],
                            'Ticker': ticker,
                            'Cantidad': info['qty'],
                            'Moneda': info['currency'],
                            'Precio Actual': position_data['current_price'],
                            'Valor Original': position_data['value_original'],
                            'Valor EUR': position_data['value_eur'],
                            '% Portfolio': 0.0,  # Se calculará después
                            'Nota': note
                        })
                        
                        total_eur += position_data['value_eur']
                    else:
                        logger.warning(f"⚠️ {ticker}: Excluido del portfolio - sin precio válido")
        
        # Calcular porcentajes
        for row in summary_data:
            if total_eur > 0:
                row['% Portfolio'] = (row['Valor EUR'] / total_eur) * 100
        
        # Guardar total
        self.total_portfolio_eur = total_eur
        
        # Crear DataFrame y ordenar
        df = pd.DataFrame(summary_data)
        df = df.sort_values(['Broker', 'Valor EUR'], ascending=[True, False])
        
        logger.info(f"✅ Portfolio valorizado: {total_eur:,.2f} EUR")
        
        return df
    
    def get_portfolio_by_broker(self) -> Dict[str, pd.DataFrame]:
        """
        Divide el portfolio resumen por broker
        
        Returns:
            Diccionario con DataFrames por broker
        """
        summary_df = self.calculate_portfolio_summary()
        
        broker_data = {}
        for broker in summary_df['Broker'].unique():
            broker_data[broker] = summary_df[summary_df['Broker'] == broker].copy()
        
        return broker_data
    
    def get_asset_allocation(self) -> pd.DataFrame:
        """
        Analiza la asignación por tipo de activo
        
        Returns:
            DataFrame con asignación por categoría
        """
        summary_df = self.calculate_portfolio_summary()
        
        # Categorizar activos
        categories = []
        for _, row in summary_df.iterrows():
            if row['Ticker'].startswith('_cash'):
                category = 'Efectivo'
            elif 'ETF' in row['Activo'] or 'iShares' in row['Activo'] or 'Core' in row['Activo']:
                category = 'ETFs'
            elif 'Gold' in row['Activo'] or 'Silver' in row['Activo'] or 'Oro' in row['Activo']:
                category = 'Metales Preciosos'
            elif 'Fondo' in row['Activo']:
                category = 'Fondos'
            else:
                category = 'Acciones'
            
            categories.append(category)
        
        summary_df['Categoría'] = categories
        
        # Agrupar por categoría
        allocation = summary_df.groupby('Categoría').agg({
            'Valor EUR': 'sum',
            '% Portfolio': 'sum'
        }).sort_values('Valor EUR', ascending=False)
        
        return allocation
    
    def print_portfolio_summary(self):
        """Imprime un resumen formateado del portfolio"""
        summary_df = self.calculate_portfolio_summary()
        
        print("\n" + "="*80)
        print("📊 SIPA - RESUMEN DEL PORTFOLIO")
        print("="*80)
        print(f"💰 Valor Total del Portfolio: {self.total_portfolio_eur:,.2f} EUR")
        print(f"📅 Fecha de Valoración: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"💱 Tasas de cambio: EUR/USD={self.fx_rates.get('EURUSD=X', 0):.4f}, "
              f"EUR/MXN={self.fx_rates.get('EURMXN=X', 0):.4f}")
        
        print("\n📋 DETALLE POR POSICIÓN:")
        print("-" * 80)
        
        # Formatear para impresión
        print_df = summary_df.copy()
        print_df['Precio Actual'] = print_df['Precio Actual'].apply(lambda x: f"{x:,.4f}")
        print_df['Valor Original'] = print_df['Valor Original'].apply(lambda x: f"{x:,.2f}")
        print_df['Valor EUR'] = print_df['Valor EUR'].apply(lambda x: f"{x:,.2f}")
        print_df['% Portfolio'] = print_df['% Portfolio'].apply(lambda x: f"{x:.2f}%")
        
        # Reordenar columnas para mejor visualización
        display_cols = ['Broker', 'Activo', 'Cantidad', 'Moneda', 'Precio Actual', 
                      'Valor EUR', '% Portfolio', 'Nota']
        print_df = print_df[display_cols]
        
        print(print_df.to_string(index=False))
        
        print("\n📊 ASIGNACIÓN POR CATEGORÍA:")
        print("-" * 40)
        allocation = self.get_asset_allocation()
        for category, row in allocation.iterrows():
            print(f"{category:20} {row['Valor EUR']:>12,.2f} EUR ({row['% Portfolio']:>5.2f}%)")
        
        print("="*80)
    
    def export_portfolio_summary(self, filename: str = None) -> str:
        """
        Exporta el resumen del portfolio a CSV
        
        Args:
            filename: Nombre del archivo (opcional)
            
        Returns:
            Nombre del archivo creado
        """
        if filename is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"portfolio_summary_{timestamp}.csv"
        
        summary_df = self.calculate_portfolio_summary()
        summary_df.to_csv(filename, index=False)
        
        logger.info(f"💾 Resumen exportado a {filename}")
        return filename

# Función de conveniencia
def analyze_portfolio() -> PortfolioTracker:
    """
    Función wrapper para análisis completo del portfolio
    
    Returns:
        PortfolioTracker con análisis completo
    """
    tracker = PortfolioTracker()
    
    if tracker.load_portfolio_data():
        tracker.print_portfolio_summary()
        return tracker
    else:
        logger.error("❌ No se pudieron cargar los datos del portfolio")
        return None

if __name__ == "__main__":
    # Test del tracker
    tracker = analyze_portfolio()
