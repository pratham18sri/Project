# app/strategy.py
from typing import List
from decimal import Decimal
from .models import OHLCVInDB, StrategyPerformance

def simple_moving_average(values: List[float], window: int) -> List[float | None]:
    if window <= 0:
        raise ValueError("window must be > 0")
    result: List[float | None] = [None] * len(values)
    if len(values) < window:
        return result

    window_sum = sum(values[:window])
    result[window - 1] = window_sum / window

    for i in range(window, len(values)):
        window_sum += values[i] - values[i - window]
        result[i] = window_sum / window

    return result


def moving_average_crossover(
    data: List[OHLCVInDB],
    short_window: int = 20,
    long_window: int = 50,
    starting_capital: float = 10_000.0,
) -> StrategyPerformance:
    if short_window >= long_window:
        raise ValueError("short_window must be < long_window")

    closes = [float(d.close) for d in data]
    short_ma = simple_moving_average(closes, short_window)
    long_ma = simple_moving_average(closes, long_window)

    position = 0        # 0 = no position, 1 = long
    cash = starting_capital
    shares = 0.0
    total_trades = 0

    for i in range(len(data)):
        if short_ma[i] is None or long_ma[i] is None:
            continue

        price = closes[i]

        prev_short = short_ma[i - 1] if i > 0 else None
        prev_long = long_ma[i - 1] if i > 0 else None

        # Define crossovers (basic)
        buy_signal = (
            prev_short is not None
            and prev_long is not None
            and prev_short <= prev_long
            and short_ma[i] > long_ma[i]
        )
        sell_signal = (
            prev_short is not None
            and prev_long is not None
            and prev_short >= prev_long
            and short_ma[i] < long_ma[i]
        )

        if buy_signal and position == 0:
            # Buy with all capital
            shares = cash / price
            cash = 0.0
            position = 1
            total_trades += 1

        elif sell_signal and position == 1:
            # Sell everything
            cash = shares * price
            shares = 0.0
            position = 0
            total_trades += 1

    # Close any open position at last price
    if position == 1 and data:
        last_price = closes[-1]
        cash = shares * last_price
        shares = 0.0
        position = 0

    final_equity = cash
    total_return_pct = (final_equity - starting_capital) / starting_capital * 100.0

    return StrategyPerformance(
        short_window=short_window,
        long_window=long_window,
        total_trades=total_trades,
        total_return_pct=total_return_pct,
        final_equity=final_equity,
        starting_capital=starting_capital,
    )
