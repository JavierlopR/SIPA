# 📊 SIPA — Portfolio Tracker & Experimento de Análisis Técnico

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/TU_USUARIO/sipa/blob/main/SIPA_Portfolio_Tracker.ipynb)

Un proyecto de aprendizaje sobre finanzas personales y los **límites del análisis técnico**.

## 🎓 La Conclusión Principal

> **No es posible predecir el futuro de una inversión de forma consistente con análisis técnico.**

El backtest realizado sobre nuestro portfolio real demostró:
- **~33% de accuracy** en señales BUY (equivalente al azar)
- **Retorno promedio negativo** siguiendo las señales
- Conclusión: los mercados incorporan la información disponible en el precio

Esto no significa que el proyecto sea un fracaso — **aprendimos exactamente por qué no funciona**, lo cual es conocimiento muy valioso.

## ✅ Lo que sí funciona en SIPA

- Ver todo tu portfolio (GBM México + Trade Republic + Revolut) en un solo lugar
- Valoración en EUR con tipos de cambio en tiempo real
- Entender el contexto actual del precio (RSI, Bollinger, tendencia)
- Dashboard interactivo con gráficos históricos reales

## 🚀 Formas de usar SIPA

### Opción 1: Google Colab (sin instalación)
1. Haz clic en el badge "Open in Colab" arriba
2. Edita el diccionario `PORTFOLIO` con tus posiciones
3. Ejecuta todas las celdas

### Opción 2: Jupyter local
```bash
git clone https://github.com/TU_USUARIO/sipa.git
cd sipa
pip install -r requirements.txt
jupyter notebook SIPA_Portfolio_Tracker.ipynb
```

### Opción 3: Dashboard interactivo
```bash
git clone https://github.com/TU_USUARIO/sipa.git
cd sipa
pip install -r requirements.txt
python run_dashboard.py
# Abre http://localhost:8050
```

## 📁 Estructura del Proyecto

```
sipa/
├── SIPA_Portfolio_Tracker.ipynb  # Notebook principal (Colab/GitHub)
├── run_dashboard.py              # Dashboard interactivo (Dash)
├── config.py                     # Configuración del portfolio
├── data/
│   └── ingestion.py              # Descarga de datos (yfinance)
├── analysis/
│   ├── technical.py              # Indicadores técnicos
│   ├── signals.py                # Generador de etiquetas
│   └── backtest.py               # Validación empírica
├── portfolio/
│   └── tracker.py                # Valoración del portfolio
├── dashboard/
│   └── app.py                    # Dashboard Dash
└── requirements.txt
```

## 📦 Dependencias

```
yfinance >= 1.0.0
pandas >= 2.0.0
numpy >= 1.24.0
ta >= 0.10.0
plotly >= 5.15.0
dash >= 2.14.0              # Solo para el dashboard
dash-bootstrap-components   # Solo para el dashboard
scipy >= 1.10.0
```

## 🔬 Metodología del Backtest

1. Se descargan 2 años de datos históricos
2. Para cada día (desde día 200 hasta 30 días antes del final):
   - Se calculan los indicadores con los datos disponibles hasta ese día
   - Se genera una señal BUY/SELL/HOLD
3. Para cada señal BUY: se mide el precio 30 días después
4. Se calcula el % de señales rentables (accuracy) y el retorno promedio

**Resultado**: ~33% accuracy — no supera el azar esperado del 50%.

## 📚 Recursos para seguir aprendiendo

- *A Random Walk Down Wall Street* — Burton Malkiel
- *The Little Book of Common Sense Investing* — John Bogle  
- *Thinking, Fast and Slow* — Daniel Kahneman

## ⚠️ Aviso Legal

Este proyecto es **únicamente educativo**. No constituye asesoramiento financiero ni recomendación de inversión. Los rendimientos pasados no garantizan rendimientos futuros.

---
*SIPA v2.0 · Python 3.10+ · yfinance · Plotly · Dash*
