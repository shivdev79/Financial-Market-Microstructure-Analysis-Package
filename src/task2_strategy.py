"""Task 2: Moving Average Trading Strategy.

Implements a dual moving average crossover strategy using pure Python lists
(no pandas rolling, no numpy moving average shortcuts, no TA-Lib).
Tracks portfolio value and generates signals/P&L metrics.
"""

import os
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np

from src import config
from src import utils


def moving_average(prices: List[float], window: int) -> List[Optional[float]]:
    """Computes Simple Moving Average of a list of prices using a sliding window.

    Pure Python implementation using list operations only.

    Args:
        prices (List[float]): List of close prices.
        window (int): The moving average window size.

    Returns:
        List[Optional[float]]: Moving average values, with None for the first window-1 indices.
    """
    ma_results: List[Optional[float]] = []
    
    for i in range(len(prices)):
        if i < window - 1:
            ma_results.append(None)
        else:
            window_prices = prices[i - window + 1 : i + 1]
            ma_results.append(sum(window_prices) / window)
            
    return ma_results


def generate_signals_and_simulate(
    symbol: str, 
    timestamps: List[str], 
    prices: List[float], 
    fast_ma: List[Optional[float]], 
    slow_ma: List[Optional[float]]
) -> List[Dict[str, Any]]:
    """Generates trading signals and simulates strategy execution over time.

    Args:
        symbol (str): The stock ticker symbol.
        timestamps (List[str]): List of timestamps.
        prices (List[float]): List of close prices.
        fast_ma (List[Optional[float]]): Fast moving average series.
        slow_ma (List[Optional[float]]): Slow moving average series.

    Returns:
        List[Dict[str, Any]]: Timeline of portfolio state logs.
    """
    cash: float = config.INITIAL_CAPITAL
    position: int = 0
    trade_size: int = config.TRADE_SIZE
    portfolio_log: List[Dict[str, Any]] = []

    for i in range(len(prices)):
        timestamp = timestamps[i]
        price = prices[i]
        f_val = fast_ma[i]
        s_val = slow_ma[i]
        
        signal = 'HOLD'
        executed_signal = 'HOLD'
        
        # We can only evaluate crossover if we have current and previous MA values
        if i >= 1 and f_val is not None and s_val is not None:
            prev_f = fast_ma[i - 1]
            prev_s = slow_ma[i - 1]
            
            if prev_f is not None and prev_s is not None:
                # Buy crossover: Fast MA crosses above Slow MA
                if prev_f <= prev_s and f_val > s_val:
                    signal = 'BUY'
                    cost = trade_size * price
                    if cash >= cost:
                        cash -= cost
                        position += trade_size
                        executed_signal = 'BUY'
                
                # Sell crossover: Fast MA crosses below Slow MA
                elif prev_f >= prev_s and f_val < s_val:
                    signal = 'SELL'
                    if position >= trade_size:
                        cash += trade_size * price
                        position -= trade_size
                        executed_signal = 'SELL'

        holdings_value = position * price
        total_value = cash + holdings_value
        pnl = total_value - config.INITIAL_CAPITAL

        portfolio_log.append({
            'timestamp': timestamp,
            'symbol': symbol,
            'close': price,
            'fast_ma': f_val,
            'slow_ma': s_val,
            'signal': signal,
            'executed_signal': executed_signal,
            'position': position,
            'cash': round(cash, 2),
            'holdings_value': round(holdings_value, 2),
            'total_value': round(total_value, 2),
            'pnl': round(pnl, 2)
        })

    return portfolio_log


def run_strategy_pipeline() -> None:
    """Executes the trading strategy pipeline on the cleaned OHLCV bars."""
    print("Starting Trading Strategy Simulation...")
    
    # 1. Validate file existence and load
    utils.validate_file_exists(config.OHLCV_BARS_CSV)
    df_ohlcv = pd.read_csv(config.OHLCV_BARS_CSV)
    utils.validate_dataframe_columns(df_ohlcv, ['timestamp', 'symbol', 'close'])
    
    all_portfolio_records: List[Dict[str, Any]] = []
    summary_records: List[Dict[str, Any]] = []
    
    # 2. Process stock by stock
    for symbol in config.STOCKS:
        sym_df = df_ohlcv[df_ohlcv['symbol'] == symbol].sort_values('timestamp').reset_index(drop=True)
        if sym_df.empty:
            print(f"Warning: No OHLCV data found for symbol {symbol}. Skipping.")
            continue
            
        timestamps = sym_df['timestamp'].tolist()
        close_prices = sym_df['close'].tolist()
        
        # Compute MAs using pure Python lists
        fast_ma = moving_average(close_prices, 5)
        slow_ma = moving_average(close_prices, 20)
        
        # Simulate trading
        portfolio_log = generate_signals_and_simulate(
            symbol=symbol,
            timestamps=timestamps,
            prices=close_prices,
            fast_ma=fast_ma,
            slow_ma=slow_ma
        )
        
        all_portfolio_records.extend(portfolio_log)
        
        # Compute summary metrics
        final_state = portfolio_log[-1]
        trades = sum(1 for log in portfolio_log if log['executed_signal'] in ('BUY', 'SELL'))
        
        summary_records.append({
            'symbol': symbol,
            'initial_capital': config.INITIAL_CAPITAL,
            'final_portfolio_value': final_state['total_value'],
            'total_pnl': final_state['pnl'],
            'pnl_percentage': round((final_state['pnl'] / config.INITIAL_CAPITAL) * 100, 4),
            'trades_count': trades
        })
        
    # 3. Create DataFrames
    df_portfolio = pd.DataFrame(all_portfolio_records)
    df_summary = pd.DataFrame(summary_records)
    
    # Rank stocks by P&L (total_pnl descending)
    df_summary = df_summary.sort_values(by='total_pnl', ascending=False).reset_index(drop=True)
    
    # Print ranked summary table
    print("\n--- Strategy Performance Ranking ---")
    for idx, row in df_summary.iterrows():
        print(f"Rank {idx+1}: {row['symbol']} | "
              f"P&L: {utils.format_currency(row['total_pnl'])} "
              f"({row['pnl_percentage']:.2f}%) | "
              f"Trades: {row['trades_count']}")
    print("------------------------------------\n")
    
    # 4. Save results
    df_portfolio.to_csv(config.PORTFOLIO_RESULTS_CSV, index=False)
    df_summary.to_csv(config.PNL_SUMMARY_CSV, index=False)
    
    print(f"Exported detailed portfolio log to {config.PORTFOLIO_RESULTS_CSV}")
    print(f"Exported P&L summary to {config.PNL_SUMMARY_CSV}")


if __name__ == '__main__':
    run_strategy_pipeline()
