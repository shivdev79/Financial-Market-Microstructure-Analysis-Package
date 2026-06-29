# Financial Market Microstructure Analysis Pipeline

[![Python Version](https://img.shields.io/badge/python-3.8%2B-blue.svg)](https://www.python.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Build Status](https://img.shields.io/badge/tests-passing-brightgreen.svg)](#testing-and-verification)

A production-quality Financial Market Microstructure Analysis pipeline designed for high-frequency trading desks and quant researchers. This system simulates intraday tick data, injects and cleans data quality anomalies, evaluates a list-based dual moving average crossover strategy, generates professional dark-themed analytical charts, and interactive geospatial mapping of Indian financial exchanges.

---

## Project Structure

```
financial-market-microstructure/
├── README.md                 # Project documentation and developer guide
├── requirements.txt          # Python library dependencies
├── .gitignore                # Git ignore configuration
├── main.py                   # Main pipeline orchestrator
├── app.py                    # Flask Web Server and API backend
├── data/                     # Raw or simulated datasets
├── outputs/                  # Pipeline execution artifacts
│   ├── ohlcv_bars.csv        # 1-minute aggregated bars (Task 1)
│   ├── portfolio_results.csv # Step-by-step trading simulation log (Task 2)
│   ├── pnl_summary.csv       # Summary performance ranked by P&L (Task 2)
│   ├── market_chart.png      # 4-panel professional trading dashboard (Task 3)
│   └── market_map.html       # Interactive Folium exchange activity map (Task 4)
├── notebooks/                # Exploratory notebooks
├── src/                      # Source code package
│   ├── __init__.py           # Package marker
│   ├── config.py             # System configuration, constants, and paths
│   ├── utils.py              # File validations, formatting, and currency utilities
│   ├── task1_etl.py          # Tick data generator and data-cleaning engine
│   ├── task2_strategy.py     # DSA-optimized dual moving average strategy
│   ├── task3_visualization.py# High-DPI dashboard plotting engine
│   └── task4_exchange_map.py # Geospatial Folium visualizer
├── templates/                # HTML templates for the frontend
│   └── index.html            # Premium dark-theme dashboard page
└── tests/                    # Verification suite
    └── test_pipeline.py      # Automated unit testing suite
```

---

## System Architecture

```mermaid
flowchart TD
    Raw[Raw Tick Data Sim] -->|Noise Injected| T1[Task 1: ETL Pipeline]
    T1 -->|Data Quality Cleaning| T1_Agg[1-Min OHLCV Bars]
    T1_Agg -->|ohlcv_bars.csv| T2[Task 2: Trading Strategy]
    T2 -->|Pure Python List MAs| T2_Sim[Crossover Portfolio Simulation]
    T2_Sim -->|portfolio_results.csv & pnl_summary.csv| T3[Task 3: Dashboard]
    T1_Agg -->|Vol & Volatility Aggregation| T4[Task 4: Folium Map]
    df_ticks[Cleaned Ticks] -->|Jittered Coords| T4
    T3 -->|market_chart.png| Dashboard[High-DPI 4-Panel Visualization]
    T4 -->|market_map.html| InteractiveMap[Geospatial Activity HeatMap]
```

---

## Detailed Features

### 1. Tick Data ETL Pipeline (`src/task1_etl.py`)
- **Data Quality Rectification**: Processes 1,000 tick records to resolve the following issues in exact order:
  - Drops rows with missing (`NaT`) timestamps.
  - Drops rows with stale ticks (`volume == 0`).
  - Standardizes stock ticker symbols to uppercase (`UPPER`).
  - Cleans price anomalies by replacing `-1` (bad feed signal) with `NaN`, and capping circuit breaker spikes (`999999`) to the $3\sigma$ upper bound computed dynamically per stock.
  - Resolves remaining missing prices via forward-fill (`ffill`), with a backward-fill (`bfill`) fallback.
  - Normalizes string volumes (e.g., `'1200K'` converted to float, scaled by 1,000, and cast to `int`).
- **Bid-Ask Derivation**: Synthesizes bid/ask quote prices from clean transacted prices using a randomized spread between $0.1\%$ and $0.3\%$ ($Spread = Price \times SpreadPercentage$).
- **Aggregator**: Computes 1-minute OHLCV bars (`outputs/ohlcv_bars.csv`) by flooring timestamps to the nearest minute.

### 2. Moving Average Trading Strategy (`src/task2_strategy.py`)
- **DSA Constraint**: Custom-built Simple Moving Average (SMA) engine written using pure Python lists and loops. Absolutely no `pandas.rolling()`, `numpy`, or `TA-Lib` functions are used.
- **Signal Generator**: Evaluates a Dual Moving Average Crossover Strategy (Fast MA window = 5, Slow MA window = 20):
  - **BUY** signal: Fast MA crosses above Slow MA ($Fast_{t-1} \le Slow_{t-1}$ and $Fast_t > Slow_t$).
  - **SELL** signal: Fast MA crosses below Slow MA ($Fast_{t-1} \ge Slow_{t-1}$ and $Fast_t < Slow_t$).
- **Trading Simulator**: Simulates independent trading for all 5 assets starting with `INR 100,000` capital and a trade size of `10 shares` per signal.
- **Risk Management Controls**: Implements zero-leverage bounds (prevents cash going negative) and prohibits short-selling (limits sells to owned inventory).
- **Ranking Output**: Exports detailed logs (`outputs/portfolio_results.csv`) and performance metrics (`outputs/pnl_summary.csv`), ranked from highest to lowest P&L.

### 3. Professional Market Visualization (`src/task3_visualization.py`)
Generates a publication-grade dark-themed dashboard (`outputs/market_chart.png`) matching institutional research interfaces, featuring exactly four panels:
- **Panel 1: Custom Candlestick Chart**: Draws candles manually using low-high wicks (`vlines`) and color-coded open-close rectangular bodies (`bar`) for the top-performing asset (e.g., `RELIANCE`).
- **Panel 2: Volume Bars**: Synchronized volume bars color-matched to the candlestick direction.
- **Panel 3: Portfolio curves**: Equity curve timeline tracking total valuation for all 5 simulated assets.
- **Panel 4: Correlation Heatmap**: Color-coded matrix representing `np.corrcoef` on close prices, fully annotated.

### 4. Exchange Activity Map (`src/task4_exchange_map.py`)
Maps volume and volatility coordinates across major Indian financial centers (`outputs/market_map.html`):
- **Asset Exchange Allocation**:
  - `RELIANCE` $\rightarrow$ NSE Mumbai
  - `TCS` $\rightarrow$ BSE Mumbai
  - `INFY` $\rightarrow$ MCX Mumbai
  - `HDFC` $\rightarrow$ NCDEX Delhi
  - `WIPRO` $\rightarrow$ CSE Chennai
- **Visual Mapping Markers**:
  - **Circle Markers**: Plotted at exact exchange coordinates.
    - Radius scaled by total volume (`total_volume / 100,000`).
    - Color indicator: **Red** if exchange price volatility is above median volatility, **Green** otherwise.
    - Custom HTML tooltips providing details of the exchange, stock listed, volume, and volatility in INR.
  - **Jittered Heatmap**: HeatMap layer displaying density of trading records using coordinates jittered by $\pm0.02$ degrees to represent trading activity dispersion.

### 5. Web Frontend Dashboard (`app.py` & `templates/index.html`)
- **Flask Server Backend**: Handles API requests to load performance rankings, sample OHLCV logs, and runs the main pipeline programmatically inside a background process.
- **Interactive Dashboard**: Premium dark-theme UI built with glassmorphic cards, featuring a live trading leaderboard, high-DPI custom charts, an interactive Leaflet exchange activity heatmap, and a scrolling live pipeline runtime console monitor.

---

## Installation & Setup

1. **Clone the repository**:
   ```bash
   git clone https://github.com/your-username/financial-market-microstructure.git
   cd financial-market-microstructure
   ```

2. **Set up a Virtual Environment** (Recommended):
   ```bash
   python -m venv venv
   # On Windows
   venv\Scripts\activate
   # On macOS/Linux
   source venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

---

## Usage

### 1. End-to-End Orchestrated Pipeline
Execute the full workflow from data simulation, ETL cleaning, trading strategy, dashboard creation, to mapping:
```bash
python main.py
```

### 2. Run Individual Modules
Every module is independently executable to support debugging or partial pipeline runs:
```bash
# Run ETL Pipeline only
python -m src.task1_etl

# Run MA Strategy Simulation only
python -m src.task2_strategy

# Generate Matplotlib dashboard only
python -m src.task3_visualization

# Generate Exchange Map only
python -m src.task4_exchange_map

### 3. Start Web Frontend Dashboard
Launch the interactive web interface locally:
```bash
python app.py
```
Then, open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your web browser. You can run the entire pipeline directly from the dashboard and monitor progress in real-time.
```

---

## Testing and Verification

To verify that the system satisfies all hackathon requirements, run the automated unit testing suite:
```bash
python -m unittest tests.test_pipeline
```
All tests verify file existence, columns, absence of NaN values, data type constraints, zero-leverage bounds, non-negative positions, ranking order, and HTML integrity.

---

## Future Improvements
- **Execution Slippage & Transaction Costs**: Incorporate commission rates, broker fees, and market impact models to simulate a more realistic P&L.
- **Dynamic Parameter Tuning**: Implement automated window optimization using walk-forward analysis or genetic algorithms to maximize trading metrics.
- **Real-Time Data Integration**: Adapt the ETL module to ingest live websockets streaming raw L2 order book data.

---

## License
Distributed under the MIT License. See `LICENSE` or contact team contributors for details.
