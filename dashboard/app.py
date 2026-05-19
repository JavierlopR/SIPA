"""
SIPA - Dashboard Interactivo
Visualización del portfolio y análisis técnico.

APRENDIZAJE CLAVE: Los indicadores técnicos describen el pasado, no predicen el futuro.
Backtest realizado: ~33% accuracy en señales BUY — equivalente al azar.
El valor de SIPA está en la VISIBILIDAD de tu portfolio, no en las señales.
"""

import dash
from dash import dcc, html, Input, Output, dash_table
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime
import logging
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from data.ingestion import DataIngestion
from analysis.technical import analyze_portfolio_technical
from analysis.signals import generate_portfolio_signals
from portfolio.tracker import PortfolioTracker
from config import FX_TICKERS, get_all_tickers

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SIPADashboard:
    """Dashboard principal de SIPA"""

    def __init__(self):
        self.app = dash.Dash(__name__, external_stylesheets=[dbc.themes.CYBORG])
        self.app.title = "SIPA — Portfolio Tracker"
        self.portfolio_data = {}
        self.technical_analysis = {}
        self.signals = {}
        self.portfolio_summary = pd.DataFrame()
        self.tracker = None
        self.setup_layout()
        self.setup_callbacks()

    # ─── Carga de datos ──────────────────────────────────────────────────────

    def load_data(self) -> bool:
        try:
            logger.info("📊 Cargando datos...")
            tickers = get_all_tickers()
            ingestion = DataIngestion()
            self.portfolio_data = ingestion.download_portfolio_data(tickers, period="2y")
            if not self.portfolio_data:
                return False

            self.technical_analysis = analyze_portfolio_technical(self.portfolio_data)
            self.signals = generate_portfolio_signals(self.technical_analysis)

            self.tracker = PortfolioTracker()
            self.tracker.load_portfolio_data()
            self.portfolio_summary = self.tracker.calculate_portfolio_summary()

            logger.info("✅ Datos cargados correctamente")
            return True
        except Exception as e:
            logger.error(f"❌ Error cargando datos: {e}")
            import traceback; logger.error(traceback.format_exc())
            return False

    # ─── Layout ──────────────────────────────────────────────────────────────

    def setup_layout(self):

        learning_panel = dbc.Card([
            dbc.CardHeader(html.H5("🎓 Lo que aprendimos con este experimento", className="mb-0")),
            dbc.CardBody([
                dbc.Row([
                    dbc.Col([
                        html.H6("❌ Lo que no funciona", className="text-danger"),
                        html.Ul([
                            html.Li("Predecir el precio futuro de un activo"),
                            html.Li("Las señales BUY/SELL como guía de trading"),
                            html.Li("El análisis técnico como oráculo del mercado"),
                        ])
                    ], width=4),
                    dbc.Col([
                        html.H6("📊 Lo que sí aporta", className="text-success"),
                        html.Ul([
                            html.Li("Ver tu portfolio completo en un solo lugar"),
                            html.Li("Entender el contexto actual del precio (RSI, Bollinger)"),
                            html.Li("Detectar tendencias históricas recientes"),
                        ])
                    ], width=4),
                    dbc.Col([
                        html.H6("🔬 La evidencia empírica", className="text-warning"),
                        html.Ul([
                            html.Li("Backtest realizado: ~33% accuracy en BUY"),
                            html.Li("Retorno promedio: negativo"),
                            html.Li("Conclusión: los mercados son eficientes"),
                        ])
                    ], width=4),
                ]),
                dbc.Alert([
                    html.Strong("Conclusión: "),
                    "Un mercado eficiente incorpora toda la información disponible en el precio actual. ",
                    "Ningún indicador basado en precios pasados puede predecir el futuro de forma consistente. ",
                    "Este proyecto fue un experimento valioso — aprendimos por qué no funciona."
                ], color="info", className="mb-0 mt-2")
            ])
        ], className="mb-4", color="dark", outline=True)

        self.app.layout = dbc.Container([
            # Header
            dbc.Row([dbc.Col([
                html.H1("📊 SIPA — Portfolio Tracker", className="text-center mt-4 mb-1"),
                html.P("Seguimiento de portfolio personal · Experimento de análisis técnico",
                       className="text-center text-muted mb-4"),
            ])]),

            # Panel educativo
            learning_panel,

            # Botón refresh
            dbc.Row([
                dbc.Col([
                    dbc.Button("🔄 Actualizar Datos", id="refresh-btn", color="primary",
                               className="mb-3", n_clicks=0),
                    html.Span(id="last-update", className="text-muted ms-3 small")
                ])
            ]),

            # Cards por broker
            dbc.Row([
                dbc.Col(dbc.Card([
                    dbc.CardHeader("🇲🇽 GBM México"),
                    dbc.CardBody([html.H3(id="gbm-value", className="text-primary"), html.P(id="gbm-detail", className="small text-muted")])
                ], color="dark", outline=True), width=3),
                dbc.Col(dbc.Card([
                    dbc.CardHeader("🇪🇺 Trade Republic"),
                    dbc.CardBody([html.H3(id="tr-value", className="text-primary"), html.P(id="tr-detail", className="small text-muted")])
                ], color="dark", outline=True), width=3),
                dbc.Col(dbc.Card([
                    dbc.CardHeader("🇬🇧 Revolut"),
                    dbc.CardBody([html.H3(id="rev-value", className="text-primary"), html.P(id="rev-detail", className="small text-muted")])
                ], color="dark", outline=True), width=3),
                dbc.Col(dbc.Card([
                    dbc.CardHeader("💰 Total (EUR)"),
                    dbc.CardBody([html.H3(id="total-value", className="text-success"), html.P(id="total-date", className="small text-muted")])
                ], color="dark", outline=True), width=3),
            ], className="mb-4"),

            # Tabla de posiciones
            dbc.Row([dbc.Col([
                dbc.Card([
                    dbc.CardHeader("📋 Posiciones del Portfolio"),
                    dbc.CardBody([dash_table.DataTable(
                        id="positions-table",
                        columns=[
                            {"name": "Broker", "id": "Broker"},
                            {"name": "Activo", "id": "Activo"},
                            {"name": "Ticker", "id": "Ticker"},
                            {"name": "Moneda", "id": "Moneda"},
                            {"name": "Precio", "id": "Precio Actual"},
                            {"name": "Valor EUR", "id": "Valor EUR"},
                            {"name": "% Portfolio", "id": "% Portfolio"},
                        ],
                        style_cell={'textAlign': 'left', 'backgroundColor': '#1a1a2e', 'color': '#eee', 'fontSize': '13px'},
                        style_header={'backgroundColor': '#16213e', 'fontWeight': 'bold', 'color': '#fff'},
                        style_data_conditional=[{
                            'if': {'row_index': 'odd'},
                            'backgroundColor': '#0f0f23'
                        }],
                        page_size=20,
                    )])
                ], color="dark", outline=True)
            ])], className="mb-4"),

            # Tabla de indicadores
            dbc.Row([dbc.Col([
                dbc.Card([
                    dbc.CardHeader([
                        "🔍 Indicadores de Estado del Mercado ",
                        dbc.Badge("No son predicciones", color="warning", className="ms-2")
                    ]),
                    dbc.CardBody([dash_table.DataTable(
                        id="signals-table",
                        columns=[
                            {"name": "Ticker", "id": "ticker"},
                            {"name": "Estado RSI", "id": "signal"},
                            {"name": "Score", "id": "score"},
                            {"name": "Precio", "id": "price"},
                            {"name": "RSI(14)", "id": "rsi"},
                            {"name": "Contexto", "id": "reason"},
                        ],
                        style_cell={'textAlign': 'left', 'backgroundColor': '#1a1a2e', 'color': '#eee', 'fontSize': '13px'},
                        style_header={'backgroundColor': '#16213e', 'fontWeight': 'bold', 'color': '#fff'},
                        style_data_conditional=[
                            {'if': {'filter_query': '{signal} contains "BUY"', 'column_id': 'signal'}, 'color': '#4ade80'},
                            {'if': {'filter_query': '{signal} contains "SELL"', 'column_id': 'signal'}, 'color': '#f87171'},
                            {'if': {'filter_query': '{signal} = "HOLD"', 'column_id': 'signal'}, 'color': '#fbbf24'},
                        ],
                        page_size=15,
                    )])
                ], color="dark", outline=True)
            ])], className="mb-4"),

            # Gráfico técnico
            dbc.Row([dbc.Col([
                dbc.Card([
                    dbc.CardHeader("📈 Análisis Técnico — Historial de Indicadores"),
                    dbc.CardBody([
                        dcc.Dropdown(
                            id="ticker-dropdown",
                            options=[],
                            value=None,
                            placeholder="Selecciona un activo...",
                            className="mb-3",
                            style={'backgroundColor': '#1a1a2e', 'color': '#eee'}
                        ),
                        dcc.Graph(id="technical-chart", style={"height": "600px"}),
                        html.P(
                            "⚠️ Las líneas de indicadores muestran el estado histórico, "
                            "no predicen el precio futuro.",
                            className="text-muted small mt-2 text-center"
                        )
                    ])
                ], color="dark", outline=True)
            ])], className="mb-4"),

            # Footer
            dbc.Row([dbc.Col([
                html.Hr(),
                html.P("SIPA v2.0 — Portfolio Tracker & Experimento de Análisis Técnico",
                       className="text-center text-muted small")
            ])])

        ], fluid=True)

    # ─── Callbacks ───────────────────────────────────────────────────────────

    def setup_callbacks(self):

        @self.app.callback(
            [Output("positions-table", "data"),
             Output("signals-table", "data"),
             Output("gbm-value", "children"), Output("gbm-detail", "children"),
             Output("tr-value", "children"), Output("tr-detail", "children"),
             Output("rev-value", "children"), Output("rev-detail", "children"),
             Output("total-value", "children"), Output("total-date", "children"),
             Output("ticker-dropdown", "options"),
             Output("last-update", "children")],
            [Input("refresh-btn", "n_clicks")]
        )
        def update_dashboard(n_clicks):
            if not self.portfolio_data or n_clicks > 0:
                if not self.load_data():
                    empty = []
                    return empty, empty, "—", "Sin datos", "—", "Sin datos", "—", "Sin datos", "—", "—", [], "Error al cargar"

            # ── Tabla posiciones ──────────────────────────────────────────
            positions_data = []
            if not self.portfolio_summary.empty:
                for _, row in self.portfolio_summary.iterrows():
                    positions_data.append({
                        "Broker": row["Broker"],
                        "Activo": row["Activo"],
                        "Ticker": row["Ticker"],
                        "Moneda": row["Moneda"],
                        "Precio Actual": f"{row['Precio Actual']:,.4f}",
                        "Valor EUR": f"€{row['Valor EUR']:,.2f}",
                        "% Portfolio": f"{row['% Portfolio']:.1f}%",
                    })

            # ── Tabla indicadores ─────────────────────────────────────────
            fixed_income = ['GBMGUBLBF.MX', 'BIL.MX']
            signals_data = []
            for ticker, sig in self.signals.items():
                if ticker in fixed_income:
                    continue
                analysis = self.technical_analysis.get(ticker, {})
                if 'error' in analysis:
                    continue
                signals_data.append({
                    "ticker": ticker,
                    "signal": sig.get("signal", "—"),
                    "score": f"{sig.get('score', 0):+.0f}",
                    "price": f"{sig.get('current_price', 0):.4f}",
                    "rsi": f"{sig.get('rsi', 0):.1f}" if sig.get('rsi') else "—",
                    "reason": sig.get("reason", "")[:60],
                })
            signals_data.sort(key=lambda x: float(x["score"]), reverse=True)

            # ── Valores por broker ────────────────────────────────────────
            gbm_mxn = gbm_n = tr_eur = tr_n = rev_eur = rev_n = total = 0
            if not self.portfolio_summary.empty:
                for _, row in self.portfolio_summary.iterrows():
                    b, v_orig, v_eur, cur = row["Broker"], row["Valor Original"], row["Valor EUR"], row["Moneda"]
                    total += v_eur
                    if b == "GBM_Mexico":
                        gbm_mxn += v_orig if cur == "MXN" else v_eur * (self.tracker.fx_rates.get("EURMXN=X", 20))
                        gbm_n += 1
                    elif b == "Trade_Republic":
                        tr_eur += v_eur; tr_n += 1
                    elif b == "Revolut":
                        rev_eur += v_eur; rev_n += 1

            ticker_options = [{"label": t, "value": t} for t in sorted(self.portfolio_data.keys())]
            ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            return (
                positions_data, signals_data,
                f"${gbm_mxn:,.0f} MXN", f"{gbm_n} posiciones",
                f"€{tr_eur:,.2f}", f"{tr_n} posiciones",
                f"€{rev_eur:,.2f}", f"{rev_n} posiciones",
                f"€{total:,.2f}", f"Valorado: {ts}",
                ticker_options,
                f"Última actualización: {ts}"
            )

        @self.app.callback(
            Output("technical-chart", "figure"),
            [Input("ticker-dropdown", "value")]
        )
        def update_chart(ticker):
            if not ticker or ticker not in self.portfolio_data:
                fig = go.Figure()
                fig.update_layout(template="plotly_dark", title="Selecciona un activo para ver su análisis técnico")
                return fig

            data = self.portfolio_data[ticker]
            analysis = self.technical_analysis.get(ticker, {})

            if 'error' in analysis or 'indicators_data' not in analysis:
                fig = go.Figure()
                fig.update_layout(template="plotly_dark", title=f"{ticker} — Sin datos suficientes")
                return fig

            ind = analysis['indicators_data']
            close = ind.get('close_prices', data.get('Close', pd.Series()))

            # 3 subgráficos: precio + indicadores, RSI, volumen
            fig = make_subplots(
                rows=3, cols=1,
                shared_xaxes=True,
                vertical_spacing=0.04,
                row_heights=[0.55, 0.25, 0.20],
                subplot_titles=(
                    f"{ticker} — Precio + Indicadores",
                    "RSI(14)  [≥70 sobrecompra | ≤30 sobreventa]",
                    "Volumen"
                )
            )

            # ── Velas + indicadores de precio ────────────────────────────
            fig.add_trace(go.Candlestick(
                x=data.index,
                open=data['Open'], high=data['High'],
                low=data['Low'], close=data['Close'],
                name="Precio", showlegend=False,
                increasing_line_color='#4ade80', decreasing_line_color='#f87171'
            ), row=1, col=1)

            # SMA 20
            sma20 = ind.get('sma_short')
            if sma20 is not None and not sma20.dropna().empty:
                fig.add_trace(go.Scatter(x=sma20.index, y=sma20, name="SMA20",
                    line=dict(color='#fbbf24', width=1.5)), row=1, col=1)

            # SMA 50
            sma50 = ind.get('sma_medium')
            if sma50 is not None and not sma50.dropna().empty:
                fig.add_trace(go.Scatter(x=sma50.index, y=sma50, name="SMA50",
                    line=dict(color='#60a5fa', width=1.5)), row=1, col=1)

            # SMA 200
            sma200 = ind.get('sma_long')
            if sma200 is not None and not sma200.dropna().empty:
                fig.add_trace(go.Scatter(x=sma200.index, y=sma200, name="SMA200",
                    line=dict(color='#c084fc', width=1.5, dash='dash')), row=1, col=1)

            # Bandas de Bollinger
            bb_up = ind.get('upper')
            bb_lo = ind.get('lower')
            if bb_up is not None and bb_lo is not None:
                fig.add_trace(go.Scatter(
                    x=bb_up.index, y=bb_up, name="BB Upper",
                    line=dict(color='rgba(156,163,175,0.5)', width=1, dash='dot'),
                    showlegend=True
                ), row=1, col=1)
                fig.add_trace(go.Scatter(
                    x=bb_lo.index, y=bb_lo, name="BB Lower",
                    fill='tonexty', fillcolor='rgba(156,163,175,0.07)',
                    line=dict(color='rgba(156,163,175,0.5)', width=1, dash='dot'),
                    showlegend=True
                ), row=1, col=1)

            # ── RSI histórico ────────────────────────────────────────────
            rsi_series = ind.get('rsi')
            if rsi_series is not None and not rsi_series.dropna().empty:
                rsi_clean = rsi_series.dropna()
                # Colorear por zona
                colors = ['#f87171' if v >= 70 else '#4ade80' if v <= 30 else '#94a3b8'
                          for v in rsi_clean]
                fig.add_trace(go.Scatter(
                    x=rsi_clean.index, y=rsi_clean,
                    mode='lines', name="RSI(14)",
                    line=dict(color='#a78bfa', width=1.5)
                ), row=2, col=1)
                # Zonas de referencia
                for level, color, label in [(70, 'rgba(248,113,113,0.3)', 'Sobrecompra'),
                                             (30, 'rgba(74,222,128,0.3)', 'Sobreventa'),
                                             (50, 'rgba(148,163,184,0.1)', '')]:
                    fig.add_hline(y=level, line_dash="dash", line_color=color,
                                  row=2, col=1, annotation_text=label if label else None,
                                  annotation_position="left")

            # ── Volumen ──────────────────────────────────────────────────
            volume = ind.get('volume', data.get('Volume', pd.Series()))
            vol_sma = ind.get('volume_sma20')
            if volume is not None and len(volume) > 0:
                fig.add_trace(go.Bar(
                    x=volume.index, y=volume,
                    name="Volumen", marker_color='rgba(148,163,184,0.4)',
                    showlegend=False
                ), row=3, col=1)
                if vol_sma is not None and not vol_sma.dropna().empty:
                    fig.add_trace(go.Scatter(
                        x=vol_sma.index, y=vol_sma, name="Vol SMA20",
                        line=dict(color='#fbbf24', width=1)
                    ), row=3, col=1)

            fig.update_layout(
                template="plotly_dark",
                height=650,
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
                xaxis_rangeslider_visible=False,
                margin=dict(l=10, r=10, t=60, b=10),
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(15,15,35,1)',
            )

            return fig

    def run(self, debug=False, port=8050):
        logger.info(f"🚀 SIPA Dashboard en http://localhost:{port}")
        self.app.run(debug=debug, port=port, host='0.0.0.0')


def main():
    dashboard = SIPADashboard()
    dashboard.run(debug=True)


if __name__ == "__main__":
    main()
