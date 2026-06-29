"""Configuration settings for the Financial Market Microstructure Analysis pipeline."""

import os
from typing import Dict, List

# Core configuration
RANDOM_SEED: int = 99
TICK_SAMPLES: int = 1000
INITIAL_CAPITAL: float = 100000.0  # ₹100,000
TRADE_SIZE: int = 10  # 10 shares

STOCKS: List[str] = ['RELIANCE', 'TCS', 'INFY', 'HDFC', 'WIPRO']

# Exchange locations and mappings
EXCHANGE_COORDS: Dict[str, List[float]] = {
    'NSE Mumbai':   [18.9220, 72.8347],
    'BSE Mumbai':   [18.9349, 72.8361],
    'MCX Mumbai':   [19.0760, 72.8777],
    'NCDEX Delhi':  [28.6139, 77.2090],
    'CSE Chennai':  [13.0827, 80.2707],
}

STOCK_TO_EXCHANGE: Dict[str, str] = {
    'RELIANCE': 'NSE Mumbai',
    'TCS': 'BSE Mumbai',
    'INFY': 'MCX Mumbai',
    'HDFC': 'NCDEX Delhi',
    'WIPRO': 'CSE Chennai',
}

# Directories
BASE_DIR: str = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR: str = os.path.join(BASE_DIR, 'data')
OUTPUTS_DIR: str = os.path.join(BASE_DIR, 'outputs')

# Ensure directories exist
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(OUTPUTS_DIR, exist_ok=True)

# Output File Paths
OHLCV_BARS_CSV: str = os.path.join(OUTPUTS_DIR, 'ohlcv_bars.csv')
PORTFOLIO_RESULTS_CSV: str = os.path.join(OUTPUTS_DIR, 'portfolio_results.csv')
PNL_SUMMARY_CSV: str = os.path.join(OUTPUTS_DIR, 'pnl_summary.csv')
MARKET_CHART_PNG: str = os.path.join(OUTPUTS_DIR, 'market_chart.png')
MARKET_MAP_HTML: str = os.path.join(OUTPUTS_DIR, 'market_map.html')
