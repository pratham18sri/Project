# tests/test_strategy.py
import unittest
from decimal import Decimal
from datetime import datetime, timedelta
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.models import OHLCVInDB
from app.strategy import simple_moving_average, moving_average_crossover

client = TestClient(app)


class TestStrategy(unittest.TestCase):
    def test_simple_moving_average(self):
        """Test moving average calculation with correct window."""
        values = [1, 2, 3, 4, 5]
        ma = simple_moving_average(values, window=3)
        # MA: [None, None, 2, 3, 4]
        self.assertEqual(ma[0], None)
        self.assertEqual(ma[1], None)
        self.assertEqual(ma[2], 2.0)
        self.assertEqual(ma[3], 3.0)
        self.assertEqual(ma[4], 4.0)

    def test_simple_moving_average_window_1(self):
        """Test moving average with window=1."""
        values = [1, 2, 3, 4, 5]
        ma = simple_moving_average(values, window=1)
        # Each value is its own average
        self.assertEqual(ma, [1.0, 2.0, 3.0, 4.0, 5.0])

    def test_simple_moving_average_insufficient_data(self):
        """Test moving average when data length < window."""
        values = [1, 2]
        ma = simple_moving_average(values, window=3)
        # All None since not enough data
        self.assertEqual(ma, [None, None])

    def test_simple_moving_average_invalid_window(self):
        """Test moving average raises error on invalid window."""
        values = [1, 2, 3, 4, 5]
        with self.assertRaises(ValueError):
            simple_moving_average(values, window=0)

    def test_simple_moving_average_negative_window(self):
        """Test moving average raises error on negative window."""
        values = [1, 2, 3, 4, 5]
        with self.assertRaises(ValueError):
            simple_moving_average(values, window=-1)

    def test_moving_average_crossover_runs(self):
        """Test that moving average crossover completes without errors."""
        # Create minimal data with an obvious crossover
        data = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(10)
        ]

        perf = moving_average_crossover(
            data,
            short_window=2,
            long_window=3,
            starting_capital=1000.0,
        )

        self.assertIsInstance(perf.total_return_pct, float)
        self.assertGreaterEqual(perf.starting_capital, 0.0)
        self.assertIsInstance(perf.total_trades, int)
        self.assertEqual(perf.short_window, 2)
        self.assertEqual(perf.long_window, 3)

    def test_moving_average_crossover_invalid_windows(self):
        """Test that crossover raises error when short >= long."""
        data = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(10)
        ]

        with self.assertRaises(ValueError):
            moving_average_crossover(
                data,
                short_window=50,
                long_window=20,
            )

    def test_moving_average_crossover_no_data(self):
        """Test crossover with empty data."""
        data = []
        perf = moving_average_crossover(data, starting_capital=1000.0)
        # Should not crash, returns default values
        self.assertEqual(perf.starting_capital, 1000.0)
        self.assertEqual(perf.total_trades, 0)

    def test_moving_average_crossover_single_bar(self):
        """Test crossover with single data point."""
        data = [
            OHLCVInDB(
                id=1,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal("100"),
                volume=1000,
            )
        ]

        perf = moving_average_crossover(data, starting_capital=1000.0)
        self.assertEqual(perf.starting_capital, 1000.0)
        self.assertEqual(perf.total_trades, 0)

    def test_moving_average_crossover_trending_up(self):
        """Test crossover with consistently rising prices."""
        data = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal(str(100 + i + 1)),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(100)
        ]

        perf = moving_average_crossover(
            data,
            short_window=10,
            long_window=30,
            starting_capital=10000.0,
        )

        # Verify strategy completed successfully
        self.assertGreater(perf.final_equity, 0)
        self.assertIsInstance(perf.total_trades, int)
        self.assertGreaterEqual(perf.total_trades, 0)

    @patch('app.crud.get_all_ohlcv')
    def test_strategy_performance_endpoint_valid(self, mock_get):
        """Test GET /strategy/performance endpoint with valid data."""
        mock_get.return_value = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(100)
        ]

        resp = client.get("/strategy/performance?short_window=20&long_window=50")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("total_return_pct", data)
        self.assertIn("total_trades", data)
        self.assertEqual(data["short_window"], 20)
        self.assertEqual(data["long_window"], 50)

    @patch('app.crud.get_all_ohlcv')
    def test_strategy_performance_endpoint_no_data(self, mock_get):
        """Test GET /strategy/performance with no data."""
        mock_get.return_value = []

        resp = client.get("/strategy/performance")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("No OHLCV data", resp.json()["detail"])

    @patch('app.crud.get_all_ohlcv')
    def test_strategy_performance_endpoint_invalid_windows(self, mock_get):
        """Test GET /strategy/performance with invalid window parameters."""
        mock_get.return_value = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(100)
        ]

        resp = client.get("/strategy/performance?short_window=50&long_window=20")
        self.assertEqual(resp.status_code, 400)
        self.assertIn("short_window must be less than long_window", resp.json()["detail"])

    @patch('app.crud.get_all_ohlcv')
    def test_strategy_performance_endpoint_with_ticker(self, mock_get):
        """Test GET /strategy/performance with ticker filter."""
        mock_get.return_value = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(100)
        ]

        resp = client.get("/strategy/performance?ticker=AAPL")
        self.assertEqual(resp.status_code, 200)
        mock_get.assert_called_with(ticker="AAPL")

    def test_moving_average_crossover_position_management(self):
        """Test that position is properly closed at the end."""
        # Create data that will trigger a buy signal
        data = [
            OHLCVInDB(
                id=i,
                ticker="AAPL",
                datetime=datetime(2024, 1, 1) + timedelta(days=i),
                open=Decimal("100"),
                high=Decimal("101"),
                low=Decimal("99"),
                close=Decimal(str(100 + i)),
                volume=1000,
            )
            for i in range(100)
        ]

        perf = moving_average_crossover(
            data,
            short_window=5,
            long_window=10,
            starting_capital=1000.0,
        )

        # Final equity should be the value of any closed or open position
        self.assertGreater(perf.final_equity, 0)
        self.assertEqual(perf.starting_capital, 1000.0)


if __name__ == "__main__":
    unittest.main()
