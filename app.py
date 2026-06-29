"""Flask Backend Server for the Real-Time Financial Market Microstructure Dashboard.

Provides standard JSON API endpoints and a Server-Sent Events (SSE) streaming API
to stream clean tick data and evaluate MA strategy results dynamically.
"""

import os
import subprocess
import sys
import time
import json
from flask import Flask, render_template, jsonify, send_from_directory, Response, request
import pandas as pd

from src import config
from src import utils
from src.task1_etl import generate_noisy_tick_data, clean_tick_data

app = Flask(__name__, template_folder='templates')


@app.route('/')
def index():
    """Serves the primary web dashboard page."""
    pipeline_run_completed = os.path.exists(config.PNL_SUMMARY_CSV)
    return render_template('index.html', pipeline_completed=pipeline_run_completed)


@app.route('/outputs/<path:filename>')
def serve_output_file(filename):
    """Safely serves pipeline output files (e.g. market_chart.png, market_map.html)."""
    response = send_from_directory(config.OUTPUTS_DIR, filename)
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    return response


@app.route('/api/pnl-summary')
def get_pnl_summary():
    """Reads and returns the P&L summary rankings as JSON."""
    try:
        utils.validate_file_exists(config.PNL_SUMMARY_CSV)
        df = pd.read_csv(config.PNL_SUMMARY_CSV)
        data = df.to_dict(orient='records')
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 404


@app.route('/api/ohlcv-sample')
def get_ohlcv_sample():
    """Reads and returns a sample of OHLCV bars as JSON (first 50 records)."""
    try:
        utils.validate_file_exists(config.OHLCV_BARS_CSV)
        df = pd.read_csv(config.OHLCV_BARS_CSV)
        sample_df = df.head(50)
        data = sample_df.to_dict(orient='records')
        return jsonify({
            'success': True,
            'data': data
        })
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 404


@app.route('/api/run-pipeline', methods=['POST'])
def run_pipeline():
    """Triggers the pipeline script (main.py) synchronously and returns results."""
    try:
        python_exe = sys.executable
        main_script = os.path.join(config.BASE_DIR, 'main.py')
        
        result = subprocess.run(
            [python_exe, main_script],
            capture_output=True,
            text=True,
            check=True
        )
        
        return jsonify({
            'success': True,
            'stdout': result.stdout,
            'stderr': result.stderr
        })
    except subprocess.CalledProcessError as e:
        return jsonify({
            'success': False,
            'error': 'Pipeline execution failed.',
            'stdout': e.stdout,
            'stderr': e.stderr
        }), 500
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/stream-ticks')
def stream_ticks():
    """Server-Sent Events (SSE) route to stream tick data and strategy metrics in real time."""
    fast_w = int(request.args.get('fast_window', 5))
    slow_w = int(request.args.get('slow_window', 20))
    
    def generate():
        print(f"Starting real-time tick stream with Fast MA={fast_w}, Slow MA={slow_w}...")
        # 1. Generate and clean tick data
        raw_ticks = generate_noisy_tick_data()
        df_ticks = clean_tick_data(raw_ticks)
        
        # 2. Setup state structures
        prices_dict = {symbol: [] for symbol in config.STOCKS}
        fast_ma_dict = {symbol: [] for symbol in config.STOCKS}
        slow_ma_dict = {symbol: [] for symbol in config.STOCKS}
        cash_dict = {symbol: config.INITIAL_CAPITAL for symbol in config.STOCKS}
        position_dict = {symbol: 0 for symbol in config.STOCKS}
        total_value_dict = {symbol: config.INITIAL_CAPITAL for symbol in config.STOCKS}
        trades_dict = {symbol: 0 for symbol in config.STOCKS}
        
        # 3. Stream tick by tick
        for _, row in df_ticks.iterrows():
            symbol = row['symbol']
            price = float(row['price'])
            timestamp = str(row['timestamp'])
            volume = int(row['volume'])
            bid = float(row['bid'])
            ask = float(row['ask'])
            
            prices_dict[symbol].append(price)
            
            # Compute Fast MA
            if len(prices_dict[symbol]) >= fast_w:
                f_ma = sum(prices_dict[symbol][-fast_w:]) / float(fast_w)
            else:
                f_ma = None
            fast_ma_dict[symbol].append(f_ma)
            
            # Compute Slow MA
            if len(prices_dict[symbol]) >= slow_w:
                s_ma = sum(prices_dict[symbol][-slow_w:]) / float(slow_w)
            else:
                s_ma = None
            slow_ma_dict[symbol].append(s_ma)
            
            # Check strategy signals
            signal = 'HOLD'
            executed_signal = 'HOLD'
            
            if f_ma is not None and s_ma is not None and len(prices_dict[symbol]) >= (slow_w + 1):
                prev_f = fast_ma_dict[symbol][-2]
                prev_s = slow_ma_dict[symbol][-2]
                
                if prev_f is not None and prev_s is not None:
                    # BUY Crossover
                    if prev_f <= prev_s and f_ma > s_ma:
                        signal = 'BUY'
                        cost = config.TRADE_SIZE * price
                        if cash_dict[symbol] >= cost:
                            cash_dict[symbol] -= cost
                            position_dict[symbol] += config.TRADE_SIZE
                            executed_signal = 'BUY'
                            trades_dict[symbol] += 1
                    
                    # SELL Crossover
                    elif prev_f >= prev_s and f_ma < s_ma:
                        signal = 'SELL'
                        if position_dict[symbol] >= config.TRADE_SIZE:
                            cash_dict[symbol] += config.TRADE_SIZE * price
                            position_dict[symbol] -= config.TRADE_SIZE
                            executed_signal = 'SELL'
                            trades_dict[symbol] += 1

            # Update valuations
            holdings_val = position_dict[symbol] * price
            total_value_dict[symbol] = cash_dict[symbol] + holdings_val
            pnl = total_value_dict[symbol] - config.INITIAL_CAPITAL
            pnl_pct = (pnl / config.INITIAL_CAPITAL) * 100.0
            
            # Pack payload
            payload = {
                'timestamp': timestamp,
                'symbol': symbol,
                'price': price,
                'volume': volume,
                'bid': bid,
                'ask': ask,
                'fast_ma': f_ma,
                'slow_ma': s_ma,
                'signal': signal,
                'executed_signal': executed_signal,
                'cash': round(cash_dict[symbol], 2),
                'position': position_dict[symbol],
                'holdings_value': round(holdings_val, 2),
                'total_value': round(total_value_dict[symbol], 2),
                'pnl': round(pnl, 2),
                'pnl_percentage': round(pnl_pct, 4),
                'trades_count': trades_dict[symbol]
            }
            
            # Yield EventSource message format
            yield f"data: {json.dumps(payload)}\n\n"
            
            # Delay to simulate real-time tick updates (e.g. 50ms per tick)
            time.sleep(0.05)
            
    return Response(generate(), mimetype='text/event-stream')


@app.route('/api/backtest')
def run_backtest():
    """Runs a historical backtest of the MA crossover strategy with custom window parameters."""
    import numpy as np
    fast_w = int(request.args.get('fast_window', 5))
    slow_w = int(request.args.get('slow_window', 20))
    
    if not os.path.exists(config.OHLCV_BARS_CSV):
        return jsonify({'success': False, 'error': 'OHLCV data file not found. Run pipeline first.'}), 400
        
    df_ohlcv = pd.read_csv(config.OHLCV_BARS_CSV)
    results = {}
    
    for symbol in config.STOCKS:
        sym_df = df_ohlcv[df_ohlcv['symbol'] == symbol].sort_values('timestamp').reset_index(drop=True)
        if sym_df.empty:
            continue
            
        prices = sym_df['close'].tolist()
        
        # Calculate MAs using list-based rolling loops
        fast_ma = []
        slow_ma = []
        for i in range(len(prices)):
            if i < fast_w - 1:
                fast_ma.append(None)
            else:
                fast_ma.append(sum(prices[i - fast_w + 1 : i + 1]) / fast_w)
                
            if i < slow_w - 1:
                slow_ma.append(None)
            else:
                slow_ma.append(sum(prices[i - slow_w + 1 : i + 1]) / slow_w)
                
        # Simulate strategy execution
        cash = 100000.0
        position = 0
        trade_size = 10
        equity_history = []
        trades_count = 0
        entries = []
        exits_pnl = []
        
        for i in range(len(prices)):
            price = prices[i]
            f_val = fast_ma[i]
            s_val = slow_ma[i]
            
            if i >= 1 and f_val is not None and s_val is not None:
                prev_f = fast_ma[i - 1]
                prev_s = slow_ma[i - 1]
                
                if prev_f is not None and prev_s is not None:
                    # BUY Crossover
                    if prev_f <= prev_s and f_val > s_val:
                        cost = trade_size * price
                        if cash >= cost:
                            cash -= cost
                            position += trade_size
                            trades_count += 1
                            entries.append(price)
                            
                    # SELL Crossover
                    elif prev_f >= prev_s and f_val < s_val:
                        if position >= trade_size:
                            cash += trade_size * price
                            position -= trade_size
                            trades_count += 1
                            if len(entries) > 0:
                                entry_p = entries.pop(0)
                                exits_pnl.append((price - entry_p) * trade_size)
                                
            equity = cash + position * price
            equity_history.append(equity)
            
        # Drawdown calculations
        peak = 100000.0
        max_dd = 0.0
        for eq in equity_history:
            if eq > peak:
                peak = eq
            dd = (peak - eq) / peak
            if dd > max_dd:
                max_dd = dd
                
        # Return steps
        returns = []
        for i in range(1, len(equity_history)):
            prev = equity_history[i - 1]
            if prev > 0:
                returns.append((equity_history[i] - prev) / prev)
                
        if len(returns) > 1 and np.std(returns) > 0:
            # Simple Sharpe ratio annualized assuming 1-min frequency scaling
            sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(len(returns))
        else:
            sharpe = 0.0
            
        final_equity = equity_history[-1]
        pnl = final_equity - 100000.0
        pnl_pct = (pnl / 100000.0) * 100.0
        
        # Win Rate and Profit Factor calculation
        win_rate = 50.0
        profit_factor = 1.0
        if len(exits_pnl) > 0:
            wins = [p for p in exits_pnl if p > 0]
            losses = [p for p in exits_pnl if p <= 0]
            win_rate = (len(wins) / len(exits_pnl)) * 100.0
            
            total_wins = sum(wins)
            total_losses = abs(sum(losses))
            profit_factor = total_wins / total_losses if total_losses > 0 else (total_wins if total_wins > 0 else 1.0)
            
        results[symbol] = {
            'symbol': symbol,
            'total_return_pct': round(pnl_pct, 2),
            'trades_count': trades_count,
            'win_rate_pct': round(win_rate, 1),
            'profit_factor': round(profit_factor, 2),
            'max_drawdown_pct': round(max_dd * 100.0, 2),
            'sharpe_ratio': round(sharpe, 2)
        }
        
    return jsonify({
        'success': True,
        'fast_window': fast_w,
        'slow_window': slow_w,
        'results': list(results.values())
    })


if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    debug = os.environ.get('FLASK_ENV', 'production') == 'development'
    print(f"Starting server in directory: {config.BASE_DIR}")
    print(f"Listening on port: {port}")
    app.run(debug=debug, host='0.0.0.0', port=port)
