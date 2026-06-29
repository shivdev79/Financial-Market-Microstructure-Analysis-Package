"""Task 1: Tick Data ETL Pipeline.

Generates simulated intraday tick data, injects noise issues, cleans the data,
and aggregates it into 1-minute OHLCV bars.
"""

import os
import numpy as np
import pandas as pd

from src import config
from src import utils


def generate_noisy_tick_data() -> pd.DataFrame:
    """Generates the raw simulated tick data with injected noise, as per the starter code.

    Returns:
        pd.DataFrame: The raw dataframe containing simulated tick data.
    """
    np.random.seed(config.RANDOM_SEED)
    stocks = config.STOCKS
    n = config.TICK_SAMPLES
    rng = np.random.default_rng(config.RANDOM_SEED)

    price = np.random.uniform(500, 4000, n).round(2).astype(object)
    volume = np.random.randint(100, 50000, n).astype(object)
    symbol = list(np.random.choice(stocks, n))
    ts = list(pd.date_range('2024-01-15 09:15', periods=n, freq='30s'))

    # --- NOISE INJECTION (DO NOT MODIFY) ---
    idx = rng.choice(n, size=70, replace=False)
    for i in idx[:15]: 
        price[i] = np.nan            # missing prices
    for i in idx[15:25]: 
        price[i] = -1              # bad feed
    for i in idx[25:35]: 
        volume[i] = str(int(str(volume[i]))) + 'K' # string volume
    for i in idx[35:45]: 
        symbol[i] = symbol[i].lower() # lowercase ticker
    for i in idx[45:55]: 
        ts[i] = pd.NaT              # missing timestamps
    for i in idx[55:65]: 
        volume[i] = 0              # stale ticks
    for i in idx[65:70]: 
        price[i] = 999999          # circuit breaker

    df = pd.DataFrame({
        'timestamp': ts, 
        'symbol': symbol, 
        'price': price, 
        'volume': volume, 
        'bid': None, 
        'ask': None
    })
    return df


def clean_tick_data(df: pd.DataFrame) -> pd.DataFrame:
    """Cleans the raw tick data by resolving all noise issues in the specified order.

    Args:
        df (pd.DataFrame): Raw tick data.

    Returns:
        pd.DataFrame: Cleaned tick data.
    """
    # 1. Drop rows with NaT timestamps and volume = 0
    # First drop NaT timestamps
    cleaned_df = df.dropna(subset=['timestamp']).copy()
    # Drop rows where volume is 0 (or '0')
    cleaned_df = cleaned_df[cleaned_df['volume'] != 0].copy()
    
    # 2. Standardise symbol to UPPER (do this before price capping so symbol matching works)
    cleaned_df['symbol'] = cleaned_df['symbol'].str.upper()

    # 3. Clean price: strip -1 -> NaN, coerce 999999 -> cap to 3σ, ffill NaN within each symbol group
    # Coerce to numeric (turning invalid values to NaN)
    cleaned_df['price'] = pd.to_numeric(cleaned_df['price'], errors='coerce')
    # Replace -1 with NaN
    cleaned_df['price'] = cleaned_df['price'].replace(-1, np.nan)

    # Coerce 999999 by capping to 3-sigma upper bound of valid prices per symbol
    for symbol in cleaned_df['symbol'].unique():
        sym_mask = cleaned_df['symbol'] == symbol
        sym_prices = cleaned_df.loc[sym_mask, 'price']
        
        # Exclude 999999 and NaN to calculate mean & std
        valid_prices = sym_prices[~sym_prices.isna() & (sym_prices != 999999)]
        
        if not valid_prices.empty:
            mean_val = valid_prices.mean()
            std_val = valid_prices.std(ddof=1)
            upper_limit = mean_val + 3 * std_val
        else:
            upper_limit = 4000.0  # Fallback based on simulation bounds
            
        # Replace 999999 with the capped limit
        spike_mask = sym_mask & (cleaned_df['price'] == 999999)
        cleaned_df.loc[spike_mask, 'price'] = upper_limit

    # Forward fill NaNs within each symbol group, followed by backward fill as a fallback
    cleaned_df['price'] = cleaned_df.groupby('symbol')['price'].ffill()
    cleaned_df['price'] = cleaned_df.groupby('symbol')['price'].bfill()

    # 4. Clean volume: strip 'K', multiply by 1000, cast to int
    def clean_volume_value(val) -> int:
        if isinstance(val, str):
            if 'K' in val:
                return int(float(val.replace('K', '')) * 1000)
            return int(float(val))
        return int(val)

    cleaned_df['volume'] = cleaned_df['volume'].apply(clean_volume_value)

    # 5. Derive bid and ask (+-0.1 - 0.3% spread)
    # Using np.random.default_rng with seed for reproducibility
    rng = np.random.default_rng(config.RANDOM_SEED)
    spread_pct = rng.uniform(0.001, 0.003, size=len(cleaned_df))
    cleaned_df['bid'] = (cleaned_df['price'] * (1.0 - spread_pct)).round(2)
    cleaned_df['ask'] = (cleaned_df['price'] * (1.0 + spread_pct)).round(2)

    # Reorder and sort cleanly
    cleaned_df = cleaned_df.sort_values(by=['timestamp', 'symbol']).reset_index(drop=True)
    return cleaned_df


def compute_ohlcv_bars(df: pd.DataFrame) -> pd.DataFrame:
    """Computes one-minute OHLCV bars per symbol.

    Args:
        df (pd.DataFrame): Cleaned tick data.

    Returns:
        pd.DataFrame: OHLCV bars.
    """
    # Create floored timestamp
    df = df.copy()
    df['timestamp_min'] = df['timestamp'].dt.floor('min')

    # Aggregate
    ohlcv = df.groupby(['timestamp_min', 'symbol']).agg(
        open=('price', 'first'),
        high=('price', 'max'),
        low=('price', 'min'),
        close=('price', 'last'),
        volume=('volume', 'sum')
    ).reset_index()

    # Rename column back to timestamp
    ohlcv = ohlcv.rename(columns={'timestamp_min': 'timestamp'})
    
    # Sort for consistency
    ohlcv = ohlcv.sort_values(by=['timestamp', 'symbol']).reset_index(drop=True)
    return ohlcv


def run_etl_pipeline() -> None:
    """Runs the full ETL pipeline: generate data, clean, compute OHLCV, and export."""
    print("Starting ETL Pipeline...")
    raw_df = generate_noisy_tick_data()
    print(f"Generated raw tick data: {raw_df.shape[0]} rows.")
    
    cleaned_df = clean_tick_data(raw_df)
    print(f"Cleaned tick data: {cleaned_df.shape[0]} rows.")
    
    ohlcv_bars = compute_ohlcv_bars(cleaned_df)
    print(f"Computed OHLCV bars: {ohlcv_bars.shape[0]} bars.")
    
    # Validate and export
    utils.validate_dataframe_columns(ohlcv_bars, ['timestamp', 'symbol', 'open', 'high', 'low', 'close', 'volume'])
    ohlcv_bars.to_csv(config.OHLCV_BARS_CSV, index=False)
    print(f"Exported OHLCV bars to {config.OHLCV_BARS_CSV}")


if __name__ == '__main__':
    run_etl_pipeline()
