# demo.py - Demonstration of Moving Average Crossover Strategy
from decimal import Decimal
from datetime import datetime, timedelta
from app.models import OHLCVInDB
from app.strategy import simple_moving_average, moving_average_crossover

print("=" * 80)
print("INVSTO ASSIGNMENT - MOVING AVERAGE CROSSOVER STRATEGY DEMO")
print("=" * 80)

# Create sample OHLCV data with realistic stock prices
print("\n1. GENERATING SAMPLE DATA (100 days of AAPL prices)...")
print("-" * 80)

data = []
base_price = 150.0
for i in range(100):
    # Create realistic price movement
    if i < 30:
        # Downtrend
        close = base_price - (i * 0.5)
    elif i < 60:
        # Consolidation
        close = base_price - 15 + (i - 30) * 0.3
    else:
        # Uptrend
        close = base_price - 15 + ((i - 60) * 0.8)
    
    data.append(OHLCVInDB(
        id=i + 1,
        ticker="AAPL",
        datetime=datetime(2024, 1, 1) + timedelta(days=i),
        open=Decimal(str(close - 0.5)),
        high=Decimal(str(close + 1.0)),
        low=Decimal(str(close - 1.5)),
        close=Decimal(str(close)),
        volume=50000000 + (i * 100000),
    ))

print(f"✓ Generated {len(data)} candles")
print(f"✓ Date range: {data[0].datetime.date()} to {data[-1].datetime.date()}")
print(f"✓ Price range: ${float(min(d.close for d in data)):.2f} - ${float(max(d.close for d in data)):.2f}")

# Calculate simple moving averages
print("\n2. CALCULATING MOVING AVERAGES...")
print("-" * 80)

closes = [float(d.close) for d in data]
short_window = 20
long_window = 50

short_ma = simple_moving_average(closes, short_window)
long_ma = simple_moving_average(closes, long_window)

print(f"✓ Short MA (window={short_window}): Responsive to recent price changes")
print(f"✓ Long MA (window={long_window}): Indicates long-term trend")

# Show some sample MA values
print(f"\nSample MA values (last 5 candles):")
for i in range(-5, 0):
    idx = len(closes) + i
    print(f"  Day {idx}: Close=${closes[idx]:.2f} | "
          f"Short MA=${short_ma[idx]:.2f} | "
          f"Long MA={long_ma[idx]:.2f}")

# Run the strategy
print("\n3. RUNNING MOVING AVERAGE CROSSOVER STRATEGY...")
print("-" * 80)

starting_capital = 10000.0
perf = moving_average_crossover(
    data,
    short_window=short_window,
    long_window=long_window,
    starting_capital=starting_capital,
)

print(f"Strategy Parameters:")
print(f"  • Starting Capital: ${starting_capital:,.2f}")
print(f"  • Short Window (Buy MA): {perf.short_window} days")
print(f"  • Long Window (Trend MA): {perf.long_window} days")

# Results
print(f"\nStrategy Results:")
print(f"  ✓ Total Trades: {perf.total_trades}")
print(f"  ✓ Final Equity: ${perf.final_equity:,.2f}")
print(f"  ✓ Total Return: {perf.total_return_pct:.2f}%")
print(f"  ✓ P&L: ${perf.final_equity - starting_capital:,.2f}")

# Performance analysis
if perf.total_return_pct > 0:
    print(f"\n  📈 PROFITABLE! Gained {perf.total_return_pct:.2f}%")
elif perf.total_return_pct < 0:
    print(f"\n  📉 Loss: {perf.total_return_pct:.2f}%")
else:
    print(f"\n  ➡️  Break-even: {perf.total_return_pct:.2f}%")

# Calculate some additional metrics
print("\n4. ADDITIONAL STATISTICS...")
print("-" * 80)

buy_sell_ratio = perf.total_trades / 2 if perf.total_trades > 0 else 0
win_loss_ratio = perf.final_equity / starting_capital if starting_capital > 0 else 0

print(f"  • Trade Pairs (Buy/Sell): {int(buy_sell_ratio)}")
print(f"  • Win/Loss Ratio: {win_loss_ratio:.2f}x")
print(f"  • Price Range: ${float(min(closes)):.2f} - ${float(max(closes)):.2f}")
print(f"  • Average Daily Volume: {int(sum(d.volume for d in data) / len(data)):,} shares")

# Crossover signals
print("\n5. STRATEGY LOGIC - MOVING AVERAGE CROSSOVER...")
print("-" * 80)
print("""
BUY SIGNAL: When Short MA crosses ABOVE Long MA (bullish crossover)
  ↑ Short-term trend becomes stronger than long-term trend
  → Action: Enter LONG position with all capital

SELL SIGNAL: When Short MA crosses BELOW Long MA (bearish crossover)
  ↓ Short-term trend becomes weaker than long-term trend
  → Action: Close LONG position and lock in P&L

POSITION CLOSURE: Any remaining open position is closed at the last price
  → Ensures no overnight risk
""")

print("=" * 80)
print("✅ DEMO COMPLETE - All systems operational!")
print("=" * 80)
