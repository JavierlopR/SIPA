# -*- coding: utf-8 -*-
"""
SIPA -- Script de inicio
Ejecuta el dashboard de portfolio tracker.
Uso: python run_dashboard.py
"""

import sys
import os

# Forzar UTF-8 en la consola de Windows
sys.stdout.reconfigure(encoding='utf-8', errors='replace')
sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Asegurar que el directorio del proyecto esta en el path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)


def check_dependencies():
    """Verifica que las dependencias necesarias estan instaladas."""
    required = ['yfinance', 'pandas', 'numpy', 'ta', 'plotly', 'dash', 'dash_bootstrap_components']
    missing = []
    for pkg in required:
        try:
            __import__(pkg)
        except ImportError:
            missing.append(pkg)

    if missing:
        print(f"[ERROR] Paquetes faltantes: {', '.join(missing)}")
        print(f"  Ejecuta: pip install -r requirements.txt")
        sys.exit(1)

    print("[OK] Dependencias verificadas")


def main():
    print("=" * 60)
    print("SIPA -- Portfolio Tracker & Experimento de Analisis Tecnico")
    print("=" * 60)

    check_dependencies()

    from dashboard.app import SIPADashboard

    print("\n[INFO] Iniciando dashboard...")
    print("  Abre tu navegador en: http://localhost:8050")
    print("  Presiona CTRL+C para detener\n")

    dashboard = SIPADashboard()
    dashboard.run(debug=False, port=8050)


if __name__ == "__main__":
    main()
