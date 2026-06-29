"""Task 3: Professional Market Visualization.

Generates a 4-panel professional trading dashboard containing:
1. OHLC Candlestick chart (drawn manually)
2. Volume bars (color-matched to candles)
3. Portfolio value over time for all 5 simulated stocks
4. Inter-stock price correlation heatmap
"""

import os
from typing import List
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec

from src import config
from src import utils


def setup_dark_theme() -> None:
    """Applies a custom professional dark theme to Matplotlib."""
    plt.style.use('dark_background')
    
    # Custom color parameters
    plt.rcParams['figure.facecolor'] = '#0F172A'  # Deep Slate Dark
    plt.rcParams['axes.facecolor'] = '#1E293B'    # Lighter Slate
    plt.rcParams['axes.edgecolor'] = '#334155'    # Border
    plt.rcParams['grid.color'] = '#334155'         # Grid lines
    plt.rcParams['grid.alpha'] = 0.4
    plt.rcParams['text.color'] = '#F8FAFC'        # Slate 50
    plt.rcParams['axes.labelcolor'] = '#E2E8F0'   # Slate 200
    plt.rcParams['xtick.color'] = '#94A3B8'       # Slate 400
    plt.rcParams['ytick.color'] = '#94A3B8'
    plt.rcParams['font.size'] = 10
    plt.rcParams['font.family'] = 'sans-serif'


def draw_candlestick_chart(ax: plt.Axes, df: pd.DataFrame) -> None:
    """Draws a custom OHLC candlestick chart manually.

    Args:
        ax (plt.Axes): Matplotlib axes to draw on.
        df (pd.DataFrame): Stock OHLCV data.
    """
    ax.grid(True, linestyle='--', linewidth=0.5)
    
    # Use indices for x-axis to avoid gaps
    x = np.arange(len(df))
    
    opens = df['open'].values
    highs = df['high'].values
    lows = df['low'].values
    closes = df['close'].values
    
    # Candle colors
    bull_color = '#10B981'  # Emerald Green
    bear_color = '#EF4444'  # Crimson Red
    
    # Determine colors based on close vs open
    colors = np.where(closes >= opens, bull_color, bear_color)
    
    # Draw wicks (high to low)
    ax.vlines(x, lows, highs, colors=colors, linewidth=1.2, alpha=0.9)
    
    # Draw bodies (open to close)
    # The bottom is the minimum of open and close, and height is the absolute difference
    bottoms = np.minimum(opens, closes)
    heights = np.abs(closes - opens)
    
    # To prevent 0-height bars from being invisible, give them a tiny height
    heights = np.where(heights == 0, 0.1, heights)
    
    ax.bar(x, heights, bottom=bottoms, width=0.6, color=colors, edgecolor=colors, linewidth=0.5, align='center')
    
    # Format x-axis ticks (show timestamps at 10-interval steps)
    interval = max(1, len(df) // 8)
    tick_indices = np.arange(0, len(df), interval)
    # Extract only time part of timestamp for readability if it's the same day
    tick_labels = [df['timestamp'].iloc[i].split(' ')[1] for i in tick_indices]
    
    ax.set_xticks(tick_indices)
    ax.set_xticklabels(tick_labels, rotation=30, ha='right')
    ax.set_ylabel("Price (INR)")
    ax.set_title(f"Price Action - {df['symbol'].iloc[0]}", fontsize=12, weight='bold', pad=10)


def draw_volume_chart(ax: plt.Axes, df: pd.DataFrame) -> None:
    """Draws volume bars color-matched to candlestick direction.

    Args:
        ax (plt.Axes): Matplotlib axes.
        df (pd.DataFrame): Stock OHLCV data.
    """
    ax.grid(True, linestyle='--', linewidth=0.5)
    
    x = np.arange(len(df))
    volumes = df['volume'].values
    opens = df['open'].values
    closes = df['close'].values
    
    bull_color = '#10B981'
    bear_color = '#EF4444'
    colors = np.where(closes >= opens, bull_color, bear_color)
    
    ax.bar(x, volumes, width=0.6, color=colors, alpha=0.8, edgecolor=colors, linewidth=0.2)
    
    # Format x-axis ticks to match candlesticks
    interval = max(1, len(df) // 8)
    tick_indices = np.arange(0, len(df), interval)
    tick_labels = [df['timestamp'].iloc[i].split(' ')[1] for i in tick_indices]
    
    ax.set_xticks(tick_indices)
    ax.set_xticklabels(tick_labels, rotation=30, ha='right')
    ax.set_ylabel("Volume")
    ax.set_xlabel("Time (HH:MM:SS)")
    ax.set_title("Trading Volume", fontsize=11, weight='bold', pad=8)


def draw_portfolio_value_chart(ax: plt.Axes, df_portfolio: pd.DataFrame) -> None:
    """Draws portfolio equity curves over time for all stocks.

    Args:
        ax (plt.Axes): Matplotlib axes.
        df_portfolio (pd.DataFrame): Portfolio results dataframe.
    """
    ax.grid(True, linestyle='--', linewidth=0.5)
    
    # Colors for the 5 lines
    line_colors = ['#6366F1', '#3B82F6', '#10B981', '#F59E0B', '#F43F5E']
    
    for idx, symbol in enumerate(config.STOCKS):
        sym_port = df_portfolio[df_portfolio['symbol'] == symbol].sort_values('timestamp')
        if sym_port.empty:
            continue
        
        # Convert timestamp to datetime for correct timeline scaling
        times = pd.to_datetime(sym_port['timestamp'])
        
        ax.plot(
            times, 
            sym_port['total_value'], 
            label=symbol, 
            color=line_colors[idx % len(line_colors)], 
            linewidth=1.5
        )
        
    ax.set_ylabel("Portfolio Value (INR)")
    ax.set_xlabel("Time")
    ax.set_title("Portfolio Equity Curves (MA Crossover)", fontsize=12, weight='bold', pad=10)
    ax.legend(loc="upper left", frameon=True, facecolor='#1E293B', edgecolor='#334155')
    
    # Format x-axis dates nicely
    ax.tick_params(axis='x', rotation=30)


def draw_correlation_heatmap(ax: plt.Axes, corr_matrix: np.ndarray, stocks: List[str]) -> None:
    """Draws a correlation heatmap with cell annotations using pure Matplotlib.

    Args:
        ax (plt.Axes): Matplotlib axes.
        corr_matrix (np.ndarray): Correlation matrix.
        stocks (List[str]): List of stock symbols.
    """
    # Plot heatmap using imshow
    im = ax.imshow(corr_matrix, cmap='coolwarm', vmin=-1.0, vmax=1.0)
    
    # Add colorbar
    cbar = plt.colorbar(im, ax=ax, fraction=0.046, pad=0.04)
    cbar.ax.tick_params(labelsize=9)
    cbar.outline.set_visible(False)
    
    # Configure axes labels
    ax.set_xticks(np.arange(len(stocks)))
    ax.set_yticks(np.arange(len(stocks)))
    ax.set_xticklabels(stocks, fontsize=9, weight='bold')
    ax.set_yticklabels(stocks, fontsize=9, weight='bold')
    
    # Annotate cells with numeric values
    for i in range(len(stocks)):
        for j in range(len(stocks)):
            val = corr_matrix[i, j]
            # Use white text for high positive/negative correlations, black for neutral
            text_color = '#FFFFFF' if abs(val) > 0.4 else '#0F172A'
            ax.text(
                j, i, f"{val:.2f}",
                ha="center", va="center", 
                color=text_color, fontsize=10, weight='bold'
            )
            
    ax.set_title("Inter-Stock Price Correlation (Close)", fontsize=12, weight='bold', pad=10)


def generate_dashboard() -> None:
    """Generates and saves the 4-panel trading dashboard."""
    print("Generating Trading Dashboard...")
    
    # 1. Verify and load datasets
    utils.validate_file_exists(config.OHLCV_BARS_CSV)
    utils.validate_file_exists(config.PORTFOLIO_RESULTS_CSV)
    utils.validate_file_exists(config.PNL_SUMMARY_CSV)
    
    df_ohlcv = pd.read_csv(config.OHLCV_BARS_CSV)
    df_portfolio = pd.read_csv(config.PORTFOLIO_RESULTS_CSV)
    df_summary = pd.read_csv(config.PNL_SUMMARY_CSV)
    
    # Find the top stock by P&L (Rank 1 in the ranked summary)
    top_stock = df_summary.loc[0, 'symbol']
    print(f"Top-performing stock by P&L is {top_stock}. Plotting its price/volume data in Panels 1 & 2.")
    
    df_top_stock = df_ohlcv[df_ohlcv['symbol'] == top_stock].sort_values('timestamp').reset_index(drop=True)
    
    # 2. Compute correlation matrix
    df_pivot = df_ohlcv.pivot(index='timestamp', columns='symbol', values='close').ffill().bfill()
    corr_matrix = np.corrcoef(df_pivot.values, rowvar=False)
    
    # 3. Setup styling and layout
    setup_dark_theme()
    
    # Set up a grid of 4 panels
    # Left column: Candlestick (top) and Volume (bottom)
    # Right column: Portfolio Curves (top) and Heatmap (bottom)
    fig = plt.figure(figsize=(18, 12))
    gs = gridspec.GridSpec(4, 2, figure=fig, hspace=0.4, wspace=0.3)
    
    ax_candle = fig.add_subplot(gs[0:3, 0])
    ax_volume = fig.add_subplot(gs[3, 0], sharex=ax_candle)
    ax_portfolio = fig.add_subplot(gs[0:2, 1])
    ax_heatmap = fig.add_subplot(gs[2:4, 1])
    
    # 4. Plot each component
    draw_candlestick_chart(ax_candle, df_top_stock)
    draw_volume_chart(ax_volume, df_top_stock)
    draw_portfolio_value_chart(ax_portfolio, df_portfolio)
    draw_correlation_heatmap(ax_heatmap, corr_matrix, df_pivot.columns.tolist())
    
    # Hide shared x-axis labels on candle plot for cleanliness
    plt.setp(ax_candle.get_xticklabels(), visible=False)
    ax_candle.set_xlabel('')
    
    # Adjust layout and save
    plt.savefig(config.MARKET_CHART_PNG, dpi=150, facecolor='#0F172A')
    plt.close()
    
    print(f"Trading dashboard generated and saved to {config.MARKET_CHART_PNG} at 150 DPI.")


if __name__ == '__main__':
    generate_dashboard()
