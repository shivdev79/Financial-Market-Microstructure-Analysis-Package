"""Automated verification and unit testing suite for the Financial Market Microstructure Analysis pipeline."""

import os
import unittest
import pandas as pd
import numpy as np

# Adjust path to import config
sys_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import sys
if sys_path not in sys.path:
    sys.path.insert(0, sys_path)

from src import config
from src import utils
from src.task2_strategy import moving_average


class TestMarketPipeline(unittest.TestCase):

    def setUp(self):
        """Set up paths for outputs to verify."""
        self.ohlcv_path = config.OHLCV_BARS_CSV
        self.portfolio_path = config.PORTFOLIO_RESULTS_CSV
        self.pnl_path = config.PNL_SUMMARY_CSV
        self.chart_path = config.MARKET_CHART_PNG
        self.map_path = config.MARKET_MAP_HTML

    def test_task1_etl_outputs(self):
        """Verify the correctness of the generated OHLCV bars."""
        # Check file exists and is not empty
        utils.validate_file_exists(self.ohlcv_path)
        
        df = pd.read_csv(self.ohlcv_path)
        
        # Verify required columns
        required_cols = ['timestamp', 'symbol', 'open', 'high', 'low', 'close', 'volume']
        utils.validate_dataframe_columns(df, required_cols, "OHLCV Bars")
        
        # 1. No NaN timestamps
        self.assertTrue(df['timestamp'].notna().all(), "Found NaT/NaN timestamps!")
        
        # 2. No NaN prices or volume
        self.assertTrue(df['open'].notna().all(), "Found NaN in open prices!")
        self.assertTrue(df['high'].notna().all(), "Found NaN in high prices!")
        self.assertTrue(df['low'].notna().all(), "Found NaN in low prices!")
        self.assertTrue(df['close'].notna().all(), "Found NaN in close prices!")
        self.assertTrue(df['volume'].notna().all(), "Found NaN in volumes!")
        
        # 3. Volume must be strictly positive integers
        self.assertTrue(df['volume'].dtype in (np.int64, np.int32), "Volume is not integer type!")
        self.assertTrue((df['volume'] > 0).all(), "Found volume <= 0 rows!")
        
        # 4. Standardised ticker symbols (UPPERCASE)
        self.assertTrue(df['symbol'].str.isupper().all(), "Found non-uppercase ticker symbols!")
        
        # 5. Price sanity check: No negative prices or circuit breaker spikes (999999)
        self.assertTrue((df['open'] > 0).all(), "Found price <= 0!")
        self.assertTrue((df['close'] < 999999).all(), "Found uncapped circuit breaker (999999) values!")
        
        print("SUCCESS: Task 1 (ETL) verification passed successfully!")

    def test_task2_strategy_outputs(self):
        """Verify moving average logic and portfolio simulation outputs."""
        # Test moving_average function with known input
        prices = [10.0, 12.0, 14.0, 16.0, 18.0, 20.0]
        # window 3 MA should be [None, None, 12.0, 14.0, 16.0, 18.0]
        ma_3 = moving_average(prices, 3)
        self.assertEqual(ma_3[:2], [None, None])
        self.assertEqual(ma_3[2], 12.0)
        self.assertEqual(ma_3[5], 18.0)
        
        # Check files exist
        utils.validate_file_exists(self.portfolio_path)
        utils.validate_file_exists(self.pnl_path)
        
        df_portfolio = pd.read_csv(self.portfolio_path)
        df_summary = pd.read_csv(self.pnl_path)
        
        # Verify columns
        utils.validate_dataframe_columns(
            df_portfolio, 
            ['timestamp', 'symbol', 'close', 'fast_ma', 'slow_ma', 'signal', 'executed_signal', 'position', 'cash', 'holdings_value', 'total_value', 'pnl'],
            "Portfolio Results"
        )
        utils.validate_dataframe_columns(
            df_summary,
            ['symbol', 'initial_capital', 'final_portfolio_value', 'total_pnl', 'pnl_percentage', 'trades_count'],
            "P&L Summary"
        )
        
        # Check initial capital
        self.assertTrue((df_summary['initial_capital'] == 100000.0).all())
        
        # Check that no leverage was used (cash cannot be negative)
        self.assertTrue((df_portfolio['cash'] >= 0.0).all(), "Found negative cash balance (leverage used)!")
        
        # Check that no short selling was allowed (position cannot be negative)
        self.assertTrue((df_portfolio['position'] >= 0).all(), "Found negative position (short selling occurred)!")
        
        # Verify ranking order (total_pnl descending)
        pnl_values = df_summary['total_pnl'].tolist()
        self.assertEqual(pnl_values, sorted(pnl_values, reverse=True), "P&L Summary is not ranked from highest to lowest P&L!")
        
        print("SUCCESS: Task 2 (Strategy & DSA) verification passed successfully!")

    def test_task3_visualization_outputs(self):
        """Verify the generated Matplotlib PNG dashboard."""
        utils.validate_file_exists(self.chart_path)
        
        # Check file size is significant (indicates high-quality dashboard)
        file_size = os.path.getsize(self.chart_path)
        self.assertTrue(file_size > 50000, f"Market chart image size is too small ({file_size} bytes).")
        
        print("SUCCESS: Task 3 (Visualization) verification passed successfully!")

    def test_task4_map_outputs(self):
        """Verify the generated Folium HTML map."""
        utils.validate_file_exists(self.map_path)
        
        # Read file contents and check for folium JS and custom tooltips
        with open(self.map_path, 'r', encoding='utf-8') as f:
            content = f.read()
            
        self.assertIn("folium", content.lower(), "Folium libraries not found in HTML output!")
        self.assertIn("heat", content.lower(), "Heatmap layer script not found in HTML output!")
        
        # Check that coordinates are present
        for coord in config.EXCHANGE_COORDS.values():
            # Check for the integer/float parts of the lat and lon (coarsely)
            lat_str = f"{coord[0]:.2f}"[:-1] # Check prefix
            lon_str = f"{coord[1]:.2f}"[:-1]
            self.assertTrue(lat_str in content or f"{coord[0]}" in content, f"Latitude {coord[0]} not found in map HTML.")
            
        print("SUCCESS: Task 4 (Exchange Map) verification passed successfully!")


if __name__ == '__main__':
    unittest.main()
